"""Recipe chain (CMD=96/97/98) — letter_spinningcam_recipe_chain.md + _2.md.

What is pinned, most important first:

1. The PLC's POSITION rules: STAGE is line 0, LINK is line LineCount-2, ENTRY is
   exactly once within lines 1..15, END is last, the chain id is the same on
   every chain line, LINK names the next slot.
2. Splits only where an op or a forward pass begins — never inside a pass, and
   a back pass stays with its forward pass.
3. The entry block: tool FIRST, then spindle, then the BackSupport rebuilt from
   the state the program left it in (the letter's four rows).
4. The split retract: G0 (CMD=0, PLC letter 3), the last motion before LINK,
   away from the part the way the machine's own retract goes; only when the
   tool is still at the end of a pass (not after a G0, not after a tool
   change); never below 0.
5. Every stage fits its slot, and the cost model equals the lines built.
6. Without the chain nothing changes: parse_gcode emits no 96/97/98, and a
   hand-written M96/M97/M98 is refused.

Run:  python _test_recipe_chain.py
"""
import sys

from recipe_to_scl import (
    GCodeToSCLConverter, check_scl_geometry,
    CMD_CHAIN_ENTRY, CMD_CHAIN_STAGE, CMD_CHAIN_LINK, CMD_PROGRAM_END,
    CMD_TOOL_CHANGE, CMD_SPINDLE_ON, CMD_OP_MARKER, CMD_PASS_MARKER,
    CMD_LINEAR, CMD_LINEAR_CONTINUOUS, CMD_RAPID,
)
import recipe_chain as rc

FAILED = []


def check(name, cond, detail=""):
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name}" + (f"  -- {detail}" if detail else ""))
        FAILED.append(name)


def program(n_ops=3, passes=6, pts=12, backsupport=("M40 P5",), back_pass_op=1,
            op_extra=None):
    """Synthetic recipe G-code shaped like generate_gcode(for_recipe=True)."""
    g = ["(--- OPERASYONLAR ---)"]
    for o in range(1, n_ops + 1):
        g.append(f"(Op{o}: ROUGHING, {passes} paso, T00{o}, R=40mm, RPM=600.0, mm_min=300.0)")
    g.append("(--- PROGRAM START ---)")
    g.extend(backsupport)
    for o in range(1, n_ops + 1):
        g.append(f"(--- OP {o} START: ROUGHING ---)")
        g.append(f"M6 T00{o}")
        g.append(f"G97 S{500 + 100 * o} M3")
        for line in (op_extra or {}).get(o, []):
            g.append(line)
        for p in range(1, passes + 1):
            g.append(f"(--- OP {o}: ROUGHING - PASO {p} ---)")
            g.append(f"G0 X{200 + p:.3f} Z{10 + o:.3f}")
            for k in range(pts):
                g.append(f"G1 X{190 - k + p:.3f} Z{20 + 3 * k + o:.3f} F300")
            g.append(f"G0 X{220 + p:.3f} Z{60 + o:.3f} (Retract Op{o} P{p})")
            if o == back_pass_op:
                g.append(f"(--- OP {o}: ROUGHING - BACK PASS {p} ---)")
                g.append(f"G1 X{215 + p:.3f} Z{40 + o:.3f} F300")
    g.append("M41 P3")
    g.append("M30")
    return "\n".join(g)


def parse(gcode, markers=False, cont=None):
    c = GCodeToSCLConverter(emit_pass_markers=markers, continuous_motion=cont)
    c.parse_gcode(gcode)
    return c


PARAMS = {"turret_slots": [{"code": 1, "angle": 0.0}, {"code": 2, "angle": 90.0},
                           {"code": 3, "angle": 180.0}],
          "turret_auto_angles": False, "roller_positive_x_side": True,
          "retract_z": 50.0}


def stage_rules(stages, first, cid):
    errs = []
    for k, st in enumerate(stages):
        errs += rc.check_stage(st, k + 1, len(stages), cid, first)
    return errs


# ── 1. boundaries ────────────────────────────────────────────────────────────
print("boundaries")
c = parse(program())
kinds = [(k, o, p) for (_, k, o, p) in c.boundaries]
check("one op boundary per op", sum(1 for k in kinds if k[0] == "op") == 3)
check("one pass boundary per forward pass", sum(1 for k in kinds if k[0] == "pass") == 18)
check("back pass is not a boundary",
      all(c.lines[i].pass_label == f"Op{o} P{p}" or k == "op"
          for (i, k, o, p) in c.boundaries if i < len(c.lines)))
check("no chain lines without the chain",
      not any(l.cmd in (CMD_CHAIN_ENTRY, CMD_CHAIN_STAGE, CMD_CHAIN_LINK) for l in c.lines))
# the inserted default spindle shifts the indices
c2 = parse("(--- OP 1 START: X ---)\n(--- OP 1: X - PASO 1 ---)\nG0 X1 Z1\nG1 X2 Z2 F100\nM30")
check("boundary indices follow the inserted spindle-on",
      [i for (i, *_r) in c2.boundaries] == [1, 1] and c2.lines[1].cmd == CMD_RAPID)

for m in ("M96", "M97 P1", "M98 P2"):
    try:
        parse(f"G0 X1 Z1\n{m}\nM30")
        check(f"{m} refused", False)
    except ValueError as e:
        check(f"{m} refused", str(e).startswith("RESERVED_CMD:"), str(e))

# ── 2. planning and position rules ───────────────────────────────────────────
print("planning")
prog = rc.ChainProgram(c.lines, c.boundaries, markers=False)
cap = 120
need = prog.stages_needed(cap)
check("program needs several slots at cap 120", need is not None and need >= 3, need)
splits, used = prog.plan(cap, need)
check("plan fits", splits is not None and len(splits) == need - 1)
costs = prog.stage_costs(splits)
check("every stage within the slot", all(x <= cap for x in costs), costs)
stages = prog.build(splits, 6, 4711, rc.retract_delta(PARAMS, 10, 10))
check("cost model == lines built", [len(s) for s in stages] == costs,
      f"{[len(s) for s in stages]} vs {costs}")
check("PLC position rules hold", not stage_rules(stages, 6, 4711), stage_rules(stages, 6, 4711))
check("LINK params are the next slots",
      [s[-2].param for s in stages[:-1]] == list(range(7, 6 + len(stages))))
check("STAGE params are 2..n", [s[0].param for s in stages[1:]] == list(range(2, len(stages) + 1)))
check("chain id on every chain line",
      all(l.f == 4711 for s in stages for l in s
          if l.cmd in (CMD_CHAIN_ENTRY, CMD_CHAIN_STAGE, CMD_CHAIN_LINK)))
check("head has no STAGE/ENTRY",
      not any(l.cmd in (CMD_CHAIN_STAGE, CMD_CHAIN_ENTRY) for l in stages[0]))
# no pass is cut: every program motion line appears exactly once, in order
body = [l for s in stages for l in s if l.pass_label and not l.pass_label.startswith("split")]
orig = [l for l in c.lines if l.pass_label]
check("program lines all present, once, in order",
      [(l.cmd, l.x, l.z) for l in body] == [(l.cmd, l.x, l.z) for l in orig])
for s, nxt in zip(splits, stages[1:]):
    first_prog = next(l for l in nxt if l.pass_label)
    check(f"stage after {s.label()} starts at a pass start",
          first_prog.pass_label == s.label() or s.kind == "op")

# fewer slots than needed -> no plan; more -> program decides
check("too few slots -> None", prog.plan(cap, need - 1)[0] is None)
check("spare slots are not filled", len(prog.plan(cap, need + 2)[0]) == need - 1)
check("fits one slot -> no split", prog.plan(10 ** 6, 3)[0] == [])

# ── 3. saved choices ─────────────────────────────────────────────────────────
print("saved split choices")
opts = prog.options(cap, need + 1, None, 0)
early = opts[0]
sp2, used2 = prog.plan(cap, need + 1, [early.key])
check("a saved split that still works is used", used2 and sp2[0] is early)
sp3, used3 = prog.plan(cap, need, [["pass", 99, 1]])
check("a saved split that no longer exists falls back to auto",
      not used3 and [s.key for s in sp3] == [s.key for s in splits])
check("every option leaves the rest room",
      all(prog.greedy(cap, o, limit=need) is not None for o in opts))

# ── 4. entry block ───────────────────────────────────────────────────────────
print("entry block")


def entry_at(back, extra=None):
    cc = parse(program(n_ops=2, passes=2, pts=3, backsupport=back, op_extra=extra))
    pg = rc.ChainProgram(cc.lines, cc.boundaries, markers=False)
    sp = pg.split_by_key(["op", 2])
    return [(l.cmd, l.param) for l in sp.entry]


e = entry_at(("M40 P5",))
check("tool first, then spindle", e[:2] == [(CMD_TOOL_CHANGE, 1), (CMD_SPINDLE_ON, 60)], e)
check("extended -> CMD=40 same Param", e[2:] == [(40, 5)], e)
check("slack -> CMD=40, CMD=41 P1", entry_at(("M40 P7", "M41 P1"))[2:] == [(40, 7), (41, 1)])
check("retracting -> nothing", entry_at(("M40 P7", "M41 P1", "M41 P2"))[2:] == [])
check("released -> nothing", entry_at(("M40 P7", "M41 P2", "M41 P3"))[2:] == [])
check("never extended -> nothing", entry_at(())[2:] == [])
check("state follows the program, not the start",
      entry_at(("M40 P7",), {1: ["M41 P1"]})[2:] == [(40, 7), (41, 1)])
check("entry within the PLC's 15 lines", all(len(s.entry) + 1 <= rc.ENTRY_LAST_LINE
                                            for s in prog.splits))

# ── 5. pass markers ──────────────────────────────────────────────────────────
print("pass markers")
cm = parse(program(), markers=True)
pm = rc.ChainProgram(cm.lines, cm.boundaries, markers=True)
sp_pass = pm.split_by_key(["pass", 2, 3])
sp_op = pm.split_by_key(["op", 2])
st = pm.build([sp_pass], 1, 9, (1.0, 1.0))[1]
i_entry = next(i for i, l in enumerate(st) if l.cmd == CMD_CHAIN_ENTRY)
check("pass split repeats CMD=50 right after ENTRY",
      st[i_entry + 1].cmd == CMD_OP_MARKER and st[i_entry + 1].param == 2)
check("... followed by the pass's own CMD=51",
      st[i_entry + 2].cmd == CMD_PASS_MARKER and st[i_entry + 2].param == 3)
st = pm.build([sp_op], 1, 9, (1.0, 1.0))[1]
i_entry = next(i for i, l in enumerate(st) if l.cmd == CMD_CHAIN_ENTRY)
check("op split: no repeat, the op's own CMD=50 follows",
      st[i_entry + 1].cmd == CMD_OP_MARKER and
      sum(1 for l in st if l.cmd == CMD_OP_MARKER and l.param == 2) == 1)
check("markers cost counted", len(pm.build([sp_pass], 1, 9, (1, 1))[1]) ==
      pm.stage_costs([sp_pass])[1])

# ── 6. split retract ─────────────────────────────────────────────────────────
print("split retract")
check("positive side: +X +Z", rc.retract_delta(PARAMS, 10, 10) == (10.0, 10.0))
check("negative side, negative retract_z: -X -Z (ID111)",
      rc.retract_delta({"roller_positive_x_side": False, "retract_z": -20}, 10, 10)
      == (-10.0, -10.0))
check("typed sign ignored", rc.retract_delta(PARAMS, -10, -5) == (10.0, 5.0))
check("diameter mode doubles X",
      rc.retract_delta({"machine_output_diameter_mode": True}, 10, 10) == (20.0, 10.0))
check("inverted axes flip", rc.retract_delta(
    {"machine_invert_x": True, "machine_invert_z": True}, 10, 10) == (-10.0, -10.0))
MOTION = (CMD_RAPID, CMD_LINEAR, CMD_LINEAR_CONTINUOUS)


def last_prog_motion(stage):
    return [l for l in stage if l.cmd in MOTION
            and not (l.pass_label or "").startswith("split")][-1]


# passes that end with their own G0 retract: the tool is already away -> none
def prev_motion_cmd(pr, sp):
    return pr.lines[[i for i in range(sp.index) if pr.lines[i].cmd in MOTION][-1]].cmd


g0_splits = [s for s in prog.splits if prev_motion_cmd(prog, s) == CMD_RAPID]
check("splits after a G0 need no retract",
      g0_splits and not any(s.retract for s in g0_splits))
sg = g0_splits[0]
stg = prog.build([sg], 1, 9, (10.0, 10.0))
check("after a G0: LINK follows the program's own last line",
      stg[0][-3] is not None and not (stg[0][-3].pass_label or "").startswith("split")
      and stg[0][-2].cmd == CMD_CHAIN_LINK)
check("after a G0: cost model == lines built",
      [len(x) for x in stg] == prog.stage_costs([sg]))

# passes without their own retract (tool still at the end of the pass) -> G0
nr = parse("\n".join(l for l in program().splitlines() if "(Retract" not in l))
pn = rc.ChainProgram(nr.lines, nr.boundaries, markers=False)
sp_g1 = pn.split_by_key(["pass", 2, 3])
check("tool at the end of a pass -> retract", sp_g1 is not None and sp_g1.retract)
stn = pn.build([sp_g1], 1, 9, rc.retract_delta(PARAMS, 10, 10))
r = stn[0][-3]
pos = sp_g1.pos
check("retract is G0 (CMD=0, F=0), last line before LINK",
      r.cmd == CMD_RAPID and r.f == 0 and stn[0][-2].cmd == CMD_CHAIN_LINK)
check("retract = stop point + delta", (r.x, r.z) == (pos[0] + 10.0, pos[1] + 10.0),
      f"{(r.x, r.z)} from {pos}")
check("with retract: cost model == lines built",
      [len(x) for x in stn] == pn.stage_costs([sp_g1]))
# a tool change after the last motion: the tool is at the tool change point
sp_tc = pn.split_by_key(["pass", 2, 1])
check("tool change after the last motion -> no retract",
      sp_tc is not None and not sp_tc.retract)
check("op start before the tool change, tool at the pass end -> retract",
      pn.split_by_key(["op", 2]).retract)
# never below 0
stz = pn.build([sp_g1], 1, 9, (-10000.0, -10000.0))
rz = stz[0][-3]
check("retract clamped at 0", (rz.x, rz.z) == (0.0, 0.0), (rz.x, rz.z))
check("no stage coordinate below 0", all(
    l.x >= 0 and l.z >= 0 for st in stz for l in st if l.cmd in MOTION))
# mixed plan: costs still exact
spm, _ = pn.plan(cap, pn.stages_needed(cap))
check("mixed plan: cost model == lines built",
      [len(x) for x in pn.build(spm, 1, 9, (1.0, 1.0))] == pn.stage_costs(spm))
# continuous motion: the move before the retract must not blend into it
NR_G = "\n".join(l for l in program().splitlines() if "(Retract" not in l)
cc = parse(NR_G, cont={"scan_time_s": 0.1, "corner_tol_mm": 0.1, "feed_min": 30,
                            "reversal_deg": 90.0, "stop_slowdown": False})
pc = rc.ChainProgram(cc.lines, cc.boundaries, markers=False)
spc, _ = pc.plan(cap, pc.stages_needed(cap))
stc = pc.build(spc, 1, 5, (1.0, 1.0))
before = last_prog_motion(stc[0])
check("no CMD=2 straight into the hand-over", before.cmd != CMD_LINEAR_CONTINUOUS)
check("whole-program list untouched by build",
      [l.cmd for l in cc.lines] == [l.cmd for l in parse(NR_G, cont={
          "scan_time_s": 0.1, "corner_tol_mm": 0.1, "feed_min": 30,
          "reversal_deg": 90.0, "stop_slowdown": False}).lines])

# ── 7. the files ─────────────────────────────────────────────────────────────
print("files")
files = rc.write_stages(c, stages, first_slot=6, chain_id=4711, title="ProductA",
                        params=PARAMS, custom_array_size=800, chunk_size=100)
check("one file per stage, DB names follow the slots",
      [d for d, _, _ in files] == [f"DB_RecipeProgram{6 + i}" for i in range(len(stages))])
for d, text, n in files:
    rep = check_scl_geometry(text)
    check(f"{d}: geometry + checksum", rep["ok"] and rep["computed_checksum"] == rep["checksum"],
          rep["errors"])
    check(f"{d}: 8 x 100", "// CHUNKS: 8 x 100" in text)
check("sName shows the stage", f"Header.sName := 'ProductA 2/{len(stages)}';" in files[1][1])
check("identical tool table on every stage",
      len({"\n".join(l for l in t_.splitlines() if "ToolCode_List" in l or "ToolAngle_List" in l
                     or "ToolCount" in l or "AutoCalcAngles" in l) for _, t_, _ in files}) == 1)
check("title keeps the suffix within 20",
      rc.stage_title("A very long product name", 3, 10) == "A very long pro 3/10"
      and len(rc.stage_title("A very long product name", 3, 10)) <= 20)
ids = {rc.new_chain_id() for _ in range(50)}
check("chain id in 1..32767 and varies", all(1 <= i <= 32767 for i in ids) and len(ids) > 40)

# a broken stage is refused before writing
bad = [list(s) for s in stages]
bad[1] = bad[1][1:]
try:
    rc.write_stages(c, bad, first_slot=6, chain_id=4711, title="X", params=PARAMS,
                    custom_array_size=800, chunk_size=100)
    check("a stage without STAGE is refused", False)
except ValueError as e:
    check("a stage without STAGE is refused", str(e).startswith("CHAIN:"), str(e))

print()
if FAILED:
    print(f"FAILED {len(FAILED)}: " + ", ".join(FAILED))
    sys.exit(1)
print("all passed")
