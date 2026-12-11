"""Recipe chain: one program written as several consecutive PLC recipe slots.

Spec: letter_spinningcam_recipe_chain.md + letter_spinningcam_recipe_chain_2.md
(PLC team, 2026-12-10), our answer reply_spinningcam_recipe_chain.md.

A slot holds at most ``capacity`` lines (the Recipe DB layout, 8 x 100 on the
machine today). A program that needs more is split, and the PLC runs the stages
back to back on the same blank with the spindle turning:

    head  : program lines ...            retract  LINK->next  END
    middle: STAGE n  entry block  ENTRY  [CMD=50]  program lines ...  retract  LINK  END
    last  : STAGE n  entry block  ENTRY  [CMD=50]  program lines ...  (its own end)  END

* LINK is always line LineCount-2, STAGE always line 0, ENTRY within lines 1..15.
* Splits only where an operation or a forward pass begins (user decision
  2026-12-10) — ``GCodeToSCLConverter.boundaries``.
* The retract before LINK is added when the tool is still at the end of a
  pass (last motion a G1/CMD=2), on top of the pass's own retract (user
  decision: not every pass has one, and it is easy to forget). It is NOT added
  when the tool already left the part with a G0, or a tool change sits after
  the last motion (PLC letter 3, 2026-12-11). Magnitude from the machine
  setting, direction away from the part like the pass retract
  (``path_generator.retract_x_offset_real``; in Z the sign of the machine's
  own ``retract_z``, see ``retract_delta``). Written as G0 (CMD=0): exact stop
  at the machine's rapid speed, so it never exceeds the PLC's 2400 mm/min and
  the axes are at rest when the hand-over starts. No coordinate goes below 0.
* The entry block rebuilds tool, spindle and BackSupport for a stage started on
  its own (R&D test). Inside a chain the PLC skips it.

This module is pure: no Tk, no file I/O. ``ui/dialogs/recipe_chain_dialog.py``
and ``ui/main_window.export_scl_action`` drive it.
"""
from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from recipe_to_scl import (
    RecipeLineData, GCodeToSCLConverter,
    CMD_RAPID, CMD_LINEAR, CMD_LINEAR_CONTINUOUS, CMD_TOOL_CHANGE,
    CMD_SPINDLE_ON, CMD_SPINDLE_OFF, CMD_OP_MARKER, CMD_PROGRAM_END,
    CMD_CHAIN_ENTRY, CMD_CHAIN_STAGE, CMD_CHAIN_LINK,
)

PLC_SLOT_COUNT = 10          # DB_RecipeProgram1..10
CHAIN_ID_MAX = 32767         # F is an Int on the PLC
ENTRY_LAST_LINE = 15         # ENTRY must sit within lines 1..15
DEFAULT_RETRACT_X = 10.0
DEFAULT_RETRACT_Z = 10.0
TITLE_MAX = 20               # Header.sName is String[20]

CMD_BACKSUPPORT_GOTO = 40    # M40 P..  extend
CMD_BACKSUPPORT_SEQ = 41     # M41 P1 slack / P2 retract / P3 released

_MOTION = (CMD_RAPID, CMD_LINEAR, CMD_LINEAR_CONTINUOUS)

# Fixed lines a stage costs on top of its program lines. The split retract is
# counted here and taken off again for a split that needs none (Split.retract).
HEAD_EXTRA = 3               # retract + LINK + END
MIDDLE_FIXED = 2 + 3         # STAGE + ENTRY  + retract + LINK + END
LAST_FIXED = 2               # STAGE + ENTRY  (program END is a program line)


def chain_settings(params) -> Optional[dict]:
    """``None`` unless PLC mode AND the chain option are on (off = today's export)."""
    p = params or {}
    if not (p.get("plc_mode", False) and p.get("plc_chain", False)):
        return None

    def _mag(key, dflt):
        try:
            return abs(float(p.get(key, dflt)))
        except (TypeError, ValueError):
            return dflt

    return {"retract_x": _mag("plc_chain_retract_x", DEFAULT_RETRACT_X),
            "retract_z": _mag("plc_chain_retract_z", DEFAULT_RETRACT_Z)}


def retract_delta(params, retract_x, retract_z) -> Tuple[float, float]:
    """Split retract as an (X, Z) offset in RECIPE (machine output) coordinates.

    In the CAM frame "away from the part" is ``side * |rx|`` in X (the pass
    retract rule, ``retract_x_offset_real``). Z has no such rule: the pass
    retract uses the machine's ``retract_z`` WITH its sign, and the machines in
    the field differ (ID111 has -20, i.e. away is -Z). So Z goes the way the
    machine's own retract goes. Recipe lines are post-processed
    (``ui/dialogs/scl_inspector.machine_transform``): axis inversion and
    diameter mode change the offset, the origin/G54 shift does not.
    """
    p = params or {}
    side = 1.0 if p.get("roller_positive_x_side", True) else -1.0
    try:
        z_sign = -1.0 if float(p.get("retract_z", 50.0)) < 0 else 1.0
    except (TypeError, ValueError):
        z_sign = 1.0
    dir_x = -1.0 if p.get("machine_invert_x", False) else 1.0
    dir_z = -1.0 if p.get("machine_invert_z", False) else 1.0
    dia = 2.0 if p.get("machine_output_diameter_mode", False) else 1.0
    return (side * abs(float(retract_x)) * dir_x * dia,
            z_sign * abs(float(retract_z)) * dir_z)


def new_chain_id(rng=None) -> int:
    """Per-export id (PLC letter: never derived from the product)."""
    return (rng or random).randint(1, CHAIN_ID_MAX)


def stage_title(title: str, stage_no: int, stages: int) -> str:
    """'ProductA 2/3' within String[20] — the stage suffix is never cut off."""
    suffix = f" {stage_no}/{stages}"
    base = (title or "").strip() or "Program"
    return base[:max(TITLE_MAX - len(suffix), 1)].rstrip() + suffix


@dataclass
class Split:
    """A place the chain may be split: before recipe line ``index``."""
    index: int
    kind: str                   # "op" | "pass"
    op: int
    pass_no: int
    entry: List[RecipeLineData] = field(default_factory=list)
    marker: Optional[RecipeLineData] = None   # CMD=50 to repeat after ENTRY
    pos: Tuple[float, float] = (0.0, 0.0)      # where the previous stage stops
    retract: bool = True        # previous stage needs the extra split retract

    @property
    def key(self) -> list:
        """Stable across tolerances — this, not the index, is what is saved."""
        return ["op", self.op] if self.kind == "op" else ["pass", self.op, self.pass_no]

    def label(self) -> str:
        return (f"Op{self.op}" if self.kind == "op"
                else f"Op{self.op} P{self.pass_no}")

    @property
    def lead(self) -> int:
        """Lines a later stage starting here spends before program lines."""
        return len(self.entry) + (1 if self.marker is not None else 0)


def _zero(cmd, param=0, f=0) -> RecipeLineData:
    return RecipeLineData(x=0.0, z=0.0, f=f, cmd=cmd, param=param)


class ChainProgram:
    """One parsed program, and where it can be cut.

    ``lines`` must be the converter's finished list (END last), ``boundaries``
    its ``GCodeToSCLConverter.boundaries``.
    """

    def __init__(self, lines: Sequence[RecipeLineData], boundaries, markers: bool):
        self.lines = list(lines)
        self.n = len(self.lines)
        self.markers = bool(markers)
        self.splits: List[Split] = self._scan(boundaries)
        self._by_index = {s.index: s for s in self.splits}

    # -- where, and in which machine state ----------------------------------------

    def _scan(self, boundaries) -> List[Split]:
        want = {}
        for (idx, kind, op, pno) in boundaries or []:
            # An op start and its first pass can share an index (no setup lines
            # between). Keep the op: the stage then needs no repeated CMD=50.
            if idx not in want or kind == "op":
                want[idx] = (kind, op, pno)

        out = []
        tool = None
        spindle = None          # last CMD=20/21 line
        bs, bs_p = "none", 0    # BackSupport: none|extended|slack|retracting|released
        pos = None
        last_motion = None      # cmd of the last motion line
        tool_since_motion = False
        op_marker = None
        for i, ln in enumerate(self.lines):
            if i in want and pos is not None and i < self.n - 1:
                kind, op, pno = want[i]
                entry = []
                if tool is not None:
                    entry.append(_zero(CMD_TOOL_CHANGE, tool))     # tool FIRST (letter 2)
                if spindle is not None and spindle.cmd == CMD_SPINDLE_ON:
                    entry.append(_zero(CMD_SPINDLE_ON, spindle.param))
                if bs in ("extended", "slack"):
                    entry.append(_zero(CMD_BACKSUPPORT_GOTO, bs_p))
                if bs == "slack":
                    entry.append(_zero(CMD_BACKSUPPORT_SEQ, 1))
                marker = None
                if self.markers and kind == "pass" and op_marker is not None:
                    marker = copy.copy(op_marker)
                # Tool still at the end of a pass -> retract. Already away
                # (G0) or at the tool change -> none (PLC letter 3).
                retract = last_motion != CMD_RAPID and not tool_since_motion
                out.append(Split(i, kind, op, pno, entry, marker, pos, retract))

            c = ln.cmd
            if c in _MOTION:
                pos = (ln.x, ln.z)
                last_motion = c
                tool_since_motion = False
            elif c == CMD_TOOL_CHANGE:
                tool = ln.param
                tool_since_motion = True
            elif c in (CMD_SPINDLE_ON, CMD_SPINDLE_OFF):
                spindle = ln
            elif c == CMD_OP_MARKER:
                op_marker = ln
            elif c == CMD_BACKSUPPORT_GOTO:
                bs, bs_p = "extended", ln.param
            elif c == CMD_BACKSUPPORT_SEQ:
                if ln.param == 1 and bs == "extended":
                    bs = "slack"
                elif ln.param == 2:
                    bs = "retracting"
                elif ln.param == 3:
                    bs = "released"
        return out

    def split_by_key(self, key) -> Optional[Split]:
        key = list(key or [])
        return next((s for s in self.splits if s.key == key), None)

    # -- line cost -----------------------------------------------------------------

    def cost(self, a: Optional[Split], b: Optional[Split]) -> int:
        """Lines of the stage that starts at ``a`` (None = program start) and
        hands over at ``b`` (None = runs to the program's END)."""
        start = a.index if a else 0
        end = b.index if b else self.n
        body = end - start
        if a is None and b is None:
            return body
        no_retract = 0 if (b is None or b.retract) else 1
        if a is None:
            return body + HEAD_EXTRA - no_retract
        lead = a.lead
        return body + lead + (LAST_FIXED if b is None else MIDDLE_FIXED) - no_retract

    # -- planning ------------------------------------------------------------------

    def greedy(self, cap: int, start: Optional[Split] = None,
               limit: Optional[int] = None) -> Optional[List[Split]]:
        """Splits from ``start`` on, each stage as full as it can be.

        Returns the list of split points AFTER ``start`` (empty = the rest fits
        one stage), or None when it cannot be done within ``limit`` stages (or
        at all: a stretch between two split points longer than a slot).
        """
        chosen = []
        a = start
        while True:
            if self.cost(a, None) <= cap:
                return chosen
            if limit is not None and len(chosen) + 1 >= limit:
                return None
            lo = a.index if a else 0
            best = None
            for s in self.splits:
                if s.index <= lo:
                    continue
                if self.cost(a, s) <= cap:
                    best = s
                else:
                    # Costs only grow with the index, apart from the few lines of
                    # entry block, so keep looking a little past the first miss.
                    if s.index - lo > cap + 8:
                        break
            if best is None:
                return None
            chosen.append(best)
            a = best

    def stages_needed(self, cap: int) -> Optional[int]:
        plan = self.greedy(cap)
        return None if plan is None else len(plan) + 1

    def options(self, cap: int, slots: int, prev: Optional[Split],
                stage_idx: int) -> List[Split]:
        """Split points that may END stage ``stage_idx`` (0-based) when it
        starts at ``prev``: the stage fits, and the rest still fits in the
        slots that are left."""
        left = slots - stage_idx - 1
        lo = prev.index if prev else 0
        out = []
        for s in self.splits:
            if s.index <= lo:
                continue
            if self.cost(prev, s) > cap:
                continue
            if left >= 1 and self.greedy(cap, s, limit=left) is not None:
                out.append(s)
        return out

    def plan(self, cap: int, slots: int, saved_keys=None):
        """Splits for ``slots`` slots: the saved choices where they still work,
        automatic from the first one that does not. Returns
        ``(splits, used_saved)`` or ``(None, False)`` when it does not fit."""
        auto = self.greedy(cap, limit=slots)
        if auto is None:
            return None, False
        chosen = []
        used = False
        prev = None
        for k, key in enumerate(saved_keys or []):
            if k >= slots - 1:
                break
            s = self.split_by_key(key)
            if s is None or s not in self.options(cap, slots, prev, k):
                break
            chosen.append(s)
            prev = s
            used = True
        if not chosen:
            return auto, False
        rest = self.greedy(cap, prev, limit=slots - len(chosen))
        if rest is None:
            return auto, False
        return chosen + rest, used

    def stage_costs(self, splits: Sequence[Split]) -> List[int]:
        pts = [None] + list(splits) + [None]
        return [self.cost(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]

    # -- the stages themselves -----------------------------------------------------

    def build(self, splits: Sequence[Split], first_slot: int, chain_id: int,
              delta: Tuple[float, float]) -> List[List[RecipeLineData]]:
        """Line list of every stage, END included, ready for ``generate_scl``."""
        pts = [None] + list(splits) + [None]
        stages = []
        for k in range(len(pts) - 1):
            a, b = pts[k], pts[k + 1]
            start = a.index if a else 0
            end = b.index if b else self.n
            out: List[RecipeLineData] = []
            if a is not None:
                out.append(_zero(CMD_CHAIN_STAGE, k + 1, chain_id))
                out.extend(copy.copy(l) for l in a.entry)
                out.append(_zero(CMD_CHAIN_ENTRY, 0, chain_id))
                if a.marker is not None:
                    out.append(copy.copy(a.marker))
            body = [copy.copy(l) for l in self.lines[start:end]]
            if b is not None:
                # The last motion before the hand-over must stop exactly — a CMD=2
                # planned to blend into the NEXT pass now meets the retract.
                for l in reversed(body):
                    if l.cmd in _MOTION:
                        if l.cmd == CMD_LINEAR_CONTINUOUS:
                            l.cmd = CMD_LINEAR
                        break
                if b.retract:
                    # G0: exact stop at the machine's rapid speed (PLC: never
                    # over 2400 mm/min). Never below 0 (PLC letter 3).
                    body.append(RecipeLineData(
                        x=max(0.0, b.pos[0] + delta[0]),
                        z=max(0.0, b.pos[1] + delta[1]),
                        f=0, cmd=CMD_RAPID, param=0,
                        pass_label=f"split retract -> stage {k + 2}"))
                body.append(_zero(CMD_CHAIN_LINK, first_slot + k + 1, chain_id))
                body.append(_zero(CMD_PROGRAM_END))
            out.extend(body)
            stages.append(out)
        return stages


def stage_bounds(lines) -> Tuple[float, float, float, float]:
    xs = [l.x for l in lines if l.cmd in _MOTION]
    zs = [l.z for l in lines if l.cmd in _MOTION]
    if not xs:
        return 0.0, 0.0, 0.0, 0.0
    return min(xs), max(xs), min(zs), max(zs)


def check_stage(lines, stage_no: int, stages: int, chain_id: int,
                first_slot: int) -> List[str]:
    """The PLC's position rules, checked on our own output before writing.
    Twin of the PLC team's ``split_recipe_db.py --check`` for the chain lines."""
    err = []
    n = len(lines)
    cmds = [l.cmd for l in lines]
    if n < 2 or cmds[-1] != CMD_PROGRAM_END:
        err.append("END is not the last line")
    for i, c in enumerate(cmds):
        if c == CMD_CHAIN_STAGE and i != 0:
            err.append(f"STAGE at line {i}, only line 0 allowed")
        if c == CMD_CHAIN_LINK and i != n - 2:
            err.append(f"LINK at line {i}, only line {n - 2} allowed")
    if stage_no > 1:
        if cmds[0] != CMD_CHAIN_STAGE or lines[0].param != stage_no:
            err.append("line 0 is not the right STAGE")
        entries = [i for i, c in enumerate(cmds) if c == CMD_CHAIN_ENTRY]
        if len(entries) != 1 or not (1 <= entries[0] <= ENTRY_LAST_LINE):
            err.append(f"ENTRY must be exactly once within lines 1..{ENTRY_LAST_LINE}")
    elif CMD_CHAIN_STAGE in cmds or CMD_CHAIN_ENTRY in cmds:
        err.append("the first stage carries STAGE or ENTRY")
    if stage_no < stages:
        if n < 2 or cmds[n - 2] != CMD_CHAIN_LINK:
            err.append("LINK missing before END")
        elif lines[n - 2].param != first_slot + stage_no:
            err.append("LINK points at the wrong slot")
    elif CMD_CHAIN_LINK in cmds:
        err.append("the last stage carries a LINK")
    for l in lines:
        if l.cmd in (CMD_CHAIN_STAGE, CMD_CHAIN_LINK, CMD_CHAIN_ENTRY) and l.f != chain_id:
            err.append("chain id differs between lines")
            break
    return err


def write_stages(conv: GCodeToSCLConverter, stages, *, first_slot: int,
                 chain_id: int, title: str, params: dict,
                 custom_array_size, chunk_size, emit_checksum: bool = True):
    """SCL text of every stage, as ``[(db_name, scl_text, line_count)]``.

    ``conv`` is the converter that parsed the whole program (its settings and
    continuous-motion stats are reused). Raises ValueError('CHAIN:...') when a
    stage breaks the PLC's chain rules, or the converter's own errors
    ('GEOMETRY:', 'TOOL_TABLE:', 'LIMIT_EXCEEDED:').
    """
    total = len(stages)
    slots = "-".join(str(first_slot + i) for i in range(total))
    out = []
    for k, lines in enumerate(stages):
        no = k + 1
        errs = check_stage(lines, no, total, chain_id, first_slot)
        if errs:
            raise ValueError(f"CHAIN:stage {no}: " + "; ".join(errs))
        st = GCodeToSCLConverter(emit_pass_markers=conv.emit_pass_markers,
                                 continuous_motion=conv.continuous_motion)
        st.lines = lines
        st.continuous_stats = conv.continuous_stats
        st.min_x, st.max_x, st.min_z, st.max_z = stage_bounds(lines)
        db = f"DB_RecipeProgram{first_slot + k}"
        header = [f"RECIPE CHAIN: id {chain_id}, stage {no} of {total}, slots {slots}",
                  ("Head stage: starts the part." if no == 1 else
                   "Later stage: lines up to ENTRY run only when started on its own."),
                  ("Last stage: ends the part." if no == total else
                   f"Hands over to DB_RecipeProgram{first_slot + no} (LINK)."),
                  "Load ALL stages of this export together; a different chain id is refused."]
        text = st.generate_scl(db, stage_title(title, no, total), params=params,
                               custom_array_size=custom_array_size,
                               chunk_size=chunk_size, emit_checksum=emit_checksum,
                               chain_header=header)
        out.append((db, text, len(lines)))
    return out
