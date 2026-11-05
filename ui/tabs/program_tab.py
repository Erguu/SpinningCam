import copy
import re
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from ui.dialogs.zone_manager import ZoneManager
from ui.dialogs.tool_manager import ToolManager
from ui.helpers_ui import _fmt_num, scroll_not_edit
from i18n import t
from ui import dialog_sizing
from path_generator import (NO_PASS_OP_TYPES, op_builds_back_pass,
                            op_forward_passes,
                            op_toolpath_stride, point_surface_x,
                            conformal_is_inherited, resolve_conformal,
                            resolve_point_mode, resolve_point_motion,
                            resolve_retract_motion, retract_motion_is_risky,
                            resolve_speed_mode, speed_mode_choices,
                            MACHINE_ZERO, PLUNGE_REF_KEY, resolve_plunge_ref,
                            bend_x_to_real, machine_zero_to_real,
                            real_to_machine_zero)
import pass_colors
import pass_lock
import batch_fields

# Accurate default each op-parameter field falls back to when left empty.
# Sourced from the op.get(key, DEFAULT) fallbacks in path_generator.py so the
# faded hint is guaranteed to match real behaviour. A number is shown as
# "default <n>"; a string is shown verbatim (used for relative defaults that
# fall back to another field, e.g. "= Feed").
# clearance is handled per-op-type via the default_hint argument at its two call
# sites (roughing = target_clearance, finishing = allowance+safety).
# exit_bow is intentionally absent: unset/empty means "off" (0 mm bow, i.e. the
# exit falls back to the arc/straight default), so there is no honest constant to
# show as a faded hint — an empty field already reads as "no bow".
OP_PARAM_DEFAULTS = {
    # ── Fixed-constant defaults ──────────────────────────────────────────
    "count": 1,
    "mandrel_link_max_mm": 15,   # mandrel_end_link.DEFAULT_MAX_MM
    "start_z": 10,
    "p1_x": 40,
    "p1_z": 50,
    "p3_z": -20,
    "rot": 0,
    "pass_angle": "off",            # empty = angle feature disabled
    "progressive_angle_end": 180,
    "progressive_reach_end": 30,
    "reach_blank_factor": 1.0,
    "p2_z_extend": 0,
    "p2_radius": 0,
    "p2_radius_max_points": "off",  # empty = no cap on the fillet's PLC point count (#99)
    "exit_max_points": "off",       # empty = no cap on the exit leg's PLC point count (#101)
    "stop_short_mm": "off",         # empty = the inward stroke runs to its normal end
    "exit_bow_bias": 0.5,
    "spline_bow_bias": 0.5,
    "exit_mid_t": 0.5,
    "exit_mid_rotation": 0,
    "exit_mid_radius": "off",       # empty = exit curl disabled (#92)
    "exit_mid_radius_end": "off",   # empty = constant radius (no spiral)
    "proj_extend_bottom": 0,
    "proj_extend_top": 0,
    "contact_zone_mm": 0,
    "tilt_start": 0,
    "tilt_end": 0,
    "tilt_offset": 0,
    "tool_change_dx": 0,
    "tool_change_dz": 0,
    "back_pass_arc_x": 0,
    "back_pass_arc_z": 0,
    "speed": 200,                   # falls back to global surface_speed_m_min
    "feed": 300,                    # falls back to global feed_rate_mm_min
    # ── Variable defaults — fall back to another value ───────────────────
    "p3_x": "= P1 X",
    "feed_contact": "= Feed",
    "feed_contact_end": "= Feed Contact",
    "back_pass_feed": "= Feed",
    "end_z": "= mandrel top",
    "plunge_end_x": "= center + 50",
    "plunge_end_z": 0,
    "plunge_start_x": "= End X + retract",
    "plunge_start_z": "= End Z",
    "tool_change_x": "= home X",
    "tool_change_z": "= home Z",
    "point_x": 0,
    "point_z": 0,
    "point_standoff": 0,
    "point_dx": 0,
    "point_dz": 0,
}


# ══════════════════════════════════════════════════════════════════════════
# Customize View — configurable columns + Basic/Advanced field visibility.
#
# These tables drive the "Customize View" dialog and the Program-tab op editor.
# OP_PARAM_UNIVERSE is the master list of every parameter each op *type* can
# render — it is hand-kept in sync with on_op_select() (same maintenance
# contract as OP_PARAM_DEFAULTS above). If you add/remove a field in
# on_op_select, mirror it here or it won't be taggable/columnable.
#
# OP_PARAM_LABELS maps each key to an i18n label key (reused for both the
# customize rows and the tree column headers). _DEFAULT_BASIC / _DEFAULT_COLUMNS
# seed a program that has no saved op_view_config yet (per-program config lives
# in params["op_view_config"]; see _view_cfg / _default_cfg).
# ══════════════════════════════════════════════════════════════════════════

_UNIVERSE_COMMON = ["speed_mode", "speed", "feed_mode", "feed"]

# Per-op tool-change position (2026-07-21). Applies to any op type; only takes
# effect on the op that first needs a new tool. Default mode "global" = home.
_TOOL_CHANGE_KEYS = ["tool_change_mode", "tool_change_x", "tool_change_z",
                     "tool_change_dx", "tool_change_dz", "tool_change_simultaneous"]

# Cutting / bending geometry: an explicit start and end for the feed line. These
# replaced the old z_pos + plunge_x pair, where the start was hidden and derived
# from the retract offset (see config_schema.migrate_bend_points).
# plunge_ref (2026-11-05): "mandrel" (default) or "machine_zero" = the four
# numbers are typed as the HMI shows them (path_generator.resolve_bend_points).
_CUT_BEND_POINTS = ["plunge_ref", "plunge_start_x", "plunge_start_z", "plunge_end_x", "plunge_end_z"]

# Point op (2026-09-03): one setpoint plus how the axes get there.
# Deliberately NO retract keys — a retract runs after the move and would undo
# the position that is the whole point of the operation.
#
# point_mode decides which of the position fields are live (2026-09-03b):
#   absolute -> point_x, point_z          surface  -> point_z, point_standoff
#   relative -> point_dx, point_dz        home     -> point_dx, point_dz
#   machine_zero -> point_x, point_z (typed as the HMI shows them)
# All of them stay in the universe so they remain columnable and batch-editable
# whatever mode an op is in; the editor shows only the live ones.
_POINT_KEYS = ["point_mode", "point_x", "point_z", "point_standoff",
               "point_dx", "point_dz", "point_motion", "point_rapid"]

# Op types with no per-pass geometry: nothing to split, unite, tabulate, or fit
# a reach/angle to. Cutting and bending are one typed feed line; a Point is one
# typed positioning move. Kept as one name so a future type cannot be added to
# four guards and missed in the fifth - and ALIASED to the engine's own tuple,
# not restated, so the editor and the path builder cannot disagree about which
# types those are.
_NO_PASS_OP_TYPES = NO_PASS_OP_TYPES

# Lock marker. NOT the 🔒 emoji: Tk on Windows draws it tiny and pale grey, and
# on a tinted row it vanished (user, 2026-10-16). ⚿ (U+26BF, squared key) is a
# solid black glyph from Segoe UI Symbol — checked by screenshot at the app's
# DPI scaling.
LOCK_GLYPH = "⚿"

OP_PARAM_UNIVERSE = {
    "roughing": _UNIVERSE_COMMON + _TOOL_CHANGE_KEYS + [
        "name", "tool_id", "count", "single_pass_sync", "direction",
        "tilt_mode", "tilt_start", "tilt_end", "tilt_offset",
        "start_z", "end_z", "p2_z_extend",
        "proj_extend_bottom", "proj_extend_top",
        "retract_x", "retract_z", "retract_motion",
        # Mandrel-end link (mandrel_end_link.py): only live on reverse ops and ops
        # with a back pass; the editor shows it only there.
        "no_retract_mandrel_end", "mandrel_link_max_mm",
        "pass_shape", "p2_radius", "p2_radius_max_points", "exit_max_points",
        "exit_arc_angle", "exit_bow", "exit_bow_bias",
        "spline_bow", "spline_bow_bias",
        # exit_mid_rotation is deliberately absent (#102): it is no longer an
        # editable op field, so listing it here would offer a column and a batch
        # target for something the panel cannot show. The engine still READS it
        # from older files — see exit_breaks.legacy_break.
        "exit_bow_trim",
        "exit_mid_t", "exit_mid_radius", "exit_mid_radius_end", "exit_mid_trim",
        "conformal_clearance_operation_specific",
        "approach_follow_surface", "p1_x", "p1_z", "p3_x", "p3_z", "reach",
        "reach_follow_blank", "reach_blank_factor", "reach_blank_offset",
        "pass_angle", "progressive_angle_enabled", "progressive_angle_end",
        "progressive_reach_enabled", "progressive_reach_end",
        "clearance", "rot",
        "contact_zone_mm", "feed_contact", "feed_contact_end",
        "back_pass_enabled", "back_pass_swapped", "back_pass_feed",
        "back_pass_arc_x", "back_pass_arc_z", "stop_short_mm",
        "start_from_last",
    ],
    "finishing": _UNIVERSE_COMMON + _TOOL_CHANGE_KEYS + [
        "name", "tool_id", "count", "direction",
        "tilt_mode", "tilt_start", "tilt_end", "tilt_offset",
        "start_z", "end_z", "proj_extend_bottom", "proj_extend_top",
        "retract_x", "retract_z", "retract_motion",
        "clearance", "pass_shape", "straight_line_mode",
        # Only reachable on a REVERSE finishing pass, which travels inward
        # like any other reverse pass; the editor gates it (stop_short.op_can_use).
        "stop_short_mm", "start_from_last",
    ],
    "cutting":  _UNIVERSE_COMMON + _TOOL_CHANGE_KEYS + _CUT_BEND_POINTS + ["name", "tool_id", "retract_x", "retract_z", "retract_motion"],
    "bending":  _UNIVERSE_COMMON + _TOOL_CHANGE_KEYS + _CUT_BEND_POINTS + ["name", "tool_id", "retract_x", "retract_z", "retract_motion"],
    "point":    _UNIVERSE_COMMON + _TOOL_CHANGE_KEYS + _POINT_KEYS + ["name", "tool_id"],
}

# Tilt fields only exist on tilt-arm machines; filtered out otherwise.
_TILT_KEYS = ("tilt_mode", "tilt_start", "tilt_end", "tilt_offset")

# key -> i18n label key (customize rows + column headers).
OP_PARAM_LABELS = {
    "name": "lbl_op_name",
    "speed_mode": "lbl_speed_mode", "speed": "vp_speed",
    "feed_mode": "lbl_feed_mode",   "feed": "vp_feed",
    "tool_id": "lbl_tool_id", "count": "lbl_pass_count", "direction": "lbl_direction",
    "single_pass_sync": "lbl_single_pass_sync",
    "tilt_mode": "lbl_tilt_mode", "tilt_start": "lbl_tilt_start",
    "tilt_end": "lbl_tilt_end", "tilt_offset": "lbl_tilt_offset",
    "tool_change_mode": "lbl_tc_mode",
    "tool_change_x": "lbl_tc_x", "tool_change_z": "lbl_tc_z",
    "tool_change_dx": "lbl_tc_dx", "tool_change_dz": "lbl_tc_dz",
    "tool_change_simultaneous": "lbl_tc_simul",
    "start_z": "lbl_zone_start", "end_z": "lbl_zone_end",
    "p2_z_extend": "lbl_p2z_extend",
    "proj_extend_bottom": "lbl_proj_bottom", "proj_extend_top": "lbl_proj_top",
    "retract_x": "lbl_op_retract_x", "retract_z": "lbl_op_retract_z",
    "retract_motion": "lbl_retract_motion",
    "no_retract_mandrel_end": "lbl_no_retract_mandrel_end",
    "mandrel_link_max_mm": "lbl_mandrel_link_max",
    "plunge_ref": "lbl_plunge_ref",
    "plunge_start_x": "lbl_bend_start_x", "plunge_start_z": "lbl_bend_start_z",
    "plunge_end_x": "lbl_bend_end_x",     "plunge_end_z": "lbl_bend_end_z",
    "point_mode": "lbl_point_mode",
    "point_x": "lbl_point_x", "point_z": "lbl_point_z",
    "point_standoff": "lbl_point_standoff",
    "point_dx": "lbl_point_dx", "point_dz": "lbl_point_dz",
    "point_motion": "lbl_point_motion", "point_rapid": "lbl_point_rapid",
    "clearance": "lbl_clearance", "pass_shape": "lbl_shape_mode",
    "straight_line_mode": "lbl_straight_line",
    "p2_radius": "lbl_p2_radius", "p2_radius_max_points": "lbl_p2_max_pts",
    "exit_max_points": "lbl_exit_max_pts",
    "exit_arc_angle": "lbl_exit_arc",
    "exit_bow": "lbl_exit_bow", "exit_bow_bias": "lbl_exit_bow_bias",
    "exit_bow_trim": "lbl_exit_bow_trim",
    "spline_bow": "lbl_spline_bow", "spline_bow_bias": "lbl_spline_bow_bias",
    "exit_mid_t": "lbl_exit_mid_t",
    "exit_mid_radius": "lbl_exit_mid_radius", "exit_mid_trim": "lbl_exit_mid_trim",
    "exit_mid_radius_end": "lbl_exit_mid_radius_end",
    "conformal_clearance_operation_specific": "lbl_conformal_clr",
    "approach_follow_surface": "lbl_approach_surf",
    "p1_x": "lbl_p1x", "p1_z": "lbl_p1z", "p3_x": "lbl_p3x", "p3_z": "lbl_p3z",
    "reach": "lbl_reach",
    "reach_follow_blank": "lbl_reach_follow",
    "reach_blank_factor": "lbl_reach_factor",
    "stop_short_mm": "lbl_stop_short",
    "start_from_last": "lbl_start_from_last",
    "reach_blank_offset": "lbl_reach_offset",
    "pass_angle": "lbl_pass_angle",
    "progressive_angle_enabled": "lbl_progressive",
    "progressive_angle_end": "lbl_progressive_end",
    "progressive_reach_enabled": "lbl_progressive_reach",
    "progressive_reach_end": "lbl_reach_end",
    "rot": "lbl_rotation",
    "contact_zone_mm": "lbl_zone_size", "feed_contact": "lbl_feed_contact",
    "feed_contact_end": "lbl_feed_contact_end",
    "back_pass_enabled": "vp_back_pass", "back_pass_swapped": "lbl_swap_order",
    "back_pass_feed": "lbl_back_feed",
    "back_pass_arc_x": "lbl_back_arc_x", "back_pass_arc_z": "lbl_back_arc_z",
}

# Group toggles → dependent keys. When a toggle is hidden (advanced) its
# dependents are hidden too, so no orphaned sub-fields are left behind.
GROUP_DEPS = {
    "back_pass_enabled": ["back_pass_swapped", "back_pass_feed",
                          "back_pass_arc_x", "back_pass_arc_z"],
    "progressive_angle_enabled": ["progressive_angle_end"],
    "progressive_reach_enabled": ["progressive_reach_end"],
    "no_retract_mandrel_end": ["mandrel_link_max_mm"],
}

# Section header id -> keys under it. A header is hidden when none of its keys
# are currently visible (avoids stray empty section titles in Basic view).
SECTION_KEYS = {
    "speed_feed": ["speed_mode", "speed", "feed_mode", "feed"],
    "cut_bend_move": _CUT_BEND_POINTS,
    "point_move": _POINT_KEYS,
    "path_shape": ["pass_shape", "p2_radius", "p2_radius_max_points",
                   "exit_max_points",
                   "exit_arc_angle", "exit_bow",
                   "exit_bow_bias", "exit_bow_trim", "exit_mid_t",
                   "spline_bow", "spline_bow_bias",
                   "exit_mid_radius", "exit_mid_radius_end", "exit_mid_trim",
                   "conformal_clearance_operation_specific",
                   "approach_follow_surface", "p1_x", "p1_z", "p3_x", "p3_z", "reach",
                   "reach_follow_blank", "reach_blank_factor", "reach_blank_offset",
                   "progressive_reach_enabled", "progressive_reach_end"],
    "pass_angle": ["pass_angle", "progressive_angle_enabled",
                   "progressive_angle_end", "clearance", "rot"],
    "contact_zone": ["contact_zone_mm", "feed_contact", "feed_contact_end"],
    "back_pass": ["back_pass_enabled", "back_pass_swapped", "back_pass_feed",
                  "back_pass_arc_x", "back_pass_arc_z"],
}

# Per-type "basic" seed (everything else in the universe is advanced by default).
_DEFAULT_BASIC = {
    # single_pass_sync is BASIC: it only ever shows on a 1-pass op, and on those
    # it decides where the operator's own pass-table edits land. Hiding it
    # behind Advanced would leave the behaviour on with no visible way back.
    "roughing":  {"name", "speed_mode", "speed", "feed_mode", "feed", "tool_id", "count",
                  "single_pass_sync",
                  "direction", "start_z", "end_z", "clearance", "pass_shape"},
    "finishing": {"name", "speed_mode", "speed", "feed_mode", "feed", "tool_id", "count",
                  "direction", "start_z", "end_z", "clearance", "pass_shape",
                  "straight_line_mode"},
    "cutting":   {"name", "speed_mode", "speed", "feed_mode", "feed", "tool_id", "plunge_ref",
                  "plunge_start_x", "plunge_start_z", "plunge_end_x", "plunge_end_z"},
    "bending":   {"name", "speed_mode", "speed", "feed_mode", "feed", "tool_id", "plunge_ref",
                  "plunge_start_x", "plunge_start_z", "plunge_end_x", "plunge_end_z"},
    # A Point op is meant to be readable at a glance: everything it does is
    # basic. Speed/feed stay out — the move is a rapid unless the operator says
    # otherwise, and feed only matters once they do.
    "point":     {"name", "tool_id", "point_mode", "point_x", "point_z",
                  "point_standoff", "point_dx", "point_dz", "point_motion",
                  "point_rapid"},
}

# Per-type default column picks (subset of the universe).
_DEFAULT_COLUMNS = {
    "roughing":  ["count", "start_z", "end_z"],
    "finishing": ["count", "start_z", "end_z"],
    "cutting":   ["plunge_start_x", "plunge_start_z", "plunge_end_x", "plunge_end_z"],
    "bending":   ["plunge_start_x", "plunge_start_z", "plunge_end_x", "plunge_end_z"],
    "point":     ["point_mode", "point_x", "point_z", "point_motion"],
}

# ── Batch edit (#67) ─────────────────────────────────────────────────────
# Parameters that CAN be batch-edited at all: numeric scalars only (the batch
# modes are += / = / ×=). Strings, booleans and mode combos are excluded — the
# ── Copy naming (2026-09-02, user request) ───────────────────────────────
# Copies used to be "<name> (copy)", so copying a copy gave
# "Rough (copy) (copy) (copy)" — unreadable after a few duplications, which is
# exactly what people do when building a program out of one tuned operation.
# A trailing COUNTER instead: "Rough" → "Rough 2" → "Rough 3".
_NAME_TAIL_NUM = re.compile(r"^(.*?)[\s_-]*(\d+)$")


def _copy_suffix_variants():
    """Every language's old "(copy)" suffix, lowercased.

    All three, not just the active language: a name made in EN and reopened in
    TR still carries "(copy)", and leaving it in would put the very debris this
    change removes at the front of the new counted name.
    """
    try:
        from i18n import STRINGS
        vals = STRINGS.get("lbl_copy_suffix", {}).values()
    except Exception:
        vals = ()
    return tuple(f"({str(v).lower()})" for v in vals) or ("(copy)",)


def strip_copy_suffixes(name):
    """Drop any number of trailing legacy "(copy)" markers. Pure."""
    s = (name or "").strip()
    marks = _copy_suffix_variants()
    changed = True
    while changed:
        changed = False
        low = s.lower()
        for m in marks:
            if low.endswith(m):
                s = s[: len(s) - len(m)].rstrip()
                changed = True
                break
    return s


def next_copy_name(name, existing):
    """Name for a copy of ``name``, avoiding everything in ``existing``.

    "Rough"   → "Rough 2"      (no number yet: the original is implicitly 1)
    "Rough 1" → "Rough 2"      (continues the number, never "Rough 1 2")
    "Rough 2" → "Rough 3", or the first free number above it
    "Rough (copy)" → "Rough 2" (the legacy marker is dropped, not built on)

    ``existing`` is any iterable of names; the match is case-insensitive and
    whitespace-trimmed, because two operations differing only in case read as
    the same one in the list. Pure — callers add the result to their own set so
    a multi-op copy hands out distinct numbers.
    """
    base = strip_copy_suffixes(name)
    if not base:
        return ""
    taken = {str(x).strip().lower() for x in (existing or ()) if x}
    m = _NAME_TAIL_NUM.match(base)
    if m and m.group(1).strip():
        stem, n = m.group(1).strip(), int(m.group(2))
    elif m:
        stem, n = "", int(m.group(2))     # the name is just a number
    else:
        stem, n = base, 1
    while True:
        n += 1
        cand = f"{stem} {n}" if stem else str(n)
        if cand.strip().lower() not in taken:
            return cand


def _has_exit_waypoints(op):
    """#100: does ANY pass of this op carry a hand-drawn exit tail?

    One op-level answer, because the controls the tail supersedes (reach, pass
    angle, P3) are op-level: if even one pass ends at a waypoint, those fields no
    longer describe the whole operation and must stop pretending to.
    """
    try:
        import exit_waypoints as ew
        if ew.excluded_reason(op):
            return False
        for v in ((op or {}).get("pass_edits") or {}).values():
            if isinstance(v, dict) and ew.normalize(v.get("exit_points")):
                return True
    except Exception:
        pass
    return False


# Customize dialog only offers the Batch checkbox for keys in this set.
# Every NUMBER field of every row type (the +=/=/×= modes). Was a hand-kept
# list of 42; 15 number fields were missing from it (retract, tool-change
# position, point position, link distance...). Derived now, so a new field is
# batchable the day it is added to OP_PARAM_UNIVERSE.
_BATCH_ELIGIBLE = {k for _u in OP_PARAM_UNIVERSE.values() for k in _u
                   if batch_fields.kind(k) == batch_fields.NUMBER}
# Every field the Batch window offers (numbers + on/off + choices) — 2026-10-16.
# The Customize View "Batch" tick now means "favourite: list it first".
_BATCHABLE = {k for _u in OP_PARAM_UNIVERSE.values() for k in _u
              if batch_fields.kind(k) is not None}

# Integer-valued params: batch results are rounded and floored to 1.
_BATCH_INT_KEYS = {"count"}

# Default Batch ticks for a program with no saved config — the curated everyday
# subset; the user tunes it per program in Customize View (third checkbox).
_DEFAULT_BATCH_KEYS = {
    "speed", "feed", "count", "start_z", "end_z", "clearance",
    "reach", "reach_blank_factor", "pass_angle", "rot",
    "plunge_start_x", "plunge_start_z", "plunge_end_x", "plunge_end_z",
}


# #84 — preset border colors for the "highlight a parameter label" feature.
# name (stored in op_view_config[type]["highlight"][key]) -> hex drawn around
# the label's text in the property editor. Purely visual; no default highlights.
BORDER_COLORS = {
    "red":    "#e02424",
    "green":  "#2ca02c",
    "blue":   "#1f77b4",
    "orange": "#ff8c00",
    "purple": "#9467bd",
    "yellow": "#e0c000",
}


def _default_cfg(op_type):
    """Resolved fallback config for an op type with no saved op_view_config."""
    uni = OP_PARAM_UNIVERSE.get(op_type, [])
    basic = _DEFAULT_BASIC.get(op_type, set(uni))
    return {
        "columns":  [k for k in _DEFAULT_COLUMNS.get(op_type, []) if k in uni],
        "advanced": [k for k in uni if k not in basic],
        "batch":    [k for k in uni if k in _DEFAULT_BATCH_KEYS],
        # #84 — no parameter is highlighted by default.
        "highlight": {},
    }


class OpUndoStack:
    """Snapshot-based undo/redo history for the operations list (#66).

    Pure logic, no Tk — ProgramTab wraps it with the UI refresh, so it stays
    headless-testable (_test_undo.py). Each entry is (label, deep-copy of the
    ops list, selected index at snapshot time). Ops are plain JSON dicts, so a
    deep copy is cheap even for large programs. Per-session only: the owner
    clears it on project load. Semantics are the standard editor model: push
    records the state BEFORE a mutating action and clears redo; undo moves the
    current state to the redo stack and hands back the snapshot; redo is the
    mirror. Depth-limited — when full, the OLDEST snapshot drops off silently.
    """
    DEPTH = 50

    def __init__(self):
        self._undo = []
        self._redo = []

    def push(self, label, ops, sel_idx=None, extra=None):
        """``extra`` (#79): sidecar state restored together with the ops list —
        currently the legacy per-pass overrides dict (gui_pass_overrides), so
        clearing/altering them is undoable like everything else."""
        self._undo.append((label, copy.deepcopy(ops), sel_idx, copy.deepcopy(extra)))
        if len(self._undo) > self.DEPTH:
            self._undo.pop(0)
        self._redo.clear()

    def undo(self, current_ops, current_sel=None, current_extra=None):
        """Returns (label, ops_to_restore, sel_idx, extra) or None if nothing to undo."""
        if not self._undo:
            return None
        label, ops, sel, extra = self._undo.pop()
        self._redo.append((label, copy.deepcopy(current_ops), current_sel,
                           copy.deepcopy(current_extra)))
        return label, ops, sel, extra

    def redo(self, current_ops, current_sel=None, current_extra=None):
        """Returns (label, ops_to_restore, sel_idx, extra) or None if nothing to redo."""
        if not self._redo:
            return None
        label, ops, sel, extra = self._redo.pop()
        self._undo.append((label, copy.deepcopy(current_ops), current_sel,
                           copy.deepcopy(current_extra)))
        return label, ops, sel, extra

    def clear(self):
        self._undo.clear()
        self._redo.clear()

    @property
    def can_undo(self):
        return bool(self._undo)

    @property
    def can_redo(self):
        return bool(self._redo)


class ProgramTab:
    def __init__(self, parent_frame, app, ui_root, ui_helper):
        self.app = app
        self.ui_root = ui_root
        self.helper = ui_helper
        self.frame = parent_frame
        self._auto_calc_debounce_id = None
        # #66: snapshot undo/redo for op-list mutations (button/structural
        # actions only — per-field typing is deliberately not tracked).
        self._op_undo = OpUndoStack()
        # #67: op indices ticked in the ☑ column for batch editing. Cleared on
        # any structural mutation (indices would go stale) and on project load.
        self._batch_checked = set()
        # Quick batch ("change all selected", 2026-10-16): see _qb_sync.
        self._qb = None                 # {"op", "snap", "targets"} while armed
        self._qb_suspend = False        # an explicit action is changing rows
        self._qb_busy = False
        self._create_widgets()

    # ------------------------------------------------------------------
    # Pass Info helpers
    # ------------------------------------------------------------------

    def _op_logical_count(self, op):
        """Number of *forward* passes this op contributes (cutting/bending always 1).

        A Point op contributes ZERO — it is a positioning move, not a pass, and
        the engine appends no toolpath for it. Returning 1 here would shift every
        later pass's index by one and hand the pass navigator, the 3D highlight
        and the pass table someone else's pass.
        """
        return op_forward_passes(op)

    def _op_toolpath_stride(self, op):
        """Toolpath-list entries per forward pass: 2 when the engine really does
        add a back pass after each one, else 1.

        Delegates to the engine's own rule instead of re-deriving it from
        `back_pass_enabled` — a reverse pass IS the return stroke and gets no
        back pass, so the checkbox alone counted a path that is never built.
        """
        return op_toolpath_stride(op)

    def _get_pass_type_list(self):
        """Returns one (op_type, tool_id, is_back, r_tool, op_idx) tuple per actual entry in
        the calculated toolpaths list — accounting for the back pass, which
        inserts an extra entry after each forward pass when (and only when) the
        engine builds one. See _op_toolpath_stride."""
        result = []
        for op_i, op in enumerate(self.app.params.get("operations", [])):
            if not op.get("enabled", True):
                continue
            op_type = op.get("type", "roughing")
            tool_id = op.get("tool_id", "?")
            r_tool  = float(op.get("r_tool", 0.0))
            has_back = self._op_toolpath_stride(op) == 2
            for _ in range(self._op_logical_count(op)):
                result.append((op_type, tool_id, False, r_tool, op_i))
                if has_back:
                    result.append((op_type, tool_id, True, r_tool, op_i))
        return result

    def refresh_sim_controls(self):
        """Update Step button enabled state based on simulation status."""
        if not hasattr(self, "btn_step"):
            return
        sc = self.app.sim_controller
        if sc.is_running and sc.is_paused:
            self.btn_step.config(state="normal", bg="#4caf50")
        else:
            self.btn_step.config(state="disabled", bg="#b0bec5")

    def _compute_op_end_z(self):
        """Map op-index -> the CAM Z the op's last forming pass actually reaches,
        including p2_z_extend (which pushes the last pass past the planned Zone
        End Z). The value is computed authoritatively by the path generator
        while it builds the paths (path_generator.last_op_end_z), in the SAME
        CAM Z reference as the Zone Start/End Z the user sets — so the two
        columns line up. Empty until the toolpaths are calculated."""
        return dict(getattr(self.app.path_gen, "last_op_end_z", {}) or {})

    def refresh_pass_info(self):
        """Rebuild the pass-info text box from last_calculated_paths."""
        try:
            txt = self.txt_pass_info
        except AttributeError:
            return  # widget not yet built

        paths = getattr(self.app.path_gen, "last_calculated_paths", [])
        center_x = float(self.app.params.get("mandrel_pos_x_offset", 0.0))

        # Coordinate transform parameters (mirror what generate_gcode does)
        invert_x = self.app.params.get("machine_invert_x", False)
        invert_z = self.app.params.get("machine_invert_z", False)
        dir_x = -1.0 if invert_x else 1.0
        dir_z = -1.0 if invert_z else 1.0
        if self.app.params.get("origin_use_home", False):
            origin_x = float(self.app.params.get("home_x", 0.0))
            origin_z = float(self.app.params.get("home_z", 0.0))
        else:
            origin_x = float(self.app.params.get("machine_origin_x", 0.0))
            origin_z = float(self.app.params.get("machine_origin_z", 0.0))
        off_x = float(self.app.params.get("machine_gcode_offset_x", 0.0))
        off_z = float(self.app.params.get("machine_gcode_offset_z", 0.0))
        dia_mode = self.app.params.get("machine_output_diameter_mode", False)

        def to_machine(pt):
            x_out = ((pt[0] - origin_x) * dir_x) + off_x
            z_out = ((pt[2] - origin_z) * dir_z) + off_z
            if dia_mode:
                x_out *= 2.0
            return x_out, z_out

        pass_types = self._get_pass_type_list()

        # Tilt-arm (ID112): per-pass B start/end reference for the operator.
        tilt_arrays = getattr(self.app.path_gen, "last_tilt_angles", None)
        _tilt_kin = None
        if tilt_arrays is not None:
            try:
                from kinematics import get_kinematics
                _tilt_kin = get_kinematics(self.app.params)
            except Exception:
                pass

        txt.config(state="normal")
        txt.delete("1.0", "end")

        import numpy as np

        if not paths:
            txt.insert("end", t("pass_info_empty"), "dim")
            txt.config(state="disabled")
            return

        # "Start from last" MOVED a pass to meet the previous stroke, so the
        # Start Z that ran is not the Start Z that was typed. Said here, at the
        # top, where it is always on screen - a shift the operator cannot see is
        # the program moving on its own.
        _shifts = getattr(self.app.path_gen, "last_start_from_last_shifts", None) or []
        for _sh in _shifts:
            _typed, _used = _sh.get("start_z_typed"), _sh.get("start_z_used")
            _dz = f"{_sh.get('dz', 0.0):+.2f}"
            if _typed is None or _used is None:
                _msg = t("pass_info_shifted_plain").format(
                    op=_sh.get("op_name", "?"), dz=_dz)
            else:
                _msg = t("pass_info_shifted").format(
                    op=_sh.get("op_name", "?"),
                    typed=f"{_typed:.2f}", used=f"{_used:.2f}", dz=_dz)
            txt.insert("end", _msg + "\n", "dim")
        if _shifts:
            txt.insert("end", "\n")

        last_op_idx = -1
        all_ops = self.app.params.get("operations", [])

        for i, path in enumerate(paths):
            if len(path) == 0:
                continue

            entry   = pass_types[i] if i < len(pass_types) else ("roughing", "?", False, 0.0, -1)
            op_type = entry[0]
            tool_id = entry[1]
            is_back = entry[2]
            r_tool  = entry[3]
            op_idx  = entry[4] if len(entry) > 4 else -1

            # ── Per-operation zone reference block ──────────────────────
            if op_idx != last_op_idx:
                last_op_idx = op_idx
                if op_idx >= 0 and op_type not in ("cutting", "bending"):
                    try:
                        mzp = self.app.mandrel_mgr.profile_z
                        if mzp is not None and len(mzp) >= 2:
                            op_def   = all_ops[op_idx] if op_idx < len(all_ops) else {}
                            zone_sz  = float(op_def.get("start_z", float(mzp[0])))
                            zone_ez  = float(op_def.get("end_z",   float(mzp[-1])))

                            pos_x = bool(self.app.params.get("roller_positive_x_side", True))
                            sign  = 1.0 if pos_x else -1.0

                            home_x_cam = float(self.app.params.get("home_x", 0.0))
                            home_z_cam = float(self.app.params.get("home_z", 0.0))
                            hx, hz = to_machine((home_x_cam - sign * r_tool, 0, home_z_cam))

                            r_s = self.app.mandrel_mgr.get_radius_fast(zone_sz)
                            r_e = self.app.mandrel_mgr.get_radius_fast(zone_ez)
                            sx, szm = to_machine((center_x + sign * r_s, 0, zone_sz))
                            ex, ezm = to_machine((center_x + sign * r_e, 0, zone_ez))

                            txt.insert("end",
                                f" ROLLER TIP → MANDREL EDGE  (r={r_tool:.1f} mm) \n", "ref_hdr")
                            txt.insert("end",
                                f"  Zone Start (Z={zone_sz:.1f}):  "
                                f"ΔX={abs(hx-sx):>8.3f}   ΔZ={abs(hz-szm):>8.3f} mm\n"
                                f"  Zone End   (Z={zone_ez:.1f}):  "
                                f"ΔX={abs(hx-ex):>8.3f}   ΔZ={abs(hz-ezm):>8.3f} mm\n\n",
                                "ref")
                    except Exception:
                        pass

            tag_map = {"finishing": "finish_hdr", "cutting": "cut_hdr", "bending": "bend_hdr"}
            tag = tag_map.get(op_type, "rough_hdr")
            lbl_map = {"finishing": "FINISHING", "cutting": "CUTTING", "bending": "BENDING"}
            lbl = lbl_map.get(op_type, "ROUGHING")
            if is_back:
                lbl += " (BACK)"

            pts = np.array(path)

            txt.insert("end", f" Pass {i+1}  [{lbl}]  {tool_id} \n", tag)

            if op_type in ("cutting", "bending"):
                # Path is [start, end] — one feed line, both ends user-typed.
                s_xm, s_zm = to_machine(pts[0])
                e_xm, e_zm = to_machine(pts[-1])
                _len = float(np.linalg.norm(pts[-1] - pts[0]))
                txt.insert("end", f"  Start →  X: {s_xm:>8.3f}   Z: {s_zm:>8.3f}\n", "data")
                txt.insert("end", f"  End   →  X: {e_xm:>8.3f}   Z: {e_zm:>8.3f}\n", "contact")
                txt.insert("end", f"  Feed move length: {_len:>8.3f} mm\n", "data")
            else:
                # Start / End
                s_xm, s_zm = to_machine(pts[0])
                e_xm, e_zm = to_machine(pts[-1])

                # Closest to mandrel = minimum X distance from center_x
                x_dists = np.abs(pts[:, 0] - center_x)
                crit_idx = int(np.argmin(x_dists))
                c_xm, c_zm = to_machine(pts[crit_idx])
                crit_x_dist = float(x_dists[crit_idx])  # in CAM space

                # Tip X: shift roller center inward by r_tool in CAM space (display only)
                tip_xm, _ = to_machine((float(pts[crit_idx][0]) - r_tool, 0, float(pts[crit_idx][2])))

                txt.insert("end", f"  Start   →  X: {s_xm:>8.3f}   Z: {s_zm:>8.3f}\n", "data")
                txt.insert("end", f"  End     →  X: {e_xm:>8.3f}   Z: {e_zm:>8.3f}\n", "data")
                txt.insert("end", f"  Contact →  ctr X: {c_xm:>8.3f}   tip X: {tip_xm:>8.3f}"
                                   f"   Z: {c_zm:>8.3f}   (Δ: {crit_x_dist:.3f} mm)\n", "contact")

                # Reach = realized exit stroke |P2→P3| (contact → end), the physical
                # meaning of the 'reach' parameter, in mm.
                _reach_mm = float(np.hypot(pts[-1][0] - pts[crit_idx][0],
                                           pts[-1][2] - pts[crit_idx][2]))
                txt.insert("end", f"  Reach   →  |P2→P3|: {_reach_mm:>7.2f} mm\n", "data")

                # B-axis start→end (tilt-arm machines) — operator pre-run reference
                if tilt_arrays is not None and i < len(tilt_arrays):
                    _ta = tilt_arrays[i]
                    if _ta is not None and len(_ta) > 0:
                        _b0 = _tilt_kin.tilt_to_b(float(_ta[0]))  if _tilt_kin else float(_ta[0])
                        _b1 = _tilt_kin.tilt_to_b(float(_ta[-1])) if _tilt_kin else float(_ta[-1])
                        txt.insert("end", f"  Tilt    →  B: {_b0:>7.2f}°  →  {_b1:>7.2f}°\n", "data")
            txt.insert("end", "\n")

        txt.config(state="disabled")

    def _flush_entries(self):
        """Force-save all active entry widgets to params (call before destroying
        widgets or closing).

        Runs as a BULK operation: while the savers fire, each one DEFERS its table
        refresh, its recalc scheduling and any editor rebuild (see the _in_bulk_flush
        guards in refresh_ops_tree / _schedule_auto_calc / _schedule_forced_calc /
        on_op_select). We then do ONE refresh and at most one recalc at the end.
        Previously every field saver rebuilt the whole op table, so a single row
        click cost O(fields) full rebuilds (~1 s at 9 ops) — now it is one."""
        savers = self._active_entry_savers
        self._in_bulk_flush = True
        self._bulk_needs_refresh = False
        self._bulk_needs_calc = False
        self._bulk_needs_forced = False
        try:
            for fn in savers:
                try:
                    fn()
                except:
                    pass
        finally:
            self._in_bulk_flush = False
        # Collapse everything the savers asked for into a single pass.
        if self._bulk_needs_refresh:
            self.refresh_ops_tree()
        if self._bulk_needs_forced:
            self._schedule_forced_calc()
        elif self._bulk_needs_calc:
            self._schedule_auto_calc()

    # ------------------------------------------------------------------
    # Customize View — config resolver, field visibility, dynamic columns
    # ------------------------------------------------------------------

    def _universe_for(self, op_type):
        """Master parameter list for an op type, with tilt fields dropped on
        non-tilt-arm machines (they aren't rendered there)."""
        uni = OP_PARAM_UNIVERSE.get(op_type, [])
        adapter = getattr(self.app, "active_adapter", None)
        is_tilt = adapter is not None and adapter.get_kinematics() == "tilt_arm"
        if is_tilt:
            return list(uni)
        return [k for k in uni if k not in _TILT_KEYS]

    def _view_cfg(self, op_type):
        """Per-program view config for an op type, falling back to defaults.
        Never mutates params — the config is only materialised when the user
        edits it in the Customize dialog."""
        stored = self.app.params.get("op_view_config", {}).get(op_type)
        if not stored:
            return _default_cfg(op_type)
        return {"columns":  list(stored.get("columns", [])),
                "advanced": list(stored.get("advanced", [])),
                # Older saved configs predate the Batch column (#67): fall back
                # to the curated default. An explicit [] (user unticked all)
                # is respected — only a MISSING key falls back.
                "batch":    list(stored["batch"]) if "batch" in stored
                            else _default_cfg(op_type)["batch"],
                # #84 — per-param border color map ({key: color_name}); older
                # configs simply have none.
                "highlight": dict(stored.get("highlight", {}))}

    def _hidden_keys(self, op_type):
        """Set of param keys to hide from the editor for this op type given the
        global Advanced toggle. Expands group toggles to their dependents."""
        if self.app.params.get("op_view_show_advanced", False):
            return set()
        hidden = set(self._view_cfg(op_type)["advanced"])
        for parent, deps in GROUP_DEPS.items():
            if parent in hidden:
                hidden.update(deps)
        return hidden

    def _apply_field_visibility(self, op_type):
        """Hide advanced field rows (and now-empty section headers) from the
        property editor. Non-destructive: values are untouched, only hidden."""
        hidden = self._hidden_keys(op_type)
        children = self.f_prop_editor.winfo_children()
        if hidden:
            for w in children:
                pk = getattr(w, "_pkey", None)
                if pk is not None and pk in hidden:
                    w.pack_forget()
        # Section headers: hide when none of their member keys stay visible.
        rendered = {getattr(w, "_pkey", None) for w in children}
        rendered.discard(None)
        visible = rendered - hidden
        for w in children:
            sec = getattr(w, "_section", None)
            if sec is not None:
                keys = SECTION_KEYS.get(sec, [])
                if not any(k in visible for k in keys):
                    w.pack_forget()

    def _apply_label_highlights(self, op_type):
        """#84 — draw a colored rectangle border around the TEXT label of any
        parameter the user flagged with a border color in Customize View.

        Purely visual and non-destructive: the value and the input control are
        untouched. Every parameter row in the editor is a frame tagged with
        ``_pkey`` whose FIRST child is the text label (the control is packed to
        the right), so we only need to re-wrap that first child in a colored
        frame. Called after ``_apply_field_visibility`` so hidden rows are
        already forgotten (wrapping a hidden row is harmless — it stays hidden).
        """
        hl = self._view_cfg(op_type).get("highlight", {})
        if not hl:
            return
        for row in self.f_prop_editor.winfo_children():
            key = getattr(row, "_pkey", None)
            if not key or key not in hl:
                continue
            color = BORDER_COLORS.get(hl.get(key))
            if not color:
                continue
            kids = row.winfo_children()
            if not kids:
                continue
            lbl = kids[0]  # the text label is always the first (left) child
            try:
                side = lbl.pack_info().get("side", "left")
            except tk.TclError:
                continue
            # A frame with a 1px colored highlight ring acts as a THIN border;
            # its interior keeps the default (opaque system) background so the
            # label text stays fully readable — a hollow rectangle, not a fill.
            # re-pack via in_ keeps the label's real parent (the row), so the
            # editor's visibility/ordering logic is unaffected.
            border = tk.Frame(row, highlightbackground=color,
                              highlightcolor=color, highlightthickness=1, bd=0)
            lbl.pack_forget()
            border.pack(side=side)
            lbl.pack(in_=border, padx=1, pady=1)
            # The label's real parent is still the row (in_ only borrows the
            # frame for geometry), so it's a sibling of `border`. `border` was
            # created last, so by default it stacks ABOVE the label and hides
            # the text. Raise the label back above the border — text on top,
            # only the 1px ring remains visible around it.
            lbl.lift(border)

    def _add_section_header(self, section_id, text, separator=True):
        """A section header frame tagged for visibility control. Returns the
        inner frame so callers can add extra widgets (e.g. a help button)."""
        fr = ttk.Frame(self.f_prop_editor)
        fr._section = section_id
        fr.pack(fill="x")
        if separator:
            ttk.Separator(fr, orient="horizontal").pack(fill="x", pady=(6, 2))
        inner = ttk.Frame(fr)
        inner.pack(fill="x")
        ttk.Label(inner, text=text, font=("Arial", 8, "bold"),
                  foreground="#004488").pack(side="left", anchor="w",
                                             padx=10, pady=(0, 2))
        return inner

    def _point_surface_preview(self, op):
        """The X a "surface" Point resolves to right now, as display text.

        Read-only feedback: the operator types Z and a standoff, and the X is
        derived from the mandrel. Showing the resolved number is what lets them
        sanity-check it against the DRO instead of trusting arithmetic they
        cannot see. Returns "—" when there is no mandrel to measure against.
        """
        try:
            mgr = getattr(self.app, "mandrel_mgr", None)
            if mgr is None or getattr(mgr, "profile_z", None) is None:
                return "—"
            z = float(op.get("point_z", 0.0) or 0.0)
            center = float(self.app.params.get("mandrel_pos_x_offset", 0.0))
            side = 1.0 if self.app.params.get("roller_positive_x_side", True) else -1.0
            d = point_surface_x(op, self.app.params, mgr, z, center)
            return f"{center + side * d:.2f} mm"
        except Exception:
            return "—"

    # ── Machine zero (2026-11-05) ─────────────────────────────────────────
    # Cut / Bend / Point numbers can be typed as the HMI shows them. Switching
    # the reference CONVERTS the numbers so the tool goes to the same spot;
    # a grey line under the fields shows that spot in the other system, live.

    def _mz_convert(self, kind, x, z, to_mz):
        """Convert one (x, z) between the editor's mandrel numbers and HMI
        numbers. `kind` "point" (point_x is real-frame) or "bend" (plunge X is
        canonical — see path_generator.bend_x_to_real). None passes through."""
        p = self.app.params
        if to_mz:
            if x is not None and kind == "bend":
                x = bend_x_to_real(p, x)
            mx, mz = real_to_machine_zero(p, x, z)
        else:
            mx, mz = machine_zero_to_real(p, x, z)
            if mx is not None and kind == "bend":
                mx = bend_x_to_real(p, mx)
        r = lambda v: None if v is None else round(v, 3)
        return r(mx), r(mz)

    def _mz_convert_op(self, op, kind, pairs, to_mz):
        """Rewrite the op's own numbers in place for a reference switch.
        Only keys that hold a number are touched: an empty field keeps its
        derived default, which the engine works out in the right frame."""
        def _num(k):
            try:
                v = op.get(k, None)
                return float(v) if v not in (None, "") else None
            except (TypeError, ValueError):
                return None
        for kx, kz in pairs:
            nx, nz = self._mz_convert(kind, _num(kx), _num(kz), to_mz)
            if nx is not None:
                op[kx] = nx
            if nz is not None:
                op[kz] = nz

    def _add_same_spot_hint(self, kind, rows, to_mz):
        """Grey live line(s): the same spot in the other system.
        `rows` = [(caption or None, x_var, z_var), ...]."""
        lab_key = "lbl_same_spot_hmi" if to_mz else "lbl_same_spot_cam"
        f = ttk.Frame(self.f_prop_editor)
        f.pack(fill="x", padx=10, pady=(0, 3))
        out = tk.StringVar()
        ttk.Label(f, textvariable=out, foreground="#6c7086",
                  font=("Arial", 8, "italic"), justify="left").pack(side="left")

        def _f(var):
            try:
                s = var.get().strip()
                return float(s) if s else None
            except (ValueError, tk.TclError):
                return None

        def _txt(v):
            return "—" if v is None else f"{v:.2f}"

        def _update(*_a):
            lines = [t(lab_key)]
            for cap, vx, vz in rows:
                ox, oz = self._mz_convert(kind, _f(vx), _f(vz), to_mz)
                pre = f"{cap}: " if cap else ""
                lines.append(f"   {pre}X {_txt(ox)}   Z {_txt(oz)}")
            out.set("\n".join(lines))
        for _c, vx, vz in rows:
            vx.trace_add("write", _update)
            vz.trace_add("write", _update)
        _update()

    def _add_mandrel_link_fields(self, idx, op, op_type):
        """"No retract at mandrel end" + its max length (mandrel_end_link.py).

        Shown only where it can do something: a roughing op whose passes END at
        the mandrel — reverse, or with a back pass. Out-of-universe gating like
        single_pass_sync: _apply_field_visibility does not know this rule, so the
        gate is here. The max field appears only while the tickbox is on.
        """
        import mandrel_end_link as _mel
        if op_type != "roughing" or not _mel.op_can_use(op, op_builds_back_pass(op)):
            return
        f_nr = ttk.Frame(self.f_prop_editor)
        f_nr._pkey = _mel.OP_FLAG_KEY
        f_nr.pack(fill="x", padx=2, pady=1)
        ttk.Label(f_nr, text=t("lbl_no_retract_mandrel_end"), width=15).pack(side="left")
        _nr_var = tk.BooleanVar(value=_mel.enabled(op))

        def _toggle_nr(i=idx, v=_nr_var):
            self.app.params["operations"][i][_mel.OP_FLAG_KEY] = bool(v.get())
            # A toolpath-sequence change: recalc, then rebuild so the max field
            # shows or hides straight away.
            self._schedule_auto_calc()
            self.on_op_select(None)
        ttk.Checkbutton(f_nr, variable=_nr_var, command=_toggle_nr).pack(side="right")
        self.helper.bind_tooltip(f_nr,
            "Ters pas ve geri pas MANDREL UCUNDA biter; bir sonraki ileri pas genelde\n"
            "tam aynı yerden (0–10 mm) başlar. Bugün rulo geri çekilip aynı yere\n"
            "geri gelir (2 duruş + hava yolu). AÇIK: o geri çekilme yerine sonraki\n"
            "pasın başlangıcına kısa, YAVAŞ bir besleme çizgisi gider; aynı noktaysa\n"
            "hiç çizgi yoktur. VARSAYILAN KAPALI.\n"
            "SADECE hepsi uygunsa yapılır, yoksa bugünkü geri çekilme KALIR: sonraki\n"
            "pas ileri kaba pas olmalı; arada takım/devir/besleme modu değişimi, Nokta\n"
            "operasyonu veya o pasa bağlı özel komut (ör. M41) olmamalı; mesafe aşağıdaki\n"
            "sınırı aşmamalı; bağlantı çizgisi iki ucundan daha YAKIN geçmemeli\n"
            "(clearance). Programın son pası her zaman geri çekilir.\n"
            "Rulo o noktada sacın üzerinde durur (kaldırılmaz) — kullanıcı onayı 2026-09-16.")
        if _mel.enabled(op):
            self._add_prop_entry(idx, _mel.OP_MAX_KEY, t("lbl_mandrel_link_max"), op,
                                 is_float=True, default_hint=_mel.DEFAULT_MAX_MM,
                                 tooltip="Mandrel ucunda bağlantıya izin verilen en uzun mesafe (mm). "
                                         "Sonraki pas daha uzaktan başlıyorsa geri çekilme kalır. "
                                         "Boş, 0 veya geçersiz = 15 mm.")

    def _add_stop_short_field(self, idx, op):
        """"Stop short (mm)" - end the INWARD stroke early (stop_short.py).

        Shown only where it can do something: an op that runs reverse, or that
        builds a back pass. Out-of-universe gating like the mandrel link, for
        the same reason - _apply_field_visibility does not know this rule.

        Unlike the mandrel link this is NOT roughing-only: a reverse finishing
        pass travels toward the mandrel like any other reverse pass.

        The grey note under the field is the point of the user request
        (2026-09-20): when the operator DOES see this field, it says out loud
        which strokes it touches, so nobody waits for the forward pass to move.
        """
        import stop_short as _ss
        if not _ss.op_can_use(op, op_builds_back_pass(op)):
            return
        self._add_prop_entry(idx, _ss.OP_KEY, t("lbl_stop_short"), op, is_float=True,
                             default_hint="off",
                             tooltip="Mandrele DOĞRU giden stroku bu kadar mm ERKEN bitirir; "
                                     "mesafe yol boyunca ölçülür, düz çizgiyle değil.\n"
                                     "Geri pas (P3→mandrel duvarı) ve TERS pas (P3→kol başı) "
                                     "mandrele geri döner — ikisi de kırpılır. Takas açıksa da "
                                     "kırpılan yine İÇERİ giden strok olur, ikinci olan değil.\n"
                                     "İLERİ pas sac kenarına doğru gider, ASLA etkilenmez — o uç "
                                     "için Reach / Sac çarpanı kullan.\n"
                                     "Ters pasta P1 Z ile de kısaltabilirsin, AMA kol uzunluğu P2 "
                                     "filetosunu da kısar; bu alan fileto'ya dokunmaz.\n"
                                     "Boş veya 0 = KAPALI. Stroktan uzun kırpma UYGULANMAZ, "
                                     "bildirilir. Mandrel ucu bağlantısını da kapatır (pas artık "
                                     "mandrelde bitmiyor).")
        f_note = ttk.Frame(self.f_prop_editor)
        f_note._pkey = _ss.OP_KEY
        f_note.pack(fill="x", padx=2)
        tk.Label(f_note, text=t("note_stop_short"),
                 fg=self.helper.HINT_COLOR, font=self.helper.HINT_FONT,
                 anchor="w").pack(side="left", padx=(17, 2))

    def _add_start_from_last_field(self, idx, op):
        """"Start from last" - begin the first pass where the last stroke stopped.

        Out-of-universe gating like the mandrel link and stop_short: the rule
        (start_from_last.op_can_use) is not something _apply_field_visibility
        knows, so the gate is here.

        The grey note says FIRST PASS ONLY out loud. An operator with a 3-pass
        operation would otherwise reasonably expect all three to move.
        """
        import start_from_last as _sfl
        if not _sfl.op_can_use(op):
            return
        f_sfl = ttk.Frame(self.f_prop_editor)
        f_sfl._pkey = _sfl.OP_KEY
        f_sfl.pack(fill="x", padx=2, pady=1)
        ttk.Label(f_sfl, text=t("lbl_start_from_last"), width=15).pack(side="left")
        _sfl_var = tk.BooleanVar(value=_sfl.enabled(op))

        def _toggle_sfl(i=idx, v=_sfl_var):
            self.app.params["operations"][i][_sfl.OP_KEY] = bool(v.get())
            self._schedule_auto_calc()
        ttk.Checkbutton(f_sfl, variable=_sfl_var, command=_toggle_sfl).pack(side="right")
        self.helper.bind_tooltip(f_sfl,
                        "Bu operasyonun İLK pasını, ÖNCEKİ strokun bittiği yerden başlatır. "
                        "Pas normal kurulur (kol + P2 filetosu + çıkış kolu), sonra o NOKTADAN "
                        "ÖNCEKİ kısmı KESİLİR — kalan parça sacın içinden başlar ve P3'e gider.\n"
                        "Noktayı sen yazmazsın: önceki kısa bitmiş geri/ters pasın UCUNDAN okunur. "
                        "PAS O NOKTAYA KAYDIRILIR — program gereken Başlangıç Z'yi kendi hesaplar, "
                        "senin yazdığın sayı yalnızca başlangıç tahminidir. Kaydırma pas bilgisi "
                        "kutusunda YAZAR (gizli değil).\n"
                        "Kesim o noktaya EN YAKIN yere yapılır (X eşlemesi değil — geri pas, yayı ve "
                        "clearance kayması yüzünden ileri pasın tersi DEĞİLDİR), sonra pas rulonun "
                        "gerçek yerinden başlar ve kısa bir birleşme çizgisiyle kendi çizgisine biner. "
                        "Pas KAYDIRILMAZ — clearance'ı ve P3'ü yerinde kalır.\n"
                        "SADECE İLK PAS. 3 paslı bir op'ta 2. ve 3. pas eskisi gibi mandrelden başlar.\n"
                        "Kesilen pasın TAMAMI çıkış kolu sayılır → nokta sayısını "
                        "\"Çıkış Maks. Nokta\" yönetir (P2 Maks. Nokta değil, köşe kesilip gitti).\n"
                        "Önünde hiçbir şey yoksa ya da pas o noktanın yakınından hiç geçmiyorsa UYGULANMAZ, bildirilir.")
        f_note = ttk.Frame(self.f_prop_editor)
        f_note._pkey = _sfl.OP_KEY
        f_note.pack(fill="x", padx=2)
        tk.Label(f_note, text=t("note_start_from_last"),
                 fg=self.helper.HINT_COLOR, font=self.helper.HINT_FONT,
                 anchor="w").pack(side="left", padx=(17, 2))

    def _add_retract_motion_field(self, idx, op):
        """Axis order for this op's pass retract (2026-09-03).

        Rendered right under Retract X / Retract Z by BOTH editor branches (the
        common one and cutting/bending), so the three fields that describe one
        move stay together.

        Default "synchronized" = the single diagonal G0 every recipe has always
        used, so an op that never touches this emits byte-identical G-code.

        Picking "Z first" shows a standing amber warning: a retract starts ON the
        work, so moving Z first drags the roller along the part for the whole Z
        offset before lifting it clear. Warn, never block — the operator may have
        measured their setup and want it (user decision 2026-09-03).
        """
        f_rm = ttk.Frame(self.f_prop_editor)
        f_rm._pkey = "retract_motion"
        f_rm.pack(fill="x", padx=2, pady=1)
        ttk.Label(f_rm, text=t("lbl_retract_motion"), width=15).pack(side="left")
        # Stored as the raw key, never the translated label — a program saved in
        # one language must still run when opened in another.
        _rm_map = {t("opt_point_sync"): "synchronized",
                   t("opt_point_x_first"): "x_first",
                   t("opt_point_z_first"): "z_first"}
        _rm_rev = {v: k for k, v in _rm_map.items()}
        _rm_var = tk.StringVar(
            value=_rm_rev.get(resolve_retract_motion(op), t("opt_point_sync")))
        cb_rm = ttk.Combobox(f_rm, values=list(_rm_map.keys()), textvariable=_rm_var,
                             state="readonly", width=16)
        cb_rm.pack(side="right", fill="x", expand=True)
        scroll_not_edit(cb_rm)

        def _on_rm(event=None, _i=idx, _v=_rm_var, _m=_rm_map):
            self.app.params["operations"][_i]["retract_motion"] = _m.get(
                _v.get(), "synchronized")
            self._schedule_auto_calc()
            # Re-render so the Z-first warning appears/disappears immediately.
            self.on_op_select(None, _flush=False)
        cb_rm.bind("<<ComboboxSelected>>", _on_rm)
        self.helper.bind_tooltip(cb_rm, t("tip_retract_motion"))

        if retract_motion_is_risky(resolve_retract_motion(op)):
            f_warn = ttk.Frame(self.f_prop_editor)
            f_warn.pack(fill="x", padx=10, pady=(0, 2))
            ttk.Label(f_warn, text=t("lbl_retract_zfirst_warn"),
                      foreground="#cc6600", font=("Arial", 8, "italic"),
                      wraplength=260, justify="left").pack(side="left")

    def _add_tool_change_fields(self, idx, op):
        """Per-op tool-change position (2026-07-21). Only takes effect on an op that
        first needs a NEW tool. "global" (default) = machine home; "absolute" pins
        an explicit X/Z; "relative" offsets from the previous pass's end.

        Shared by EVERY op type. Cutting/bending render it too (2026-07-31): the
        engine has always honored these keys for them — `resolve_tool_change_point`
        runs before the type check in both calculate_paths and generate_gcode — but
        their editor branch returned before this block, so the fields existed in
        OP_PARAM_UNIVERSE (columnable in Customize View) with nothing to edit them.
        These are usually the ops that TRIGGER the change, since they bring their
        own tool.
        """
        f_tcm = ttk.Frame(self.f_prop_editor)
        f_tcm._pkey = "tool_change_mode"
        f_tcm.pack(fill="x", padx=10, pady=2)
        ttk.Label(f_tcm, text=t("lbl_tc_mode"), width=15).pack(side="left")
        _tc_map = {t("opt_tc_global"): "global", t("opt_tc_absolute"): "absolute",
                   t("opt_tc_relative"): "relative"}
        _tc_rev = {v: k for k, v in _tc_map.items()}
        _tc_var = tk.StringVar(value=_tc_rev.get(op.get("tool_change_mode", "global"),
                                                 t("opt_tc_global")))
        cb_tcm = ttk.Combobox(f_tcm, values=list(_tc_map.keys()), textvariable=_tc_var,
                              state="readonly", width=16)
        cb_tcm.pack(side="right", fill="x", expand=True)
        scroll_not_edit(cb_tcm)
        def _on_tcm(event=None, _i=idx, _v=_tc_var, _m=_tc_map):
            self.app.params["operations"][_i]["tool_change_mode"] = _m.get(_v.get(), "global")
            self._schedule_auto_calc()
            # Re-render so mode-specific fields (X/Z vs dX/dZ) swap in/out.
            self.on_op_select(None, _flush=False)
        cb_tcm.bind("<<ComboboxSelected>>", _on_tcm)
        self.helper.bind_tooltip(cb_tcm, t("tip_tc_mode"))
        _tc_mode = op.get("tool_change_mode", "global")
        if _tc_mode in ("absolute", "relative"):
            # Axis-sign reminder, made specific to THIS machine's roller side:
            # away-from-part is +X on a positive-side roller, −X on a negative-side
            # one (the engine mirrors X around the mandrel center for the latter).
            _pos_side = bool(self.app.params.get("roller_positive_x_side", True))
            _hint_key = "lbl_tc_axis_hint_pos" if _pos_side else "lbl_tc_axis_hint_neg"
            f_tchint = ttk.Frame(self.f_prop_editor)
            f_tchint.pack(fill="x", padx=10, pady=(0, 1))
            ttk.Label(f_tchint, text=t(_hint_key),
                      foreground="#888800", font=("Arial", 8, "italic"),
                      wraplength=260, justify="left").pack(side="left")
        if _tc_mode == "absolute":
            self._add_prop_entry(idx, "tool_change_x", t("lbl_tc_x"), op, is_float=True,
                                 tooltip=t("tip_tc_x"))
            self._add_prop_entry(idx, "tool_change_z", t("lbl_tc_z"), op, is_float=True,
                                 tooltip=t("tip_tc_z"))
        elif _tc_mode == "relative":
            self._add_prop_entry(idx, "tool_change_dx", t("lbl_tc_dx"), op, is_float=True,
                                 tooltip=t("tip_tc_dx"))
            self._add_prop_entry(idx, "tool_change_dz", t("lbl_tc_dz"), op, is_float=True,
                                 tooltip=t("tip_tc_dz"))
        if _tc_mode in ("absolute", "relative"):
            # Simultaneous XZ: one coordinated diagonal rapid instead of Z-then-X.
            f_tcs = ttk.Frame(self.f_prop_editor)
            f_tcs._pkey = "tool_change_simultaneous"
            f_tcs.pack(fill="x", padx=10, pady=1)
            ttk.Label(f_tcs, text=t("lbl_tc_simul"), width=15).pack(side="left")
            _tcs_var = tk.BooleanVar(value=bool(op.get("tool_change_simultaneous", False)))
            def _toggle_tcs(_i=idx, _v=_tcs_var):
                self.app.params["operations"][_i]["tool_change_simultaneous"] = _v.get()
                self._schedule_auto_calc()
            ttk.Checkbutton(f_tcs, variable=_tcs_var, command=_toggle_tcs).pack(side="right")
            self.helper.bind_tooltip(f_tcs, t("tip_tc_simul"))

    def _param_label(self, key):
        return t(OP_PARAM_LABELS.get(key, key))

    def _column_union(self):
        """Ordered, de-duped union of every type's selected columns."""
        seen = []
        for ot in ("roughing", "finishing", "cutting", "bending"):
            uni = self._universe_for(ot)
            for k in self._view_cfg(ot)["columns"]:
                if k in uni and k not in seen:
                    seen.append(k)
        return seen

    def _cell_value(self, op, key, op_type, _uni=None):
        """Text for one configurable column cell. '—' when the parameter does
        not apply to this op type. `_uni` = {op_type: set of keys} prepared
        once by refresh_ops_tree: rebuilding the list per CELL was ~60 % of a
        refresh (2,400 rebuilds on a 172-row program — check-up 2026-10-16)."""
        uni = _uni.get(op_type) if _uni is not None else None
        if uni is None:
            uni = self._universe_for(op_type)
        if key not in uni:
            return "—"
        if key == "speed_mode":
            # Resolved, never raw. A legacy op can still hold "CSS" on disk while
            # the engine runs it as RPM (path_generator.CSS_SPEED_MODE_ENABLED),
            # and the editor combo shows the resolved mode — so this column has
            # to agree with it, or the table and the field one inch away from it
            # would name different modes for the same operation.
            return resolve_speed_mode(op)
        if key == "single_pass_sync":
            # Absent = ON (#106), so this cell has to RESOLVE rather than read:
            # a blank cell on an op that has never been touched would read as
            # "off" for what is actually the default-on state. Shown as "—" on a
            # multi-pass op, where the flag exists but can do nothing.
            import single_pass_sync as _sps
            if int(op.get("count", 1) or 1) != 1:
                return "—"
            return "✓" if _sps.enabled(op) else ""
        if key not in op:
            dv = OP_PARAM_DEFAULTS.get(key)
            return _fmt_num(dv) if isinstance(dv, (int, float)) and not isinstance(dv, bool) else ""
        val = op[key]
        if isinstance(val, bool):
            return "✓" if val else ""
        if isinstance(val, float):
            return _fmt_num(val)
        return str(val)

    # Base columns whose headings are fixed text (extras are labelled from the
    # parameter universe). Order here is the DEFAULT display order, not a
    # constraint — the user can reorder via Customize View (see _display_order).
    _BASE_COL_LABELS = (
        ("Sel", None), ("Idx", None), ("On", "col_on"), ("Type", "col_type"),
        ("Count", "col_count"), ("Tool", "col_tool"),
        ("RealEndZ", "col_real_end_z"), ("EndReach", "col_end_reach"),
        ("EndAngle", "col_end_angle"), ("Lock", "col_lock"),
    )

    def _col_label(self, cid):
        """Human label for a tree column id — used by the order editor."""
        for key, ikey in self._BASE_COL_LABELS:
            if key == cid:
                if cid == "Sel":
                    return "☑"
                if cid == "Idx":
                    return "#"
                return t(ikey)
        if cid.startswith("x_"):
            return self._param_label(cid[2:])
        return cid

    def _display_order(self, cols):
        """Display order for the ops table: the saved order, repaired.

        'Sel' is PINNED first — the ☑ click handlers identify that cell by
        display position ("#1"), so letting it move would silently redirect
        ticks to whatever column landed there. Ids that no longer exist are
        dropped and ids the saved order never knew about are appended, so a
        stale/hand-edited config degrades to a sane table instead of a broken
        one. Purely visual: the data columns and the value order written by
        refresh_ops_tree are untouched.
        """
        saved = [c for c in self.app.params.get("op_view_col_order", [])
                 if c in cols and c != "Sel"]
        rest = saved + [c for c in cols if c not in saved and c != "Sel"]
        # The lock column (2026-10-16) is a DATA column at the end, so the
        # positional value order other code and tests read is unchanged — but it
        # is SHOWN next to On/off, where the operator looks, unless they have
        # placed it themselves.
        if "Lock" in rest and "Lock" not in saved and "On" in rest:
            rest.remove("Lock")
            rest.insert(rest.index("On") + 1, "Lock")
        return ("Sel",) + tuple(rest)

    def rebuild_tree_columns(self):
        """(Re)configure the ops-table columns: fixed base + configured extras."""
        extra = self._column_union()
        base = ("Sel", "Idx", "On", "Type", "Count", "Tool", "RealEndZ", "EndReach", "EndAngle", "Lock")
        cols = base + tuple(f"x_{k}" for k in extra)
        self.tree_ops.configure(columns=cols)
        self.tree_ops.heading("Sel", text="☑", command=self._toggle_all_checks); self.tree_ops.column("Sel", width=28, anchor="center")
        self.tree_ops.heading("Idx", text="#"); self.tree_ops.column("Idx", width=30, anchor="w")
        self.tree_ops.heading("On", text=t("col_on")); self.tree_ops.column("On", width=35, anchor="center")
        self.tree_ops.heading("Type", text=t("col_type")); self.tree_ops.column("Type", width=70)
        self.tree_ops.heading("Count", text=t("col_count")); self.tree_ops.column("Count", width=40)
        self.tree_ops.heading("Tool", text=t("col_tool")); self.tree_ops.column("Tool", width=50)
        self.tree_ops.heading("RealEndZ", text=t("col_real_end_z")); self.tree_ops.column("RealEndZ", width=75, anchor="center")
        self.tree_ops.heading("EndReach", text=t("col_end_reach")); self.tree_ops.column("EndReach", width=70, anchor="center")
        self.tree_ops.heading("EndAngle", text=t("col_end_angle")); self.tree_ops.column("EndAngle", width=65, anchor="center")
        self.tree_ops.heading("Lock", text=LOCK_GLYPH); self.tree_ops.column("Lock", width=32, anchor="center")
        for k in extra:
            self.tree_ops.heading(f"x_{k}", text=self._param_label(k))
            self.tree_ops.column(f"x_{k}", width=75, anchor="center")
        # Display-only reordering, applied last so it sees the final column set.
        self.tree_ops.configure(displaycolumns=self._display_order(cols))
        self._extra_cols = list(extra)

    def after_view_config_changed(self):
        """Called by the Customize dialog after it materialises op_view_config."""
        self.rebuild_tree_columns()
        self.refresh_ops_tree()
        if self.tree_ops.selection():
            self.on_op_select(None, _flush=False)
        self.app.save_settings_json()

    def open_view_customizer(self):
        from ui.dialogs.view_customizer import ViewCustomizerDialog
        ViewCustomizerDialog(self.frame.winfo_toplevel(), self.app, self)

    def _create_widgets(self):
        self._active_entry_savers = []
        # Frame for Treeview
        f_tree = ttk.Frame(self.frame)
        f_tree.pack(fill="both", expand=True, padx=5, pady=5)

        cols = ("Sel", "Idx", "On", "Type", "Count", "Tool", "RealEndZ", "EndReach", "EndAngle", "Lock")
        self.tree_ops = ttk.Treeview(f_tree, columns=cols, show="headings", height=6)
        self.tree_ops.heading("Sel", text="☑", command=self._toggle_all_checks); self.tree_ops.column("Sel", width=28, anchor="center")
        self.tree_ops.heading("Idx", text="#"); self.tree_ops.column("Idx", width=30)
        self.tree_ops.heading("On", text=t("col_on")); self.tree_ops.column("On", width=35, anchor="center")
        self.tree_ops.heading("Type", text=t("col_type")); self.tree_ops.column("Type", width=70)
        self.tree_ops.heading("Count", text=t("col_count")); self.tree_ops.column("Count", width=40)
        self.tree_ops.heading("Tool", text=t("col_tool")); self.tree_ops.column("Tool", width=50)
        self.tree_ops.heading("RealEndZ", text=t("col_real_end_z")); self.tree_ops.column("RealEndZ", width=75, anchor="center")
        self.tree_ops.heading("EndReach", text=t("col_end_reach")); self.tree_ops.column("EndReach", width=70, anchor="center")
        self.tree_ops.heading("EndAngle", text=t("col_end_angle")); self.tree_ops.column("EndAngle", width=65, anchor="center")
        self.tree_ops.heading("Lock", text=LOCK_GLYPH); self.tree_ops.column("Lock", width=32, anchor="center")
        self.tree_ops.tag_configure("op_disabled", foreground="#9e9e9e")
        self.tree_ops.tag_configure("op_locked", foreground="#9e9e9e")
        self.tree_ops.tag_configure("op_lock_stale", foreground="#b36b00")

        # Vertical + horizontal scrollbars. The table can carry many configured
        # columns (Zone Start/End Z, clearance, feeds…) — without the horizontal
        # bar the rightmost columns are clipped off the narrow sidebar with no
        # way to reach them. Pack the bars first so the tree fills what's left.
        sb = ttk.Scrollbar(f_tree, orient="vertical", command=self.tree_ops.yview)
        sb.pack(side="right", fill="y")
        sb_x = ttk.Scrollbar(f_tree, orient="horizontal", command=self.tree_ops.xview)
        sb_x.pack(side="bottom", fill="x")
        self.tree_ops.configure(yscrollcommand=sb.set, xscrollcommand=sb_x.set)
        self.tree_ops.pack(side="left", fill="both", expand=True)
        self.tree_ops.bind("<<TreeviewSelect>>", self.on_op_select)
        self.tree_ops.bind("<Double-1>", self._on_tree_double_click)
        # #67: clicking the ☑ cell toggles the row's batch tick (and eats the
        # click so it doesn't disturb the normal row selection).
        self.tree_ops.bind("<Button-1>", self._on_tree_click)
        # Drag & drop reorder. Bound with add="+" so they run alongside the ☑
        # handler above; the press handler runs before Tk's own selection logic
        # (instance bindings fire before class bindings) so it can capture the
        # pre-click target set for multi-row drags. A plain click never triggers
        # a move (motion must pass a small threshold first).
        self._drag_reset_state()
        self.tree_ops.bind("<ButtonPress-1>",   self._on_drag_press,   add="+")
        self.tree_ops.bind("<B1-Motion>",       self._on_drag_motion,  add="+")
        self.tree_ops.bind("<ButtonRelease-1>", self._on_drag_release, add="+")
        # Mouse wheel scrolls the list DURING a drag so an op can be dragged to a
        # position that is currently off-screen (e.g. row 20 → row 2). Outside a
        # drag it returns None and Tk's default wheel-scroll takes over.
        self.tree_ops.bind("<MouseWheel>", self._on_drag_wheel, add="+")
        # #70: right-click context menu with the row actions (rename lives here).
        self.tree_ops.bind("<Button-3>", self._on_tree_right_click)
        # Ctrl+A highlights every row (native list meaning). Delete/Move then
        # act on the whole selection via the unified _batch_targets() rule.
        self.tree_ops.bind("<Control-a>", self._select_all_ops)
        self.tree_ops.bind("<Control-A>", self._select_all_ops)
        # Delete key removes the targeted ops (same unified rule + confirm).
        self.tree_ops.bind("<Delete>", self._on_delete_key)

        # ── Toolbar ──────────────────────────────────────────────────────
        # Compact, self-wrapping action bar. Only actions that are NOT already
        # in the operation-row right-click menu live here (Add, Suggest, Tools,
        # Customize, Show-Advanced) plus Undo/Redo (also Ctrl+Z / Ctrl+Y) and
        # the time readout. _reflow_toolbar() lays these out left-to-right and
        # wraps onto extra rows on a narrow sidebar, so Undo/Redo can never be
        # pushed off-screen (the old single-row overflow bug). The removed
        # buttons (Continue, Split, Reach, Angle, Pass Table, Toggle, Copy,
        # Delete, Batch, Op Library, Move Up/Down) all remain on the row
        # right-click menu (_on_tree_right_click).
        f_tools = ttk.Frame(self.frame)
        f_tools.pack(fill="x", padx=5, pady=2)
        self._f_tools = f_tools
        self._toolbar_items = []   # widgets, in display order (placed by _reflow_toolbar)
        self._toolbar_w = None

        # Undo/Redo lead the bar so they sit at the very start and are the last
        # controls that could ever wrap out of view.
        self.btn_undo = ttk.Button(f_tools, text="↶", width=3,
                                   command=self.undo_op_action, state="disabled")
        self.helper.bind_tooltip(self.btn_undo,
            "Geri al (Ctrl+Z): son operasyon-listesi işlemini geri alır — Böl, Sil, Taşı, "
            "Ekle, Devam ⤵, Reach⟲, Açı⟲, Aç/Kapat, Öneri ekleme. Alan içine yazılan "
            "değerler geri alınmaz. En fazla 50 adım; proje yüklenince geçmiş sıfırlanır.")
        self._toolbar_items.append(self.btn_undo)

        self.btn_redo = ttk.Button(f_tools, text="↷", width=3,
                                   command=self.redo_op_action, state="disabled")
        self.helper.bind_tooltip(self.btn_redo,
            "Yinele (Ctrl+Y): geri aldığın operasyon-listesi işlemini tekrar uygular. "
            "Yeni bir işlem yapınca yinele geçmişi temizlenir.")
        self._toolbar_items.append(self.btn_redo)

        # Actions — op types come from the active machine adapter so a machine
        # type can offer a different operation set (TODO.md #48/#51). One
        # dropdown instead of a button per type: the toolbar stays usable as
        # the op set grows and leaves room for Suggest/On-Off.
        _op_menu_labels = {
            "roughing":  t("btn_add_rough"),
            "finishing": t("btn_add_finish"),
            "cutting":   t("btn_add_cut"),
            "bending":   t("btn_add_bend"),
            "point":     t("btn_add_point"),
        }
        adapter = getattr(self.app, "active_adapter", None)
        op_types = adapter.get_available_op_types() if adapter else list(_op_menu_labels.keys())

        mb_add = ttk.Menubutton(f_tools, text=t("btn_add_op"), width=8)
        _add_menu = tk.Menu(mb_add, tearoff=0)
        for op_type in op_types:
            if op_type not in _op_menu_labels:
                continue  # op types without UI support yet (future hot ops)
            _add_menu.add_command(label=_op_menu_labels[op_type].lstrip("+ "),
                                  command=lambda ot=op_type: self.add_op(ot))
        # Factory-clean section: same op types but IGNORING op_presets —
        # escape hatch when the saved preset is itself broken (2026-07-08).
        _add_menu.add_separator()
        for op_type in op_types:
            if op_type not in _op_menu_labels:
                continue
            _add_menu.add_command(
                label=t("menu_add_factory").format(
                    name=_op_menu_labels[op_type].lstrip("+ ")),
                command=lambda ot=op_type: self.add_op(ot, factory=True))
        mb_add["menu"] = _add_menu
        self.helper.bind_tooltip(mb_add, "Listeye yeni operasyon ekle: kaba, bitirme, kesme, kıvırma. "
                                         "Tip seçmek için tıkla.")
        self._toolbar_items.append(mb_add)

        # Advisory operation suggester — only for machines that support the
        # roughing/finishing op pair (both current adapters do).
        if "roughing" in op_types and "finishing" in op_types:
            btn_suggest = tk.Button(f_tools, text=t("btn_suggest_ops"),
                                    bg="#fff3cd", activebackground="#ffe69c",
                                    relief="raised", bd=1, padx=6,
                                    command=self.open_op_suggester)
            self.helper.bind_tooltip(btn_suggest,
                "Mandrel profiline ve malzemeye göre kaba + bitirme operasyonu ÖNERİR. "
                "Öneri yalnızca başlangıç noktasıdır — uygulamadan önce gözden geçirilir, "
                "hiçbir şey otomatik eklenmez.")
            self._toolbar_items.append(btn_suggest)

        # #104 — compare any two passes. Not selection-gated: the two passes are
        # picked inside the window and may sit in different operations.
        btn_compare = ttk.Button(f_tools, text=t("btn_pass_compare"),
                                 command=self.open_pass_compare)
        self.helper.bind_tooltip(btn_compare,
            "İki pası yan yana karşılaştır — farklı operasyonlardan, ileri ile ters pas "
            "olabilir. Hem pasın GEÇERLİ değerleri (demir, uzatma, klerens, açı, reach, "
            "uç noktası) hem operasyonun ayarları listelenir; FARKLI olan satırlar "
            "işaretlenir. Değerler tablo içinde düzenlenebilir; düzenlemeler "
            "[Uygula]'ya kadar programa yazılmaz.")
        self._toolbar_items.append(btn_compare)

        btn_tools = ttk.Button(f_tools, text=t("btn_tools"), width=5, command=self.open_tool_manager)
        self.helper.bind_tooltip(btn_tools, "Takım kütüphanesini aç. "
                                            "Rulo geometrilerini (ID, yarıçap) buradan tanımlayabilirsin.")
        self._toolbar_items.append(btn_tools)

        # Customize View: choose table columns + tag parameters basic/advanced.
        btn_customize = ttk.Button(f_tools, text=t("btn_customize_view"),
                                   command=self.open_view_customizer)
        self.helper.bind_tooltip(btn_customize,
            "Görünümü özelleştir: operasyon tablosunda hangi parametrelerin sütun olarak "
            "gösterileceğini seç ve her operasyon tipi için parametreleri temel/gelişmiş "
            "olarak işaretle. Ayarlar programa (.ssp) kaydedilir; değerlere dokunmaz.")
        self._toolbar_items.append(btn_customize)

        # Global Basic/Advanced view switch — hides advanced-tagged fields from
        # the property editor. View-only: hiding a field never changes its value
        # or the toolpath. State is app-wide (not per program).
        self.var_show_adv = tk.BooleanVar(value=bool(self.app.params.get("op_view_show_advanced", False)))
        def _on_toggle_adv():
            self.app.params["op_view_show_advanced"] = self.var_show_adv.get()
            self.app.save_settings_json()
            if self.tree_ops.selection():
                self.on_op_select(None, _flush=False)
        chk_adv = ttk.Checkbutton(f_tools, text=t("chk_show_advanced"),
                                  variable=self.var_show_adv, command=_on_toggle_adv)
        self.helper.bind_tooltip(chk_adv,
            "Açık: tüm parametreler görünür (bugünkü davranış).\n"
            "Kapalı: yalnızca 'temel' işaretli parametreler görünür — nadiren "
            "değiştirdiğin alanlar gizlenir.\n"
            "Sadece görünümü etkiler: gizli bir alanın değeri ve takım yolu DEĞİŞMEZ. "
            "Uygulama genelinde geçerlidir, programa özel değildir.")
        self._toolbar_items.append(chk_adv)

        # Estimated total program time (info readout; sits at the end of the bar).
        self.lbl_time = ttk.Label(f_tools, text="--:--", font=("Arial", 10, "bold"), foreground="#004488")
        self.helper.bind_tooltip(self.lbl_time, "Tahmini toplam program süresi (dakika:saniye). "
                                                 "Tüm pasların toplam yol uzunluğuna ve besleme hızına göre hesaplanır.")
        self._toolbar_items.append(self.lbl_time)

        # Lay the bar out now and on every resize. The <Configure> handler is
        # DEBOUNCED (see _schedule_reflow) so dragging the sidebar sash doesn't
        # re-lay the toolbar on every pixel — it re-wraps once the drag settles,
        # which keeps the resize smooth.
        f_tools.bind("<Configure>", self._schedule_reflow)
        self.frame.after_idle(self._reflow_toolbar)
        self.frame.after(200, self._reflow_toolbar)

        # Keyboard shortcuts. Bound on the toplevel; the handlers ignore the
        # event when the Program tab is not the visible tab or when focus is in
        # a text-entry widget (so Ctrl+Z while typing never reverts the op list).
        _top = self.frame.winfo_toplevel()
        _top.bind("<Control-z>", self._on_undo_key)
        _top.bind("<Control-y>", self._on_redo_key)
        _top.bind("<Control-Shift-Z>", self._on_redo_key)
        self._update_undo_buttons()

        # Property Editor (scrollable)
        _prop_outer = ttk.LabelFrame(self.frame, text=t("frm_op_settings"))
        _prop_outer.pack(fill="x", padx=5, pady=5)

        _prop_canvas = tk.Canvas(_prop_outer, height=300, highlightthickness=0)
        _prop_sb = ttk.Scrollbar(_prop_outer, orient="vertical", command=_prop_canvas.yview)
        _prop_canvas.configure(yscrollcommand=_prop_sb.set)
        _prop_sb.pack(side="right", fill="y")
        _prop_canvas.pack(side="left", fill="both", expand=True)

        self._prop_canvas = _prop_canvas      # quick batch colours its border
        self.var_quick_batch = tk.BooleanVar(value=False)
        self.f_prop_editor = ttk.Frame(_prop_canvas)
        _prop_win = _prop_canvas.create_window((0, 0), window=self.f_prop_editor, anchor="nw")

        self.f_prop_editor.bind("<Configure>",
            lambda e: _prop_canvas.configure(scrollregion=_prop_canvas.bbox("all")))
        _prop_canvas.bind("<Configure>",
            lambda e: _prop_canvas.itemconfig(_prop_win, width=e.width))

        def _mwheel(e): _prop_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        _prop_canvas.bind("<Enter>", lambda e: _prop_canvas.bind_all("<MouseWheel>", _mwheel))
        _prop_canvas.bind("<Leave>", lambda e: _prop_canvas.unbind_all("<MouseWheel>"))

        if "operations" not in self.app.params:
             self.app.params["operations"] = self.app.path_gen._ensure_ops_dict(self.app.params)
        self.rebuild_tree_columns()
        self.refresh_ops_tree()

        # --- Quick Actions (anchored to bottom) ---
        f_actions = ttk.Frame(self.frame)
        f_actions.pack(fill="x", side="bottom", padx=5, pady=(2, 5))

        def _quick_calc():
            self._start_async_calc()

        btn_qsim = tk.Button(f_actions, text=t("btn_q_run_sim"), bg="#00bcd4",
                             font=("Arial", 9, "bold"), command=self.ui_root.run_sim)
        btn_qsim.pack(side="right", padx=(2, 0))
        self.helper.bind_tooltip(btn_qsim, "Hesaplanan takım yollarını 3D görünümde simüle et.")

        # Step mode controls (packed right-to-left, so Step btn appears left of Run Sim)
        self.var_step_mode = tk.BooleanVar(value=False)
        def _on_step_mode_toggle():
            self.app.sim_controller.set_step_mode(self.var_step_mode.get())
            self.refresh_sim_controls()
        chk_step = ttk.Checkbutton(f_actions, text=t("chk_step_mode"),
                                   variable=self.var_step_mode, command=_on_step_mode_toggle)
        chk_step.pack(side="right", padx=(0, 6))
        self.helper.bind_tooltip(chk_step, "Her sequence adımından sonra simülasyonu duraklat.")

        self.btn_step = tk.Button(f_actions, text=t("btn_step_one"), bg="#b0bec5",
                                  font=("Arial", 9, "bold"), state="disabled",
                                  command=self.app.sim_controller.step_one)
        self.btn_step.pack(side="right", padx=(0, 2))
        self.helper.bind_tooltip(self.btn_step, "Bir sonraki sequence adımına ilerle (Step Mode aktifken).")

        self.btn_qcalc = tk.Button(f_actions, text=t("btn_q_calculate"), bg="orange",
                                   font=("Arial", 9, "bold"), command=_quick_calc)
        self.btn_qcalc.pack(side="right", padx=2)
        self.helper.bind_tooltip(self.btn_qcalc, "Tüm takım yollarını yeniden hesapla ve görünümü güncelle.")

        # --- Reference Points ---
        self._build_ref_points_panel()

        # --- Pass Info Panel ---
        f_info = ttk.LabelFrame(self.frame, text=t("frm_pass_info"))
        f_info.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        self.txt_pass_info = tk.Text(
            f_info,
            height=10,
            font=("Consolas", 9),
            bg="#1e1e2e",
            fg="#cdd6f4",
            state="disabled",
            wrap="none",
            relief="flat",
            bd=0,
            padx=4,
            pady=4,
        )
        sb_info_y = ttk.Scrollbar(f_info, orient="vertical",   command=self.txt_pass_info.yview)
        sb_info_x = ttk.Scrollbar(f_info, orient="horizontal", command=self.txt_pass_info.xview)
        self.txt_pass_info.configure(yscrollcommand=sb_info_y.set,
                                     xscrollcommand=sb_info_x.set)
        sb_info_y.pack(side="right",  fill="y")
        sb_info_x.pack(side="bottom", fill="x")
        self.txt_pass_info.pack(fill="both", expand=True)

        # Colour tags
        self.txt_pass_info.tag_configure("rough_hdr",   background="#1d4d99", foreground="#a8d8ff",
                                         font=("Consolas", 9, "bold"))
        self.txt_pass_info.tag_configure("finish_hdr",  background="#7a4500", foreground="#ffd580",
                                         font=("Consolas", 9, "bold"))
        self.txt_pass_info.tag_configure("cut_hdr",     background="#1a4a1a", foreground="#b5e8b5",
                                         font=("Consolas", 9, "bold"))
        self.txt_pass_info.tag_configure("bend_hdr",    background="#4a1a4a", foreground="#e8b5e8",
                                         font=("Consolas", 9, "bold"))
        self.txt_pass_info.tag_configure("data",        foreground="#cdd6f4",
                                         font=("Consolas", 9))
        self.txt_pass_info.tag_configure("contact",     foreground="#a6e3a1",
                                         font=("Consolas", 9, "bold"))
        self.txt_pass_info.tag_configure("ref_hdr",     background="#2a2a3e", foreground="#89dceb",
                                         font=("Consolas", 9, "bold"))
        self.txt_pass_info.tag_configure("ref",         foreground="#f9e2af",
                                         font=("Consolas", 9))
        self.txt_pass_info.tag_configure("dim",         foreground="#6c7086",
                                         font=("Consolas", 9, "italic"))

        # Initial fill (may be empty until paths are calculated)
        self.refresh_pass_info()

    def open_tool_manager(self):
        ToolManager(self.frame.winfo_toplevel(), self.ui_root)

    def _op_color_tag(self, op):
        """Treeview tag tinting a row with its operation's category colour.

        Tags are (re)configured on every call rather than once at build time:
        the palette is editable while the window is open, and a stale tag would
        leave the list showing a colour the 3D view no longer uses. Configuring
        an existing tag is cheap and idempotent.

        Category comes from pass_colors.op_category — the SAME function the 3D
        renderer uses — so a reverse pass is violet in both places or neither.
        """
        category = pass_colors.op_category(op)
        palette = pass_colors.resolve_palette(self.app.params)
        tag = f"opcol_{category}"
        self.tree_ops.tag_configure(
            tag, background=pass_colors.tint(palette.get(category, "#ffffff")))
        return tag

    def refresh_ops_tree(self):
        # During a bulk flush, coalesce: remember that a refresh is needed and do
        # it ONCE at the end instead of once per field saver.
        if getattr(self, "_in_bulk_flush", False):
            self._bulk_needs_refresh = True
            return
        ops = self.app.params.get("operations", [])
        existing_items = self.tree_ops.get_children()

        # Real Z each op's last forward pass actually reaches (P2, incl.
        # p2_z_extend) — blank until the toolpaths are calculated.
        end_z_map = self._compute_op_end_z()
        # End reach + end angle of each op's last forming pass (#61) — same source
        # timing as RealEndZ (path generator records them during calculate_paths).
        reach_map = dict(getattr(self.app.path_gen, "last_op_reach", {}) or {})
        angle_map = dict(getattr(self.app.path_gen, "last_op_end_angle", {}) or {})

        extra_cols = getattr(self, "_extra_cols", [])
        lock_reps = self._lock_reports()
        _uni = {}
        for i, op in enumerate(ops):
            _on = op.get("enabled", True)
            _ot = op.get("type", "roughing")
            _rz = end_z_map.get(i)
            _rr = reach_map.get(i)
            _ra = angle_map.get(i)
            # Type cell shows the op's custom name (#70) when set, else the type.
            vals = ["☑" if i in self._batch_checked else "☐",
                    i+1, "✓" if _on else "—",
                    op.get("name") or op.get("type", "?").upper(),
                    op.get("count", 1), op.get("tool_id", "?"),
                    _fmt_num(_rz) if _rz is not None else "—",
                    _fmt_num(_rr) if _rr is not None else "—",
                    (f"{_ra:.1f}°" if _ra is not None else "—"),
                    self._lock_cell(op, lock_reps.get(i))]
            if extra_cols and _ot not in _uni:
                _uni[_ot] = set(self._universe_for(_ot))
            for k in extra_cols:
                vals.append(self._cell_value(op, k, _ot, _uni))
            vals = tuple(vals)
            # Category tint (2026-08-31). Disabled ops are deliberately NOT
            # tinted: they contribute no toolpath, so there is no coloured pass
            # in the 3D view for the row to match — the grey styling is the
            # honest signal. Background only, so it never fights op_disabled's
            # foreground if the two are ever combined.
            tags = () if _on else ("op_disabled",)
            if _on:
                tags = (self._op_color_tag(op),)
            # A locked row is greyed out like a switched-off one (user,
            # 2026-10-16) — it is still ON (✓) and still runs; grey says "you
            # cannot edit this". Out of date: amber, so it stands out.
            if _on and pass_lock.is_locked(op):
                tags = ("op_lock_stale",) if self._lock_is_stale(op, lock_reps.get(i)) \
                    else ("op_locked",)
            if i < len(existing_items):
                self.tree_ops.item(existing_items[i], values=vals, tags=tags)
            else:
                self.tree_ops.insert("", "end", iid=str(i), values=vals, tags=tags)

        if len(existing_items) > len(ops):
            for i in range(len(ops), len(existing_items)):
                self.tree_ops.delete(existing_items[i])

        self.update_time_estimate()
        self._update_batch_button()
        self._refresh_open_pass_table()
        self._qb_sync()

    def _refresh_open_pass_table(self):
        """Keep an OPEN pass table in step with edits made to its operation.

        #106 made the pass table and the operation editor two views of the SAME
        number on a single-pass op. Editing the operation therefore has to show
        up in the table, or the operator reads a number that is no longer the
        one being used — the exact confusion the feature exists to remove.
        The other direction was already live (PassTableDialog._apply re-seeds
        the editor); this closes the loop.

        Hooked here rather than in the field savers because refresh_ops_tree is
        the one choke point every op mutation already goes through — typed
        fields, checkboxes and combo boxes alike — AND it already coalesces
        during a bulk flush (the early return above), so clicking through
        operations costs exactly what it did before.

        Cost when no pass table is open: one attribute read (~0.1 µs). When one
        IS open: ~0.1 ms for a single-pass op, ~0.6 ms for a twelve-pass one,
        against the ~1.4 ms this method already spends. Measured 2026-09-10.
        """
        dlg = getattr(self, "_open_pass_table", None)
        if dlg is None:
            return
        try:
            if not dlg.winfo_exists():
                self._open_pass_table = None
                return
            # Staged (unapplied) edits are the operator's in-flight work and
            # refresh() preserves them, but only the table for the op that
            # actually changed needs redrawing.
            dlg.refresh()
        except Exception as e:
            # A display refresh must never be able to break an op edit.
            from logger_config import logger
            logger.debug(f"open pass-table refresh skipped: {e}")
            self._open_pass_table = None

    def toggle_op_enabled(self):
        """Passivate/reactivate the selected op without deleting it. Disabled
        ops are skipped by calculate_paths and generate_gcode (op.get("enabled"))
        so alternatives can be kept side by side and compared.

        Acts on EVERY selected op (it used to read only the first one, so a
        multi-selection turned a single op on/off). All of them end up in the
        same state: if any is on, all go off; if all are off, all go on — for
        one op that is the plain flip it always was. One undo step."""
        sel = self.tree_ops.selection()
        ops = self.app.params.get("operations", [])
        idxs = []
        for item in sel:
            try:
                i = int(item)
            except ValueError:
                continue
            if 0 <= i < len(ops):
                idxs.append(i)
        if not idxs:
            return
        self._push_undo(t("btn_toggle_op"))
        new_state = not any(ops[i].get("enabled", True) for i in idxs)
        for i in idxs:
            ops[i]["enabled"] = new_state
        self.refresh_ops_tree()
        # refresh_ops_tree updates rows in place (op count unchanged), so the
        # selection is preserved — only re-select if it was somehow lost, to
        # avoid re-firing on_op_select (a full property-editor rebuild) for nothing.
        if set(self.tree_ops.selection()) != set(sel):
            self.tree_ops.selection_set(sel)
        self._schedule_auto_calc()

    # ------------------------------------------------------------------
    # Quick batch — "Change all selected" (2026-10-16)
    # ------------------------------------------------------------------
    # With several rows selected and the switch on, a change made in the open
    # row's editor is copied to the other selected rows that have that field.
    #
    # HOW: the open row is snapshotted when the editor is built (_qb_arm); at
    # every place an edit lands (_qb_sync: table refresh, calc scheduling, row
    # change) the row is compared with the snapshot and ONLY the fields whose
    # value really changed are copied (batch_fields.diff). A plain row click
    # re-saves every field with its old value — copying "every save" would turn
    # the selected rows into clones of the open one.
    #
    # Not copied: what an explicit action writes (Reach⟲, Angle⟲, Continue,
    # pass table, Batch, undo...) — _push_undo suspends copying until the
    # action is over and its result is absorbed into the snapshot.

    def _qb_selected(self):
        out = []
        for item in self.tree_ops.selection():
            try:
                out.append(int(item))
            except ValueError:
                pass
        return out

    def _qb_universe(self):
        return {ot: self._universe_for(ot)
                for ot in ("roughing", "finishing", "cutting", "bending", "point")}

    def _qb_arm(self):
        """(Re)take the snapshot after the editor is built; show the switch."""
        self._qb_suspend = False
        sel = self._qb_selected()
        ops = self.app.params.get("operations", [])
        if len(sel) < 2:
            if self.var_quick_batch.get():
                self.var_quick_batch.set(False)
            self._qb = None
            self._qb_paint()
            return
        src = ops[sel[0]] if 0 <= sel[0] < len(ops) else None
        if src is None:
            self._qb = None
            return
        if self.var_quick_batch.get() and not pass_lock.is_locked(src):
            keys = [k for k in self._universe_for(src.get("type", "roughing"))
                    if batch_fields.kind(k) is not None]
            self._qb = {"op": src, "snap": batch_fields.snapshot(src, keys),
                        "targets": [ops[i] for i in sel[1:] if 0 <= i < len(ops)]}
        else:
            self._qb = None
        self._qb_switch(len(sel))

    def _qb_absorb(self):
        """Accept the open row as it is now, without copying anything."""
        self._qb_suspend = False
        q = self._qb
        if q is not None:
            q["snap"] = batch_fields.snapshot(q["op"], list(q["snap"]))

    def _qb_sync(self):
        """Copy the fields the operator changed in the open row to the others."""
        q = self._qb
        if (q is None or self._qb_busy or getattr(self, "_in_bulk_flush", False)
                or not self.var_quick_batch.get()):
            return
        ops = self.app.params.get("operations", [])
        pos = {id(o): i for i, o in enumerate(ops)}
        src_i = pos.get(id(q["op"]))
        if src_i is None:                  # undo / delete replaced the row
            self._qb = None
            return
        changes = batch_fields.diff(q["snap"], q["op"])
        if not changes:
            return
        if self._qb_suspend:
            self._qb_absorb()
            return
        targets = [pos[id(o)] for o in q["targets"] if id(o) in pos]
        if not targets:
            self._qb_absorb()
            return
        self._qb_busy = True
        try:
            # ONE undo step that also takes the open row back: rebuild the
            # "before" state by putting the snapshot values into a copy.
            before = copy.deepcopy(ops)
            for k in changes:
                old = q["snap"][k]
                if batch_fields.is_missing(old):
                    before[src_i].pop(k, None)
                else:
                    before[src_i][k] = copy.deepcopy(old)
            self._op_undo.push(t("undo_quick_batch"), before, src_i,
                               extra=getattr(self.app, "gui_pass_overrides", None))
            self._update_undo_buttons()
            applied, skipped = batch_fields.apply_changes(
                ops, targets, changes, self._qb_universe(),
                is_locked=pass_lock.is_locked, can_apply=self._batch_can_apply)
            if "tool_id" in changes:
                for i, keys in applied.items():
                    if "tool_id" in keys:
                        self._sync_tool_radius(ops[i])
            self._qb_absorb()
            self._qb_note(changes, applied, skipped)
            self.refresh_ops_tree()
            self._schedule_auto_calc()     # inside the guard: cannot re-enter
        finally:
            self._qb_busy = False

    def _qb_note(self, changes, applied, skipped):
        what = ", ".join(self._param_label(k) for k in changes)
        rows = ", ".join(str(i + 1) for i in sorted(applied)) or "—"
        text = t("status_quick_batch").format(what=what, rows=rows)
        if skipped:
            text += "   ·   " + t("status_quick_batch_skip").format(
                rows=", ".join(str(i + 1) for i in sorted(skipped)))
        try:
            self.ui_root.lbl_info.config(text=text, fg="#ffb020" if skipped else "#ddd")
        except Exception:
            pass

    def _qb_switch(self, n):
        """The switch above the fields (only with 2+ rows selected)."""
        on = self.var_quick_batch.get()
        bg = "#c85a00" if on else "#3a3a4a"
        f = tk.Frame(self.f_prop_editor, bg=bg)
        kids = [k for k in self.f_prop_editor.winfo_children() if k is not f]
        if kids:
            f.pack(fill="x", padx=6, pady=(6, 2), before=kids[0])
        else:
            f.pack(fill="x", padx=6, pady=(6, 2))
        self._qb_frame = f

        def _toggle():
            self._qb_sync()
            self._qb = None
            self.on_op_select(None, _flush=False)   # re-arm + repaint
        tk.Checkbutton(f, text=t("chk_quick_batch").format(n=n), variable=self.var_quick_batch,
                       command=_toggle, bg=bg, fg="#ffffff", selectcolor=bg,
                       activebackground=bg, activeforeground="#ffffff",
                       font=("Arial", 9, "bold")).pack(side="top", anchor="w", padx=4, pady=(2, 0))
        if on:
            tk.Label(f, text=t("lbl_quick_batch_on").format(n=n), bg=bg, fg="#ffffff",
                     justify="left", anchor="w", wraplength=260).pack(
                side="top", fill="x", padx=6, pady=(0, 4))
        self._qb_paint()

    def _qb_paint(self):
        """Orange border around the whole field area while the switch is on."""
        on = bool(self._qb is not None and self.var_quick_batch.get())
        try:
            self._prop_canvas.config(highlightthickness=3 if on else 0,
                                     highlightbackground="#c85a00",
                                     highlightcolor="#c85a00")
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Pass lock (pass_lock.py, 2026-10-16)
    # ------------------------------------------------------------------

    def _lock_reports(self):
        """pass_lock.check_program for the current toolpaths, cached.

        refresh_ops_tree runs on every op edit; the geometric check only needs
        redoing when the toolpaths or the row list changed. Settings changes
        are caught live by _lock_cell.
        """
        ops = self.app.params.get("operations", [])
        if not any(pass_lock.is_locked(o) for o in ops):
            return {}
        pg = self.app.path_gen
        key = (id(getattr(pg, "last_calculated_paths", None)),
               tuple((id(o), bool(o.get("enabled", True)), id(o.get(pass_lock.LOCK_KEY)))
                     for o in ops))
        if getattr(self, "_lock_cache_key", None) != key:
            try:
                self._lock_cache = pass_lock.check_program(pg, self.app.params)
            except Exception as e:
                from logger_config import logger
                logger.error(f"pass lock check failed: {e}")
                self._lock_cache = {}
            self._lock_cache_key = key
        return self._lock_cache

    def _lock_is_stale(self, op, rep):
        if not pass_lock.is_locked(op):
            return False
        return bool((rep and rep.get("stale")) or pass_lock.changed_settings(op))

    def _lock_cell(self, op, rep):
        if not pass_lock.is_locked(op):
            return ""
        return "⚠" if self._lock_is_stale(op, rep) else LOCK_GLYPH

    def lock_why(self, op, rep):
        """Plain-language reasons a lock is out of date, one per line."""
        lines = []
        rep = rep or {}
        if rep.get("count") is not None:
            a, b = rep["count"]
            lines.append(t("lock_why_count").format(a=a, b=b))
        shift = rep.get("shift")
        if shift is not None and shift > pass_lock.SHAPE_TOL_MM:
            lines.append(t("lock_why_shift").format(mm=f"{shift:.2f}"))
        keys = pass_lock.changed_settings(op)
        if keys:
            lines.append(t("lock_why_settings").format(
                what=", ".join(self._param_label(k) for k in keys[:6])
                     + (" …" if len(keys) > 6 else "")))
        ins = rep.get("inputs") or []
        if ins and lines:
            lines.append(t("lock_why_inputs").format(
                what=", ".join(t("lock_in_" + k) for k in ins)))
        return lines

    def _locked_rows(self, idxs):
        ops = self.app.params.get("operations", [])
        return [i for i in idxs if 0 <= i < len(ops) and pass_lock.is_locked(ops[i])]

    def _refuse_if_locked(self, idxs, title=None):
        """True (and tells the operator) when any of `idxs` is locked.

        Every action that rewrites a row's settings calls this first: a locked
        row is the one the operator has tested, and the program must not change
        it behind their back.
        """
        locked = self._locked_rows(idxs)
        if not locked:
            return False
        # A status note, not a pop-up (user, 2026-10-16): a locked row is meant
        # to be looked at freely, and a modal on every attempt reads as an error.
        self._lock_note(t("msg_lock_refuse").format(
            rows=", ".join(str(i + 1) for i in locked)).replace("\n", " "))
        return True

    def _lock_note(self, text):
        try:
            self.ui_root.lbl_info.config(text=text, fg="#ffb020")
        except Exception:
            pass

    def _calc_pending(self):
        return bool(self.app._calc_running or self._auto_calc_debounce_id is not None)

    def toggle_lock(self, idxs=None):
        """Lock the given rows (default: selection); unlock them if all are locked."""
        if idxs is None:
            idxs = []
            for item in self.tree_ops.selection():
                try:
                    idxs.append(int(item))
                except ValueError:
                    pass
        ops = self.app.params.get("operations", [])
        idxs = sorted({i for i in idxs if 0 <= i < len(ops)})
        if not idxs:
            return
        if all(pass_lock.is_locked(ops[i]) for i in idxs):
            self._push_undo(t("ctx_unlock"))
            pass_lock.unlock_ops(ops, idxs)
            self._after_lock_change()
            return
        # A lock freezes what an export would send RIGHT NOW, i.e. the last
        # calculation. One about to replace it would leave the lock describing
        # toolpaths that are already gone.
        if getattr(self, "_locking", False):
            return                              # one lock at a time
        if self._calc_pending():
            # Lock as soon as the calculation lands, instead of a pop-up.
            self._lock_note(t("msg_lock_busy").replace("\n", " "))
            self.frame.after(250, lambda i=list(idxs): self.toggle_lock(i))
            return
        if hasattr(self.ui_root, "ui_machine"):
            try:
                self.ui_root.ui_machine.sync_params()
            except Exception:
                pass
        self._flush_entries()
        todo = [i for i in idxs if not pass_lock.is_locked(ops[i])]
        self._start_lock_worker(todo)

    def _start_lock_worker(self, todo):
        """Compute the snapshots in a background thread; apply them here.

        With PLC auto-tune a lock re-fits the tolerance for the whole program
        (measured 4.3 s on the shop's 80-row program) — on the UI thread that
        froze the window. The calc flag is held meanwhile, so no calculation can
        replace the toolpaths under the worker (every calc entry point checks
        it and retries later).
        """
        import threading
        ops_now = self.app.params.get("operations", [])
        # The worker reads THIS view: the row list as it was on the click (same
        # row objects, own order). Moving or deleting rows in the window while
        # it runs cannot change which row a snapshot is taken from.
        view = dict(self.app.params)
        view["operations"] = list(ops_now)
        self._locking = True
        self.app._calc_running = True
        self._lock_note(t("status_locking"))
        self.ui_root.config(cursor="watch")
        box = {}

        def _work():
            try:
                box["res"] = pass_lock.compute_locks(self.app.path_gen, view, todo)
            except Exception as e:          # reported on the UI thread
                box["err"] = e

        # The rows THEMSELVES, not their numbers: the window stays usable for
        # the few seconds this takes, and a row moved or deleted meanwhile must
        # not hand its lock to whichever row now sits at that number.
        _rows = {i: ops_now[i] for i in todo if 0 <= i < len(ops_now)}
        th = threading.Thread(target=_work, daemon=True)
        # Registered like a calculation: a model change (main.py
        # discard_background_calc) waits for it and bumps _calc_gen, and then a
        # lock taken from the OLD model's passes is thrown away below.
        _gen = self.app._calc_gen
        self.app._calc_thread = th
        th.start()

        def _poll():
            if th.is_alive():
                self.frame.after(80, _poll)
                return
            self.app._calc_running = False
            self._locking = False
            self.ui_root.config(cursor="")
            if self.app._calc_gen != _gen:
                self._lock_note(t("msg_lock_model_changed"))
                self._after_lock_change()
                return
            if "err" in box:
                from logger_config import logger
                logger.error(f"pass lock failed: {box['err']}")
                self._lock_note(f"{t('msg_lock_title')}: {box['err']}")
                return
            locks, skipped = box["res"]
            ops = self.app.params.get("operations", [])
            alive = {id(o) for o in ops}
            gone = [i for i in locks if id(_rows.get(i)) not in alive]
            locks = {i: lk for i, lk in locks.items() if i not in gone}
            if locks:
                self._push_undo(t("ctx_lock"))
                for i, lk in locks.items():
                    row = _rows[i]
                    if not pass_lock.is_locked(row):
                        row[pass_lock.LOCK_KEY] = lk
                # Report the rows where they are NOW.
                pos = {id(o): k for k, o in enumerate(ops)}
                locks = {pos[id(_rows[i])]: lk for i, lk in locks.items()}
            skipped = sorted(set(skipped) | set(gone))
            if skipped:
                self._lock_note(t("msg_lock_skipped").format(
                    rows=", ".join(str(i + 1) for i in skipped)).replace("\n", " "))
            elif locks:
                self._lock_note(t("status_locked").format(
                    rows=", ".join(str(i + 1) for i in sorted(locks))))
            self._after_lock_change()
        self.frame.after(80, _poll)

    def _after_lock_change(self):
        self._lock_cache_key = None
        sel = self.tree_ops.selection()
        self.refresh_ops_tree()
        if sel:
            self.tree_ops.selection_set(sel)
            self.on_op_select(None, _flush=False)

    def _apply_lock_readonly(self):
        """Make the editor of a locked row read-only, with a banner on top."""
        sel = self.tree_ops.selection()
        if not sel:
            return
        try:
            idx = int(sel[0])
            op = self.app.params["operations"][idx]
        except (ValueError, IndexError, KeyError):
            return
        if not pass_lock.is_locked(op):
            return
        inputs = ("TEntry", "Entry", "TCombobox", "TCheckbutton", "Checkbutton",
                  "TButton", "Button", "TSpinbox", "Spinbox", "TRadiobutton",
                  "Radiobutton", "Text", "Scale", "TScale")

        def _walk(w):
            for c in w.winfo_children():
                if c.winfo_class() in inputs:
                    try:
                        c.configure(state="disabled")
                    except tk.TclError:
                        pass
                _walk(c)
        _walk(self.f_prop_editor)
        # Nothing on a locked row may write back on focus-out / the next flush.
        self._active_entry_savers = []

        rep = self._lock_reports().get(idx)
        stale = self._lock_is_stale(op, rep)
        bg = "#5a3b00" if stale else "#1f3a2a"
        f = tk.Frame(self.f_prop_editor, bg=bg)
        self._lock_banner = f
        kids = [k for k in self.f_prop_editor.winfo_children() if k is not f]
        if kids:
            f.pack(fill="x", padx=6, pady=(6, 4), before=kids[0])
        else:
            f.pack(fill="x", padx=6, pady=(6, 4))
        when = op[pass_lock.LOCK_KEY].get("when", "")
        text = t("lbl_lock_banner").format(when=when)
        if stale:
            text = t("lbl_lock_banner_stale").format(when=when) + "\n" + "\n".join(
                "• " + w for w in self.lock_why(op, rep))
        tk.Label(f, text=text, bg=bg, fg="#ffffff", justify="left", anchor="w",
                 wraplength=260).pack(side="left", fill="x", expand=True, padx=6, pady=4)
        ttk.Button(f, text=t("ctx_unlock"),
                   command=lambda i=idx: self.toggle_lock([i])).pack(side="right", padx=4, pady=4)

    def _on_tree_double_click(self, event):
        # Double-click anywhere on a row toggles its enabled state — except on
        # the ☑ cell, which belongs to the batch tick (#67).
        if self.tree_ops.identify_column(event.x) == "#1":
            return "break"
        row = self.tree_ops.identify_row(event.y)
        if row:
            # A single-click already selected the row; only set selection if the
            # double-click landed on a different row, so we don't rebuild the
            # property editor twice per toggle.
            if self.tree_ops.selection() != (row,):
                self.tree_ops.selection_set(row)
            self.toggle_op_enabled()

    def _schedule_auto_calc(self, delay_ms=300):
        """Debounced auto-calc: resets the timer on every call; fires once after delay_ms of silence."""
        # During a bulk flush, defer: one recalc is scheduled after the flush.
        if getattr(self, "_in_bulk_flush", False):
            self._bulk_needs_calc = True
            return
        # Every editor checkbox / combo schedules a calc, but not all of them
        # refresh the table — so this is the second place quick batch looks.
        self._qb_sync()
        if self._auto_calc_debounce_id is not None:
            self.frame.after_cancel(self._auto_calc_debounce_id)
        self._auto_calc_debounce_id = self.frame.after(delay_ms, self._fire_auto_calc)

    def _schedule_forced_calc(self, delay_ms=300):
        """Debounced recalc that is NOT gated by the auto-calculate setting.

        For the follow-mode reach knobs (factor/offset): their only purpose is to
        reshape the engine-computed reach, so with manual calc editing them must
        still refresh the 3D/sim blank overlay — otherwise it keeps the cached
        reach and the knob appears dead. Shares the same debounce id as the
        auto-calc timer so the two never double-fire."""
        # During a bulk flush, defer: one recalc is scheduled after the flush.
        if getattr(self, "_in_bulk_flush", False):
            self._bulk_needs_forced = True
            return
        if self._auto_calc_debounce_id is not None:
            self.frame.after_cancel(self._auto_calc_debounce_id)
        self._auto_calc_debounce_id = self.frame.after(delay_ms, self._fire_forced_calc)

    def _fire_forced_calc(self):
        self._auto_calc_debounce_id = None
        if self.app._calc_running:
            self._schedule_forced_calc(delay_ms=150)
            return
        self._start_async_calc()

    def _fire_auto_calc(self):
        self._auto_calc_debounce_id = None
        # Respect the auto-calc setting: with it off, toggling / editing ops
        # only refreshes the list (done by the caller) and never recomputes.
        if not self.app.params.get("auto_calculate_paths", False):
            return
        if self.app._calc_running:
            # Calc already in progress — retry after it finishes
            self._schedule_auto_calc(delay_ms=150)
            return
        # Run in the background thread so toggling an op or editing a field
        # never freezes the UI. Previously this called update_scene("paths"),
        # which ran calculate_paths synchronously on the main thread.
        self._start_async_calc()

    def _start_async_calc(self):
        """Kick off a background path calculation, then re-render when it lands.
        Shared by the Quick-Calc button and the debounced auto-calc so both stay
        off the main thread. No-op if a calculation is already running."""
        if self.app._calc_running:
            return
        # (Follow-blank reach is computed INSIDE the engine per pass now — no
        # pre-calc op rewrite. Every calc entry point gets identical results.)
        # Compute roller_pos from current params (same logic as update_scene header)
        _side = 1.0 if self.app.params.get("roller_positive_x_side", True) else -1.0
        _r = 25.0
        try:
            ops = self.app.params.get("operations", [])
            if ops:
                _r = float(ops[0].get("r_tool", 25.0))
        except Exception:
            pass
        _rx = self.app.params.get("home_x", 300.0) + _side * _r
        _rz = self.app.params.get("home_z", 150.0)
        import numpy as _np
        roller_pos = _np.array([_rx, 0, _rz])

        # Busy state
        self.btn_qcalc.config(state="disabled", text=t("status_calculating"))
        self.ui_root.config(cursor="watch")
        self.ui_root.lbl_info.config(text=t("status_calculating"))
        self.ui_root.update_idletasks()

        self.app.calculate_async(roller_pos=roller_pos)
        self._poll_calc_queue()

    def _poll_calc_queue(self):
        """Poll the background calculation queue every 50 ms; render when done."""
        try:
            status, result, gen = self.app._calc_queue.get_nowait()
        except Exception:
            # Not done yet — check again in 50 ms
            self.frame.after(50, self._poll_calc_queue)
            return

        self.app._calc_running = False

        if gen != self.app._calc_gen:
            # Started before a model change (main.py discard_background_calc):
            # its passes belong to the old model — never draw them.
            from logger_config import logger
            logger.info("Discarded a path calculation started before the model changed")
            self.btn_qcalc.config(state="normal", text=t("btn_q_calculate"))
            self.ui_root.config(cursor="")
            self.ui_root.lbl_info.config(text=t("status_ready"), fg="#ddd")
            return

        if status == "ok":
            self.app._pending_paths = result
            self.app.calc_blank_used = getattr(self.app, "_calc_blank_pending", None)
            try:
                self.app.update_scene("paths", use_cached_paths=True)
            except Exception as e:
                from logger_config import logger
                logger.error(f"Render after async calc failed: {e}")
            self.update_time_estimate()
        else:
            from logger_config import logger
            logger.error(f"Background path calculation error: {result}")

        self.btn_qcalc.config(state="normal", text=t("btn_q_calculate"))
        self.ui_root.config(cursor="")

        # Clamp-zone advisory (#62): surface it in the status bar so the operator
        # actually sees it (path_gen only logs it). Persists until the next calc.
        if status == "ok":
            self.ui_root.refresh_clamp_status()
            self.ui_root.refresh_flatness_status()
            self.ui_root.refresh_tool_change_status()
            self.ui_root.refresh_retract_motion_status()
            self.ui_root.refresh_point_status()
            try: self.ui_root.ui_process.refresh_process_time()
            except Exception: pass
            try: self.ui_root.ui_process.refresh_sheet_radius()
            except Exception: pass
        else:
            self.ui_root.lbl_info.config(text=t("status_ready"), fg="#ddd")

    def update_time_estimate(self):
        try:
            sec = self.app.path_gen.calculate_estimated_time(self.app.params)
            m, s = divmod(int(sec), 60)
            if self.lbl_time: self.lbl_time.config(text=f"{t('lbl_est_time')} {m:02d}:{s:02d}")
        except: pass

    # ------------------------------------------------------------------
    # Undo / Redo for op-list actions (#66)
    # ------------------------------------------------------------------

    def _sel_op_idx(self):
        """Selected op index in the tree, or None."""
        sel = self.tree_ops.selection()
        try:
            return int(sel[0]) if sel else None
        except (ValueError, IndexError):
            return None

    def _push_undo(self, label):
        """Snapshot the ops list BEFORE a mutating toolbar/structural action.
        Called by every op-list mutator (add/del/move/toggle/split/continue/
        Reach⟲/Angle⟲/suggester insert). Per-field typing edits deliberately
        do NOT push — they are cheap to redo by hand and would flood the stack."""
        # Quick batch: an explicit action is about to change rows. A pending
        # editor change goes out first; what the ACTION writes is never copied
        # to the other selected rows (Reach⟲ computes each row's own value).
        if not self._qb_busy:
            self._qb_sync()
            self._qb_suspend = True
            try:
                self.frame.after_idle(self._qb_absorb)
            except Exception:
                pass
        self._op_undo.push(label, self.app.params.get("operations", []),
                           self._sel_op_idx(),
                           extra=getattr(self.app, "gui_pass_overrides", None))
        self._update_undo_buttons()

    def _update_undo_buttons(self):
        if not hasattr(self, "btn_undo"):
            return
        self.btn_undo.config(state="normal" if self._op_undo.can_undo else "disabled")
        self.btn_redo.config(state="normal" if self._op_undo.can_redo else "disabled")

    def _schedule_reflow(self, event=None):
        """Debounced entry point for the toolbar <Configure> event. Coalesces
        the rapid stream of resize events fired during a sidebar sash-drag into
        a single re-layout ~60 ms after the drag settles, so dragging stays
        smooth instead of re-wrapping the bar on every pixel."""
        try:
            if getattr(self, "_reflow_after", None):
                self.frame.after_cancel(self._reflow_after)
        except Exception:
            pass
        try:
            self._reflow_after = self.frame.after(60, self._reflow_toolbar)
        except Exception:
            self._reflow_toolbar()

    def _reflow_toolbar(self, event=None):
        """Lay the toolbar controls out left-to-right, wrapping onto a new row
        whenever the next control would overflow the available width. Uses
        place() so wrapping never couples widget widths (which with grid could
        push a control past the frame edge and re-clip it). This guarantees
        every control — notably Undo/Redo at the front — stays visible on any
        sidebar width or screen resolution."""
        self._reflow_after = None
        frame = getattr(self, "_f_tools", None)
        if frame is None or not frame.winfo_exists():
            return
        avail = frame.winfo_width()
        if avail <= 1:
            return  # not realized yet; the <Configure> bind will call us again
        if getattr(self, "_toolbar_w", None) == avail:
            return  # width unchanged — nothing to re-lay (avoids Configure churn)
        self._toolbar_w = avail
        pad = 3
        left_inset = 12   # small gap before the leading Undo/Redo buttons
        x = left_inset
        y = pad
        row_h = 0
        for w in self._toolbar_items:
            if not w.winfo_exists():
                continue
            ww = w.winfo_reqwidth()
            wh = w.winfo_reqheight()
            if x > left_inset and x + ww > avail:   # would overflow → wrap row
                x = left_inset
                y += row_h + pad
                row_h = 0
            w.place(x=x, y=y)
            x += ww + pad
            row_h = max(row_h, wh)
        # place() doesn't grow the parent, so lock the frame to the used height.
        frame.configure(height=y + row_h + pad)
        frame.pack_propagate(False)

    def clear_undo_history(self):
        """Undo history is per-session and per-project: cleared on project load."""
        self._op_undo.clear()
        self._update_undo_buttons()
        self._clear_batch_checks()

    def undo_op_action(self, event=None):
        self._apply_history(self._op_undo.undo, "msg_undo_done")

    def redo_op_action(self, event=None):
        self._apply_history(self._op_undo.redo, "msg_redo_done")

    def _apply_history(self, pop_fn, msg_key):
        """Shared undo/redo: swap the live ops list with the popped snapshot.
        The current state moves to the counterpart stack (handled by pop_fn)."""
        # Commit pending field edits FIRST so the snapshot of the current state
        # (pushed to the counterpart stack) reflects what the user sees.
        self._flush_entries()
        res = pop_fn(self.app.params.get("operations", []), self._sel_op_idx(),
                     getattr(self.app, "gui_pass_overrides", None))
        if res is None:
            return
        label, ops, sel, extra = res
        # #79: restore the legacy per-pass overrides sidecar with the ops list.
        if extra is not None:
            self.app.gui_pass_overrides = extra
        self._clear_batch_checks()  # #67: indices are stale against the restored list
        # Discard stale property-editor state BEFORE swapping the list — the
        # entry savers are bound to positional indices of the OLD list and
        # would clobber the restored ops on the next flush (see del_op / #56).
        self._active_entry_savers = []
        self._active_op_idx = None
        for w in self.f_prop_editor.winfo_children():
            w.destroy()

        self.app.params["operations"] = ops
        self.refresh_ops_tree()
        if ops:
            new_sel = min(sel if sel is not None else 0, len(ops) - 1)
            self.tree_ops.selection_set(str(new_sel))
            self.on_op_select(None, _flush=False)
        else:
            self.tree_ops.selection_set(())
        self._update_undo_buttons()
        self._schedule_auto_calc()
        try:
            self.ui_root.lbl_info.config(text=t(msg_key).format(a=label), fg="#ddd")
        except Exception:
            pass

    def _key_event_allowed(self, event):
        """True when a Ctrl+Z/Y keypress should act on the op list: the Program
        tab is the visible tab and focus is not inside a text-entry widget."""
        if not self.frame.winfo_ismapped():
            return False
        try:
            cls = event.widget.winfo_class()
        except Exception:
            return True
        return cls not in ("Entry", "TEntry", "Text", "TCombobox", "Spinbox", "TSpinbox")

    def _on_undo_key(self, event):
        if self._key_event_allowed(event):
            self.undo_op_action()

    def _on_redo_key(self, event):
        if self._key_event_allowed(event):
            self.redo_op_action()

    # ------------------------------------------------------------------
    # Batch edit (#67): multi-select + one adjustment on many ops
    # ------------------------------------------------------------------

    def _on_tree_click(self, event):
        """Toggle the ☑ batch tick when the click lands on the Sel cell.
        Returns 'break' there so the click doesn't change the row selection."""
        if self.tree_ops.identify_region(event.x, event.y) != "cell":
            return None
        # NOTE: the lock cell is deliberately NOT clickable. It used to lock /
        # unlock on a single click — an invisible cell right after On, so normal
        # row clicks locked rows, skipped the selection (no blue highlight) and
        # froze the window for the auto-tune fit (user, 2026-10-16). Locking is
        # an explicit action: right-click ▸ Lock, or the editor's Unlock button.
        if self.tree_ops.identify_column(event.x) != "#1":  # Sel is first
            return None
        row = self.tree_ops.identify_row(event.y)
        if not row:
            return None
        try:
            idx = int(row)
        except ValueError:
            return None
        if idx in self._batch_checked:
            self._batch_checked.discard(idx)
        else:
            self._batch_checked.add(idx)
        self.tree_ops.set(row, "Sel", "☑" if idx in self._batch_checked else "☐")
        self._update_batch_button()
        return "break"

    def _clear_batch_checks(self):
        """Drop all ☑ ticks — indices go stale on structural list changes."""
        if self._batch_checked:
            self._batch_checked.clear()
        self._update_batch_button()

    def _redraw_sel_cells(self):
        """Repaint the ☑ column from the current _batch_checked set."""
        for row in self.tree_ops.get_children():
            try:
                i = int(row)
            except ValueError:
                continue
            self.tree_ops.set(row, "Sel", "☑" if i in self._batch_checked else "☐")

    def _toggle_all_checks(self):
        """Click on the ☑ column header: tick every row, or clear all if they
        are already all ticked. Purely the batch-tick set — never the ops."""
        n = len(self.app.params.get("operations", []))
        if n == 0:
            return
        if len(self._batch_checked) >= n:
            self._batch_checked = set()
        else:
            self._batch_checked = set(range(n))
        self._redraw_sel_cells()
        self._update_batch_button()

    def _select_all_ops(self, event=None):
        """Ctrl+A: highlight every operation row."""
        kids = self.tree_ops.get_children()
        if kids:
            self.tree_ops.selection_set(kids)
        return "break"

    def _on_delete_key(self, event=None):
        """Delete key: remove the targeted ops (unified rule + confirm)."""
        if self._batch_targets():
            self.del_op()
        return "break"

    def _batch_targets(self):
        """Op indices the batch edit applies to: the ☑ ticks when any are set,
        otherwise the tree's (extended) selection. Sorted, deduped, in-range."""
        n = len(self.app.params.get("operations", []))
        if self._batch_checked:
            raw = self._batch_checked
        else:
            raw = set()
            for item in self.tree_ops.selection():
                try:
                    raw.add(int(item))
                except ValueError:
                    pass
        return sorted(i for i in raw if 0 <= i < n)

    def _update_batch_button(self):
        if not hasattr(self, "btn_batch"):
            return
        n = len(self._batch_targets())
        if n >= 2:
            self.btn_batch.config(state="normal", text=f"{t('btn_batch')} ({n})")
        else:
            self.btn_batch.config(state="disabled", text=t("btn_batch"))

    def _batch_param_options(self, targets):
        """Ordered [(key, label)] offered in the batch dialog: EVERY field the
        target ops' types have (numbers, on/off, choices — batch_fields), with
        the fields ticked "Batch" in Customize View first as favourites."""
        ops = self.app.params.get("operations", [])
        types = []
        for i in targets:
            ot = ops[i].get("type", "roughing")
            if ot not in types:
                types.append(ot)
        fav = []
        for ot in types:
            for k in self._view_cfg(ot)["batch"]:
                if k not in fav:
                    fav.append(k)
        keys = batch_fields.options(types, self._universe_for, favourites=fav)
        return [(k, self._param_label(k)) for k in keys]

    def _batch_can_apply(self, op, key, value):
        """Per-row veto shared by Batch and quick batch: the same refusals the
        editor makes. 'Follow the blank' needs a blank flange to follow."""
        if key == "reach_follow_blank" and value and not op.get("reach_follow_blank", False):
            return self._blank_reach_values(op) is not None
        return True

    def _sync_tool_radius(self, op):
        """A new tool brings its roller radius, exactly as the editor's tool box
        does (on_tool_change): calibrated r_tool first, else the nominal radius."""
        found = next((tl for tl in (getattr(self.ui_root, "tool_library", None) or [])
                      if tl.get("id") == op.get("tool_id")), None)
        if found:
            r = found.get("r_tool")
            op["r_tool"] = r if r is not None else found.get("radius", 0.0)

    @staticmethod
    def _batch_compute(ops, indices, key, mode, value, universe):
        """Pure #67 core (headless-tested): what a batch apply would do.

        mode: 'add' (+= value) | 'set' (= value) | 'scale' (×= value).
        universe: {op_type: iterable of param keys} — ops of a type that
        doesn't carry `key` are skipped, mirroring the property editor.
        Returns (changes, skipped): changes[idx] = (old, new) with old=None
        when the op had no value and no numeric default (set-mode only);
        skipped[idx] = reason key ('na' = param not in type, 'nobase' =
        add/scale with nothing to start from).
        """
        changes, skipped = {}, {}
        for i in indices:
            op = ops[i]
            ot = op.get("type", "roughing")
            if key not in universe.get(ot, ()):
                skipped[i] = "na"
                continue
            old = op.get(key)
            if not isinstance(old, (int, float)) or isinstance(old, bool):
                dv = OP_PARAM_DEFAULTS.get(key)
                old = dv if isinstance(dv, (int, float)) and not isinstance(dv, bool) else None
            if mode == "set":
                new = value
            elif old is None:
                skipped[i] = "nobase"
                continue
            elif mode == "add":
                new = old + value
            else:  # scale
                new = old * value
            if key in _BATCH_INT_KEYS:
                new = max(1, int(round(new)))
            else:
                new = round(float(new), 6)
            changes[i] = (old, new)
        return changes, skipped

    def open_batch_edit(self):
        targets = self._batch_targets()
        if len(targets) < 2:
            return
        if self._refuse_if_locked(targets, t("dlg_batch_title")):
            return
        options = self._batch_param_options(targets)
        if not options:
            messagebox.showinfo(t("dlg_batch_title"), t("msg_batch_noparams"))
            return
        from ui.dialogs.batch_edit_dialog import BatchEditDialog
        BatchEditDialog(self.frame.winfo_toplevel(), self, targets, options)

    # ------------------------------------------------------------------
    # Copy / rename / context menu / op library (#69, #70, #71)
    # ------------------------------------------------------------------

    def copy_ops(self):
        """#69: duplicate the targeted ops (same target rule as batch: ☑ ticks
        win, else the tree selection) as a contiguous block right after the
        last target. Copies are selected afterwards, ready to edit."""
        targets = self._batch_targets()
        if not targets:
            return
        ops = self.app.params.get("operations", [])
        self._push_undo(t("btn_copy_op"))
        self._clear_batch_checks()  # indices shift after the insert
        # Numbered copies (2026-09-02): "Rough" → "Rough 2" → "Rough 3", not
        # "Rough (copy) (copy)". `used` grows as we go so copying three ops at
        # once hands out three DIFFERENT numbers instead of three "Rough 2"s.
        used = {o.get("name") for o in ops if o.get("name")}
        clones = []
        for i in targets:
            cl = pass_lock.without_lock(ops[i])   # a copy is an untested row
            if cl.get("name"):
                cl["name"] = next_copy_name(cl["name"], used)
                used.add(cl["name"])
            clones.append(cl)
        ins = max(targets) + 1
        ops[ins:ins] = clones
        self.refresh_ops_tree()
        self.tree_ops.selection_set([str(k) for k in range(ins, ins + len(clones))])
        self.on_op_select(None, _flush=False)
        self._schedule_auto_calc()

    def rename_op(self):
        """#70: prompt for the anchor-selected op's display name. Empty clears
        it (the list falls back to the type). View-only — engine ignores it."""
        idx = self._sel_op_idx()
        ops = self.app.params.get("operations", [])
        if idx is None or idx >= len(ops):
            return
        # Commit pending field edits first — the editor's Name entry still
        # holds the OLD name and would clobber the rename on the next flush.
        self._flush_entries()
        new = simpledialog.askstring(
            t("dlg_rename_title"), t("dlg_rename_prompt"),
            initialvalue=ops[idx].get("name", ""),
            parent=self.frame.winfo_toplevel())
        if new is None:
            return  # cancelled
        new = new.strip()
        if new:
            ops[idx]["name"] = new
        else:
            ops[idx].pop("name", None)
        self.refresh_ops_tree()
        self.on_op_select(None, _flush=False)  # editor Name field picks it up

    def _on_tree_right_click(self, event):
        """#70: context menu with the row actions. Right-clicking a row outside
        the current selection selects it first (inside keeps the multi-select)."""
        row = self.tree_ops.identify_row(event.y)
        if row and row not in self.tree_ops.selection():
            self.tree_ops.selection_set(row)
        has = "normal" if self.tree_ops.selection() else "disabled"
        batch_ok = "normal" if len(self._batch_targets()) >= 2 else "disabled"
        unite_ok = "normal" if self._unite_targets() else "disabled"

        m = tk.Menu(self.tree_ops, tearoff=0)
        m.add_command(label=t("ctx_rename"), command=self.rename_op, state=has)
        m.add_command(label=t("btn_copy_op"), command=self.copy_ops, state=has)
        m.add_command(label=t("btn_toggle_op"), command=self.toggle_op_enabled, state=has)
        _sel_idx = [int(r) for r in self.tree_ops.selection() if str(r).isdigit()]
        _all_locked = bool(_sel_idx) and len(self._locked_rows(_sel_idx)) == len(_sel_idx)
        m.add_command(label=(t("ctx_unlock")) if _all_locked else (LOCK_GLYPH + " " + t("ctx_lock")),
                      command=self.toggle_lock, state=has)
        m.add_command(label=t("ctx_reset_factory"), command=self.reset_op_to_factory, state=has)
        m.add_separator()
        m.add_command(label=t("btn_continue_prev"), command=self.continue_from_previous, state=has)
        m.add_command(label=t("btn_split"), command=self.open_split_op, state=has)
        m.add_command(label=t("btn_unite"), command=self.unite_ops, state=unite_ok)
        m.add_command(label=t("btn_compute_reach"), command=self.compute_reach_from_blank, state=has)
        m.add_command(label=t("btn_compute_angle"), command=self.compute_angle_from_surface, state=has)
        m.add_command(label=t("btn_pass_table"), command=self.open_pass_table, state=has)
        m.add_command(label=t("btn_pass_compare"), command=self.open_pass_compare)
        m.add_command(label=t("btn_batch"), command=self.open_batch_edit, state=batch_ok)
        m.add_separator()
        m.add_command(label=t("ctx_move_up"), command=lambda: self.move_op(-1), state=has)
        m.add_command(label=t("ctx_move_down"), command=lambda: self.move_op(1), state=has)
        m.add_command(label=t("ctx_move_to"), command=self.move_op_to_position, state=has)
        m.add_separator()
        m.add_command(label=t("btn_del_op"), command=self.del_op, state=has)
        m.add_separator()
        m.add_command(label=t("btn_op_library"), command=self.open_op_library)
        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            m.grab_release()

    def open_op_library(self):
        from ui.dialogs.op_library_dialog import OpLibraryDialog
        OpLibraryDialog(self.frame.winfo_toplevel(), self.app, self)

    def _insert_from_library(self, entry):
        """#71: insert a library entry into the program as a normal op, right
        after the anchor selection (else at the end). Undo-tracked. ⚠️ r_tool
        is RE-SYNCED from the live tool library so a stale calibrated reach in
        an old entry can never reach path generation."""
        import ops_library as _ol
        new_op = _ol.make_op(entry)
        self._push_undo(t("btn_op_library"))
        self._clear_batch_checks()
        ops = self.app.params.setdefault("operations", [])
        sel = self._sel_op_idx()
        ins = sel + 1 if sel is not None and sel < len(ops) else len(ops)
        ops.insert(ins, new_op)
        try:
            self.app.sync_operation_r_tools()
        except Exception:
            pass
        self.refresh_ops_tree()
        self.tree_ops.selection_set(str(ins))
        self.on_op_select(None, _flush=False)
        self._schedule_auto_calc()
        try:
            self.ui_root.lbl_info.config(
                text=t("msg_lib_inserted").format(n=entry.get("name", "?")), fg="#ddd")
        except Exception:
            pass

    def _apply_batch(self, key, changes):
        """Apply callback from BatchEditDialog: one undo snapshot (#66) for the
        whole batch, write the new values, refresh, recalc (debounced)."""
        if not changes:
            return
        self._push_undo(t("btn_batch"))
        ops = self.app.params.get("operations", [])
        for idx, (_old, new) in changes.items():
            if 0 <= idx < len(ops) and not pass_lock.is_locked(ops[idx]):
                ops[idx][key] = new
                if key == "tool_id":
                    self._sync_tool_radius(ops[idx])
        self.refresh_ops_tree()
        # Rebuild the editor so its entry widgets (and savers) pick up the new
        # values — otherwise the anchor op's next flush would write the stale
        # pre-batch value back over the batch result.
        if self.tree_ops.selection():
            self.on_op_select(None, _flush=False)
        self._schedule_auto_calc()
        try:
            self.ui_root.lbl_info.config(
                text=t("msg_batch_done").format(n=len(changes),
                                                p=self._param_label(key)), fg="#ddd")
        except Exception:
            pass

    def on_op_select(self, event, _flush=True):
        if not getattr(self, "_in_bulk_flush", False):
            self._qb_sync()          # copy a pending change to the OLD selection
        self._build_op_editor(event, _flush)
        if not getattr(self, "_in_bulk_flush", False):
            self._apply_lock_readonly()
            self._qb_arm()

    def _build_op_editor(self, event, _flush=True):
        # Re-entrant calls DURING a bulk flush (a rebuild=True field saver calls
        # on_op_select to refresh dependent fields) would rebuild the OUTGOING op's
        # editor and re-render the 3D scene for nothing — the flush is immediately
        # followed by a fresh rebuild for the NEW selection. Skip them. This also
        # removes the ~5× redundant recolor/deformed-blank renders seen per click.
        if getattr(self, "_in_bulk_flush", False):
            return
        sel = self.tree_ops.selection()
        self._update_batch_button()
        if not sel:
            for w in self.f_prop_editor.winfo_children(): w.destroy()
            return

        try:
            idx = int(sel[0])
            if idx >= len(self.app.params["operations"]): return
            op = self.app.params["operations"][idx]
        except: return

        # Seçili operasyonun global pas indeksini hesapla (toolpaths list
        # index space — a back pass doubles an op's entry count, so each prior
        # op contributes logical_count * stride entries, not just its logical
        # pass count. _op_toolpath_stride knows when a back pass is real.)
        cumulative = 0
        for i, o in enumerate(self.app.params.get("operations", [])):
            if i == idx: break
            if o.get("enabled", True):
                cumulative += self._op_logical_count(o) * self._op_toolpath_stride(o)

        # Operasyon değiştiyse within-op sayacını sıfırla
        if not hasattr(self, '_active_op_idx') or self._active_op_idx != idx:
            self._within_op_idx = 0
            self._active_op_idx = idx
        self._op_start_pass_idx = cumulative
        # _within_op_idx is a direct toolpath-entry offset within this op (0-based),
        # so it can land on back-pass entries too (forward/back are interleaved when
        # back_pass_enabled — stride 2).
        self.app.active_editing_pass_idx = cumulative + self._within_op_idx
        self.app.recolor_paths()

        # #63: refresh the faded-blue deformed-blank overlay for the now-current active pass.
        # Rebuilding this revolved surface is the biggest per-click cost, so skip it
        # entirely when the overlay is turned off (Process ▸ Show Bent-Sheet Overlay) —
        # recolor_paths above already rendered, so there is nothing else to draw.
        if self.app.params.get("show_deformed_blank", True):
            try:
                self.app.update_deformed_blank(render=True)
            except Exception:
                pass

        if _flush:
            self._flush_entries()
        self._active_entry_savers = []
        # #68 (Q2): the one-shot toolbar Reach⟲ is pointless in follow mode
        # (the engine computes per pass there) — grey it, honest UI.
        if hasattr(self, "btn_reach"):
            self.btn_reach.config(
                state="disabled" if op.get("reach_follow_blank", False) else "normal")
        for w in self.f_prop_editor.winfo_children(): w.destroy()

        op_type = op.get("type", "roughing")

        # Save as Default button
        def _save_preset(_op=op, _type=op_type):
            preset = {k: v for k, v in _op.items() if k not in ("type", pass_lock.LOCK_KEY)}
            if "op_presets" not in self.app.params:
                self.app.params["op_presets"] = {}
            self.app.params["op_presets"][_type] = preset
            self.app.save_settings_json()
            btn_preset.config(text=t("btn_saved"), foreground="green")
            self.frame.after(1500, lambda: btn_preset.config(text=t("btn_save_default"), foreground=""))

        btn_preset = ttk.Button(self.f_prop_editor, text=t("btn_save_default"), command=_save_preset)
        btn_preset.pack(fill="x", padx=10, pady=(5, 2))
        self.helper.bind_tooltip(btn_preset,
            f"Bu {op_type} operasyonunun parametrelerini varsayılan olarak kaydet.\n"
            "Sonraki '+' butonuyla eklenen aynı tip operasyon bu parametrelerle başlar.")

        # Op name (#70): free label shown in the list's Type column when set.
        # Plain view/metadata — the engine ignores it entirely.
        self._add_prop_entry(idx, "name", t("lbl_op_name"), op,
                             tooltip="Operasyona serbest bir AD ver (örn. 'kaba geniş "
                                     "flanş'). Listede Tip sütununda görünür; boş "
                                     "bırakılırsa tip adı gösterilir. Takım yolunu "
                                     "ETKİLEMEZ. Sağ-tık menüsünden de değiştirilebilir.")

        # Paso navigatörü — birden fazla toolpath girdisi olan operasyonlar için.
        # Geri pas GERÇEKTEN üretildiğinde her ileri pasın ardından bir tane gelir
        # (stride 2), bu yüzden navigatör ileri+geri tüm girdiler arasında gezinir:
        # ör. 5 pas + geri pas = 10 girdi.
        count  = self._op_logical_count(op)
        stride = self._op_toolpath_stride(op)
        n_entries = count * stride

        def _pass_nav_text(within, c=count, s=stride):
            if s == 2:
                fwd_no  = within // 2 + 1
                is_back = (within % 2 == 1)
                return f"{t('pass_nav_label')}  {fwd_no} / {c}   {t('pass_nav_back') if is_back else t('pass_nav_fwd')}"
            return f"{t('pass_nav_label')}  {within + 1} / {c}"

        if n_entries > 1:
            # Clamp a stale within-op index (e.g. when toggling back pass on/off).
            if self._within_op_idx >= n_entries:
                self._within_op_idx = 0
                self.app.active_editing_pass_idx = self._op_start_pass_idx

            f_nav = ttk.Frame(self.f_prop_editor)
            f_nav.pack(fill="x", padx=5, pady=(5, 2))

            self._lbl_pass_nav = ttk.Label(
                f_nav, text=_pass_nav_text(self._within_op_idx),
                font=("Arial", 10, "bold"), foreground="purple")

            def go_prev(n=n_entries):
                if self._within_op_idx > 0:
                    self._within_op_idx -= 1
                    self.app.active_editing_pass_idx = self._op_start_pass_idx + self._within_op_idx
                    self._lbl_pass_nav.config(text=_pass_nav_text(self._within_op_idx))
                    self.app.recolor_paths()
                    self.app.update_deformed_blank(render=True)   # #63: bend blank to this pass

            def go_next(n=n_entries):
                if self._within_op_idx < n - 1:
                    self._within_op_idx += 1
                    self.app.active_editing_pass_idx = self._op_start_pass_idx + self._within_op_idx
                    self._lbl_pass_nav.config(text=_pass_nav_text(self._within_op_idx))
                    self.app.recolor_paths()
                    self.app.update_deformed_blank(render=True)   # #63: bend blank to this pass

            ttk.Button(f_nav, text="◀", width=3, command=go_prev).pack(side="left")
            self._lbl_pass_nav.pack(side="left", padx=8)
            ttk.Button(f_nav, text="▶", width=3, command=go_next).pack(side="left")
            ttk.Separator(self.f_prop_editor, orient="horizontal").pack(fill="x", pady=(4, 2))

        # --- Speed & Feed ---
        self._add_section_header("speed_feed", t("lbl_speed_feed"), separator=False)
        # Speed
        # CSS is off (path_generator.CSS_SPEED_MODE_ENABLED) — the PLC has no
        # constant-surface-speed mode. `current=` matters: an old op may still
        # carry "CSS" on disk, and the box must show the mode that will actually
        # run, not the stale word.
        _s_mode = resolve_speed_mode(op)
        _s_modes = speed_mode_choices()
        self._add_prop_combo(idx, "speed_mode", t("lbl_speed_mode"), _s_modes, op,
                             ("RPM (G97): Sabit devir — mil hızı sabit kalır.\n"
                              "CSS (G96) kapalı: PLC reçetesinde sabit yüzey hızı yok, "
                              "girilen sayı devir olarak çalışır."
                              if len(_s_modes) == 1 else
                              "CSS (G96): Sabit yüzey hızı — mil devri çapa göre otomatik ayarlanır, yüzey kalitesi daha düzgün. "
                              "RPM (G97): Sabit devir — mil hızı sabit kalır."),
                             current=_s_mode)
        s_lbl = t("lbl_speed_mmin") if _s_mode == "CSS" else t("lbl_speed_rpm")
        s_tooltip = ("Yüzey hızı değeri (m/dak). CSS modunda kullanılır. "
                     "Metal sıvama için tipik değer: 100–400 m/dak."
                     if _s_mode == "CSS" else
                     "Mil devri (RPM). Sabit RPM modunda kullanılır. "
                     "Tipik değer: 300–2000 RPM, malzeme ve çapa göre değişir.")
        self._add_prop_entry(idx, "speed", s_lbl, op, is_float=True, tooltip=s_tooltip)

        # Feed
        self._add_prop_combo(idx, "feed_mode", t("lbl_feed_mode"), ["mm_min", "mm_rev"], op,
                             "mm/min (G98): Besleme hızı dakikada mm olarak. "
                             "mm/rev (G99): Tur başına mm olarak — devir değişse de talaş kalınlığı sabit kalır.")
        f_lbl = t("lbl_feed_mmin") if op.get("feed_mode", "mm_min") == "mm_min" else t("lbl_feed_mrev")
        f_tooltip = ("Besleme hızı (mm/dak). "
                     "Metal sıvama için tipik değer: 100–600 mm/dak. "
                     "Düşük değer = daha iyi yüzey, yüksek değer = hızlı üretim."
                     if op.get("feed_mode", "mm_min") == "mm_min" else
                     "Tur başına besleme (mm/dev). "
                     "Tipik değer: 0.1–1.0 mm/dev. Devir değişse de talaş kalınlığı sabit kalır.")
        self._add_prop_entry(idx, "feed", f_lbl, op, is_float=True, tooltip=f_tooltip)

        # --- Point: one setpoint and how the axes get there ---------------
        if op_type == "point":
            ttk.Separator(self.f_prop_editor, orient="horizontal").pack(fill="x", pady=5)

            # Tool selector. A Point op carrying a different tool_id is how you
            # say "change the tool HERE" — the engine's tool-change block runs
            # before this op's move, so the change happens at a place you chose
            # instead of wherever the previous pass happened to end.
            f_tool = ttk.Frame(self.f_prop_editor)
            f_tool._pkey = "tool_id"
            f_tool.pack(fill="x", padx=10, pady=2)
            tk.Label(f_tool, text=t("lbl_tool_id")).pack(side="left")
            tool_ids = [tl["id"] for tl in self.ui_root.tool_library]
            if not tool_ids:
                tool_ids = ["T0101", "T0202"]
            cb_ptool = ttk.Combobox(f_tool, values=tool_ids, width=15)
            cb_ptool.pack(side="right")
            scroll_not_edit(cb_ptool)
            cb_ptool.set(op.get("tool_id", "T0101"))

            def on_point_tool_change(event=None, _idx=idx):
                tid = cb_ptool.get().strip()
                if not tid:
                    return
                self.app.on_param_change(f"operations[{_idx}].tool_id", tid, "paths")
                found = next((tl for tl in self.ui_root.tool_library
                              if tl["id"] == tid), None)
                if found:
                    r_cal = found.get("r_tool")
                    r = r_cal if r_cal is not None else found.get("radius", 0.0)
                    self.app.on_param_change(f"operations[{_idx}].r_tool", r, "paths")
            cb_ptool.bind("<<ComboboxSelected>>", on_point_tool_change)
            cb_ptool.bind("<Return>", on_point_tool_change)
            cb_ptool.bind("<FocusOut>", on_point_tool_change)

            self._add_section_header("point_move", t("hdr_point_move"))

            # What the position is measured FROM. "absolute" (default) is the
            # original behaviour; the others exist because a PASS derives its X
            # from the mandrel and therefore follows the part, while an absolute
            # Point does not. Stored as the raw key, never the translated label.
            f_pmode = ttk.Frame(self.f_prop_editor)
            f_pmode._pkey = "point_mode"
            f_pmode.pack(fill="x", padx=10, pady=2)
            ttk.Label(f_pmode, text=t("lbl_point_mode"), width=15).pack(side="left")
            _pmd_map = {t("opt_point_absolute"): "absolute",
                        t("opt_point_surface"): "surface",
                        t("opt_point_relative"): "relative",
                        t("opt_point_home"): "home",
                        t("opt_point_machine_zero"): MACHINE_ZERO}
            _pmd_rev = {v: k for k, v in _pmd_map.items()}
            _pmd_var = tk.StringVar(
                value=_pmd_rev.get(resolve_point_mode(op), t("opt_point_absolute")))
            cb_pmd = ttk.Combobox(f_pmode, values=list(_pmd_map.keys()),
                                  textvariable=_pmd_var, state="readonly", width=18)
            cb_pmd.pack(side="right", fill="x", expand=True)
            scroll_not_edit(cb_pmd)

            def _on_pmd(event=None, _i=idx, _v=_pmd_var, _m=_pmd_map):
                _op = self.app.params["operations"][_i]
                _old = resolve_point_mode(_op)
                _new = _m.get(_v.get(), "absolute")
                # Fixed position <-> Machine zero use the SAME two fields with a
                # different meaning: convert them so the Point stays put.
                if {_old, _new} == {"absolute", MACHINE_ZERO}:
                    self._mz_convert_op(_op, "point", [("point_x", "point_z")],
                                        to_mz=(_new == MACHINE_ZERO))
                _op["point_mode"] = _new
                self.refresh_ops_tree()
                self._schedule_auto_calc()
                # Re-render: each mode shows a different set of fields.
                self.on_op_select(None, _flush=False)
            cb_pmd.bind("<<ComboboxSelected>>", _on_pmd)
            self.helper.bind_tooltip(cb_pmd, t("tip_point_mode"))

            _p_mode = resolve_point_mode(op)
            # Same X convention as cutting/bending: the number the operator
            # reads on the DRO, not a part radius.
            _p_tip = ("Takım referans X'i (DRO X) — mandrel yüzey yarıçapı "
                      "DEĞİLDİR. Kesme/kıvırma alanlarıyla aynı okuma.")

            if _p_mode in ("absolute", MACHINE_ZERO):
                _is_mz = _p_mode == MACHINE_ZERO
                _vx = self._add_prop_entry(
                    idx, "point_x", t("lbl_point_x"), op, is_float=True,
                    tooltip=(t("tip_ref_machine_zero") if _is_mz
                             else t("tip_point_x") + " " + _p_tip))
                _vz = self._add_prop_entry(
                    idx, "point_z", t("lbl_point_z"), op, is_float=True,
                    tooltip=(t("tip_ref_machine_zero") if _is_mz else t("tip_point_z")))
                self._add_same_spot_hint("point", [(None, _vx, _vz)], to_mz=not _is_mz)
            elif _p_mode == "surface":
                # Z only — X is derived from the mandrel, exactly as for a pass.
                self._add_prop_entry(idx, "point_z", t("lbl_point_z"), op, is_float=True,
                                     tooltip=t("tip_point_z_surface"))
                self._add_prop_entry(idx, "point_standoff", t("lbl_point_standoff"),
                                     op, is_float=True, default_hint=0.0,
                                     tooltip=t("tip_point_standoff"))
                # Show the X this actually resolves to. A derived number the
                # operator cannot see is a number they cannot check.
                f_px = ttk.Frame(self.f_prop_editor)
                f_px.pack(fill="x", padx=10, pady=(0, 2))
                ttk.Label(f_px, text=t("lbl_point_resolved_x"),
                          foreground="#6c7086", font=("Arial", 8, "italic")).pack(side="left")
                ttk.Label(f_px, text=self._point_surface_preview(op),
                          foreground="#6c7086", font=("Arial", 8, "italic")).pack(side="right")
            else:
                # relative / home: an offset from an anchor.
                _anchor_key = ("lbl_point_anchor_prev" if _p_mode == "relative"
                               else "lbl_point_anchor_home")
                f_anch = ttk.Frame(self.f_prop_editor)
                f_anch.pack(fill="x", padx=10, pady=(0, 2))
                ttk.Label(f_anch, text=t(_anchor_key), foreground="#6c7086",
                          font=("Arial", 8, "italic"), wraplength=260,
                          justify="left").pack(side="left")
                self._add_prop_entry(idx, "point_dx", t("lbl_point_dx"), op,
                                     is_float=True, default_hint=0.0,
                                     tooltip=t("tip_point_dx"))
                self._add_prop_entry(idx, "point_dz", t("lbl_point_dz"), op,
                                     is_float=True, default_hint=0.0,
                                     tooltip=t("tip_point_dz"))

            # Motion order. Stored as the raw key, never the translated label —
            # a program saved in TR must still run when opened in EN.
            f_pm = ttk.Frame(self.f_prop_editor)
            f_pm._pkey = "point_motion"
            f_pm.pack(fill="x", padx=10, pady=2)
            ttk.Label(f_pm, text=t("lbl_point_motion"), width=15).pack(side="left")
            _pm_map = {t("opt_point_sync"): "synchronized",
                       t("opt_point_x_first"): "x_first",
                       t("opt_point_z_first"): "z_first"}
            _pm_rev = {v: k for k, v in _pm_map.items()}
            _pm_var = tk.StringVar(
                value=_pm_rev.get(resolve_point_motion(op), t("opt_point_sync")))
            cb_pm = ttk.Combobox(f_pm, values=list(_pm_map.keys()),
                                 textvariable=_pm_var, state="readonly", width=16)
            cb_pm.pack(side="right", fill="x", expand=True)
            scroll_not_edit(cb_pm)

            def _on_pm(event=None, _i=idx, _v=_pm_var, _m=_pm_map):
                self.app.params["operations"][_i]["point_motion"] = _m.get(
                    _v.get(), "synchronized")
                self._schedule_auto_calc()
            cb_pm.bind("<<ComboboxSelected>>", _on_pm)
            self.helper.bind_tooltip(cb_pm, t("tip_point_motion"))

            # Rapid vs feed. Default rapid — that is what "go there" means.
            f_pr = ttk.Frame(self.f_prop_editor)
            f_pr._pkey = "point_rapid"
            f_pr.pack(fill="x", padx=10, pady=1)
            ttk.Label(f_pr, text=t("lbl_point_rapid"), width=15).pack(side="left")
            _pr_var = tk.BooleanVar(value=bool(op.get("point_rapid", True)))

            def _toggle_pr(_i=idx, _v=_pr_var):
                self.app.params["operations"][_i]["point_rapid"] = _v.get()
                self._schedule_auto_calc()
            ttk.Checkbutton(f_pr, variable=_pr_var, command=_toggle_pr).pack(side="right")
            self.helper.bind_tooltip(f_pr, t("tip_point_rapid"))

            # No retract fields, deliberately (user decision 2026-09-03): a
            # retract runs AFTER the move and would immediately undo the
            # position this operation exists to reach. Leaving a point in a
            # controlled way is a second Point op — visible in the list.
            self._add_tool_change_fields(idx, op)
            self._apply_field_visibility(op_type)
            self._apply_label_highlights(op_type)   # #84
            return

        # --- Cutting / Bending: simplified property set ---
        if op_type in ("cutting", "bending"):
            ttk.Separator(self.f_prop_editor, orient="horizontal").pack(fill="x", pady=5)

            # Tool ID
            f_tool = ttk.Frame(self.f_prop_editor)
            f_tool._pkey = "tool_id"
            f_tool.pack(fill="x", padx=10, pady=2)
            tk.Label(f_tool, text=t("lbl_tool_id")).pack(side="left")
            tool_ids = [tl["id"] for tl in self.ui_root.tool_library]
            if not tool_ids: tool_ids = ["T0101", "T0202"]
            cb_tool = ttk.Combobox(f_tool, values=tool_ids, width=15)
            cb_tool.pack(side="right")
            scroll_not_edit(cb_tool)
            cb_tool.set(op.get("tool_id", "T0101"))
            _cb_r_var = tk.StringVar()
            def _init_cb_r_var():
                tl = next((tl for tl in self.ui_root.tool_library if tl["id"] == op.get("tool_id", "")), None)
                if tl:
                    r_cal = tl.get("r_tool")
                    r = r_cal if r_cal is not None else tl.get("radius", op.get("r_tool", 0.0))
                else:
                    r = op.get("r_tool", 0.0)
                _cb_r_var.set(f"{r:.1f} mm")
            _init_cb_r_var()

            def on_tool_change_cb(event=None, _idx=idx):
                tid = cb_tool.get().strip()
                if tid:
                    self.app.on_param_change(f"operations[{_idx}].tool_id", tid, "paths")
                    found = next((tl for tl in self.ui_root.tool_library if tl["id"] == tid), None)
                    if found:
                        r_cal = found.get("r_tool")
                        r = r_cal if r_cal is not None else found.get("radius", 0.0)
                        self.app.on_param_change(f"operations[{_idx}].r_tool", r, "paths")
                        _cb_r_var.set(f"{r:.1f} mm")
            cb_tool.bind("<<ComboboxSelected>>", on_tool_change_cb)
            cb_tool.bind("<Return>", on_tool_change_cb)
            cb_tool.bind("<FocusOut>", on_tool_change_cb)

            f_r_cb = ttk.Frame(self.f_prop_editor)
            f_r_cb.pack(fill="x", padx=10, pady=2)
            ttk.Label(f_r_cb, text=t("lbl_tool_radius"), width=15).pack(side="left")
            ttk.Label(f_r_cb, textvariable=_cb_r_var, foreground="#6c7086").pack(side="right")
            _pt_tip = ("Takım referans X'i (DRO X) — temas noktası r_tool kadar içeride "
                       "kalır. Mandrel yüzey yarıçapı DEĞİLDİR.")
            self._add_section_header("cut_bend_move", t("hdr_bend_move"))

            # What the four numbers are measured FROM (2026-11-05). Switching
            # converts them so the move stays where it was.
            _is_mz = resolve_plunge_ref(op) == MACHINE_ZERO
            f_pref = ttk.Frame(self.f_prop_editor)
            f_pref._pkey = PLUNGE_REF_KEY
            f_pref.pack(fill="x", padx=10, pady=2)
            ttk.Label(f_pref, text=t("lbl_plunge_ref"), width=15).pack(side="left")
            _pref_map = {t("opt_ref_mandrel"): "mandrel",
                         t("opt_ref_machine_zero"): MACHINE_ZERO}
            _pref_var = tk.StringVar(value=t("opt_ref_machine_zero") if _is_mz
                                     else t("opt_ref_mandrel"))
            cb_pref = ttk.Combobox(f_pref, values=list(_pref_map.keys()),
                                   textvariable=_pref_var, state="readonly", width=18)
            cb_pref.pack(side="right", fill="x", expand=True)
            scroll_not_edit(cb_pref)

            def _on_pref(event=None, _i=idx, _v=_pref_var, _m=_pref_map):
                _op = self.app.params["operations"][_i]
                _old = resolve_plunge_ref(_op)
                _new = _m.get(_v.get(), "mandrel")
                if _new == _old:
                    return
                self._mz_convert_op(_op, "bend",
                                    [("plunge_start_x", "plunge_start_z"),
                                     ("plunge_end_x", "plunge_end_z")],
                                    to_mz=(_new == MACHINE_ZERO))
                _op[PLUNGE_REF_KEY] = _new
                self.refresh_ops_tree()
                self._schedule_auto_calc()
                self.on_op_select(None, _flush=False)
            cb_pref.bind("<<ComboboxSelected>>", _on_pref)
            self.helper.bind_tooltip(cb_pref, t("tip_ref_machine_zero"))
            if _is_mz:
                _pt_tip = t("tip_ref_machine_zero")

            _bsx = self._add_prop_entry(idx, "plunge_start_x", t("lbl_bend_start_x"), op, is_float=True,
                                 tooltip="Hareketin BAŞLANGIÇ X'i (mm, global koordinat). "
                                         "Takım buraya hızlı (G0) gelir, buradan itibaren "
                                         "besleme hızında ilerler. " + _pt_tip)
            _bsz = self._add_prop_entry(idx, "plunge_start_z", t("lbl_bend_start_z"), op, is_float=True,
                                 tooltip="Hareketin BAŞLANGIÇ Z'si (mm, global koordinat).")
            _bex = self._add_prop_entry(idx, "plunge_end_x", t("lbl_bend_end_x"), op, is_float=True,
                                 tooltip="Hareketin BİTİŞ X'i (mm, global koordinat). "
                                         "Besleme hareketi burada biter. " + _pt_tip)
            _bez = self._add_prop_entry(idx, "plunge_end_z", t("lbl_bend_end_z"), op, is_float=True,
                                 tooltip="Hareketin BİTİŞ Z'si (mm, global koordinat). "
                                         "Başlangıç Z'den farklıysa hareket eğik/eksenel olur.")
            self._add_same_spot_hint("bend", [(t("lbl_mz_start"), _bsx, _bsz),
                                              (t("lbl_mz_end"), _bex, _bez)],
                                     to_mz=not _is_mz)
            # Per-op pass retract (#90): cutting/bending own their retract too. It
            # behaves exactly like a roughing pass retract — it only pulls the tool
            # away AFTER the move; it no longer sets how far the tool travels.
            self._add_prop_entry(idx, "retract_x", t("lbl_op_retract_x"), op, is_float=True,
                                 default_hint=50.0,
                                 tooltip="Bu operasyonun geri çekilme X ofseti (mm). "
                                         "Hareket BİTTİKTEN sonra uygulanır — roughing ile aynı. "
                                         "Hareketin uzunluğunu ETKİLEMEZ. İŞARET ÖNEMSİZ — yön "
                                         "makineden gelir (rulo negatif taraftaysa −X).")
            self._add_prop_entry(idx, "retract_z", t("lbl_op_retract_z"), op, is_float=True,
                                 default_hint=50.0,
                                 tooltip="Bu operasyonun geri çekilme Z ofseti (mm).")
            self._add_retract_motion_field(idx, op)
            # Same tool-change block every other op type gets. The engine already
            # honored these keys here (resolve_tool_change_point runs before the
            # type check); only the editor was missing them.
            self._add_tool_change_fields(idx, op)
            self._apply_field_visibility(op_type)
            self._apply_label_highlights(op_type)   # #84
            return

        # Zones Button
        f_z = ttk.Frame(self.f_prop_editor)
        f_z.pack(fill="x", padx=2, pady=5)
        def open_zones():
            ZoneManager(self.frame.winfo_toplevel(), self.app, idx)

        btn_z = tk.Button(f_z, text=t("btn_variable_zones"), bg="lightblue", command=open_zones)
        btn_z.pack(fill="x")
        self.helper.bind_tooltip(btn_z, "Belirli Z derinliklerinde hız ve besleme değişimi tanımla. "
                                        "Örn: mandrel boynunda daha yavaş besleme, düz bölgede hızlı.")

        ttk.Separator(self.f_prop_editor, orient="horizontal").pack(fill="x", pady=5)

        # Common Props
        # Tool ID Selector
        f_tool = ttk.Frame(self.f_prop_editor)
        f_tool._pkey = "tool_id"
        f_tool.pack(fill="x", padx=10, pady=2)
        tk.Label(f_tool, text=t("lbl_tool_id")).pack(side="left")

        tool_ids = [tl["id"] for tl in self.ui_root.tool_library]
        if not tool_ids: tool_ids = ["T0101", "T0202"]

        cb_tool = ttk.Combobox(f_tool, values=tool_ids, width=15)
        cb_tool.pack(side="right")
        scroll_not_edit(cb_tool)
        cb_tool.set(op.get("tool_id", "T0101"))

        _r_var = tk.StringVar()
        def _init_r_var():
            tl = next((tl for tl in self.ui_root.tool_library if tl["id"] == op.get("tool_id", "")), None)
            if tl:
                r_cal = tl.get("r_tool")
                r = r_cal if r_cal is not None else tl.get("radius", op.get("r_tool", 0.0))
            else:
                r = op.get("r_tool", 0.0)
            _r_var.set(f"{r:.1f} mm")
        _init_r_var()

        def on_tool_change(event=None):
            tid = cb_tool.get().strip()
            if not tid:
                return
            self.app.on_param_change(f"operations[{idx}].tool_id", tid, "paths")
            found = next((tl for tl in self.ui_root.tool_library if tl["id"] == tid), None)
            if found:
                r_cal = found.get("r_tool")
                r = r_cal if r_cal is not None else found.get("radius", 0.0)
                self.app.on_param_change(f"operations[{idx}].r_tool", r, "paths")
                _r_var.set(f"{r:.1f} mm")

        cb_tool.bind("<<ComboboxSelected>>", on_tool_change)
        cb_tool.bind("<Return>", on_tool_change)
        cb_tool.bind("<FocusOut>", on_tool_change)
        self.helper.bind_tooltip(cb_tool, "Bu operasyon için kullanılacak takımı seç. "
                                          "Takım kütüphanesinde tanımlı rulolar listelenir.")

        f_r = ttk.Frame(self.f_prop_editor)
        f_r.pack(fill="x", padx=10, pady=2)
        ttk.Label(f_r, text=t("lbl_tool_radius"), width=15).pack(side="left")
        ttk.Label(f_r, textvariable=_r_var, foreground="#6c7086").pack(side="right")
        self._add_prop_entry(idx, "count", t("lbl_pass_count"), op, is_int=True, rebuild=True,
                             tooltip="Bu operasyonda oluşturulacak pas sayısı. "
                                     "Kaba işlemde: malzemeyi mandrel'e adım adım yaklaştıran pas sayısı. "
                                     "Bitirmede: genellikle 1–3 pas yeterlidir.")

        # #106 — "One pass = operation settings", per operation, DEFAULT ON.
        # Only shown where it can actually do something: a roughing op with a
        # single pass. It sits directly under Pass Count because that is the
        # field that makes it appear (count is rebuild=True, so 2→1 reveals it
        # and 1→2 hides it immediately). Out-of-universe keys are NOT hidden by
        # _apply_field_visibility, so this gate has to be here.
        if op_type == "roughing" and int(op.get("count", 1) or 1) <= 1:
            import single_pass_sync as _sps
            f_sps = ttk.Frame(self.f_prop_editor)
            f_sps._pkey = "single_pass_sync"
            f_sps.pack(fill="x", padx=10, pady=2)
            ttk.Label(f_sps, text=t("lbl_single_pass_sync"), width=15).pack(side="left")
            _sps_var = tk.BooleanVar(value=_sps.enabled(op))
            def _toggle_sps(i=idx, v=_sps_var):
                # Written literally (not popped when True) so the operator's
                # choice survives a round trip through .ssp — an absent key
                # means "never asked" and defaults ON, which is a different
                # thing from "deliberately on".
                self.app.params["operations"][i][_sps.OP_FLAG_KEY] = bool(v.get())
                # No recalc: this changes where the PASS TABLE writes, never the
                # toolpath. _schedule_auto_calc here would burn a full solve for
                # nothing on every click.
                self.refresh_ops_tree()
            ttk.Checkbutton(f_sps, variable=_sps_var, command=_toggle_sps).pack(side="right")
            self.helper.bind_tooltip(f_sps,
                "TEK PASLI operasyonda iki ayrı sayı olmasın diye. VARSAYILAN AÇIK.\n"
                "Bu operasyonda sadece 1 pas var, yani o pas zaten operasyonun kendisi. "
                "Açıkken pas tablosuna yazdığın değer AYRI bir pas değeri (pin) OLUŞTURMAZ, "
                "doğrudan bu operasyonun alanına yazılır — Klerens, Uzatma, Açı, Reach ve "
                "Bölge Başlangıç Z. Pas tablosunu açtığında bu operasyondaki MEVCUT pas "
                "değerleri de operasyona TAŞINIR.\n"
                "TAKIM YOLU DEĞİŞMEZ: taşınan değer motorun zaten kullandığı değerdir; "
                "sadece ikinci (çelişen) sayı ortadan kalkar. Ctrl+Z ile geri alınır.\n"
                "İKİ İSTİSNA taşınmaz (taşınsa yol GERÇEKTEN değişirdi) ve alt satırda "
                "gerekçesiyle yazılır: 'sac kenarını takip et' açıkken Reach, ve operasyon "
                "HAM X/Z modundayken (Pass Angle boş) Açı.\n"
                "KAPAT: bu operasyonda gerçekten pasa özel bir değer tutmak istiyorsan. "
                "Her operasyon için ayrı ayrı seçilir; diğer operasyonları etkilemez.\n"
                "Elle çizilen çıkış yolu ve kırılma noktalarına DOKUNULMAZ.")

        # Pass direction (Forward / Reverse) — roughing & finishing only.
        # Reverse flips only the cut traversal of each pass (geometry unchanged);
        # the pass-to-pass progression order stays the same.
        f_dir = ttk.Frame(self.f_prop_editor)
        f_dir._pkey = "direction"
        f_dir.pack(fill="x", padx=10, pady=2)
        ttk.Label(f_dir, text=t("lbl_direction"), width=15).pack(side="left")
        _dir_map = {t("opt_forward"): "forward", t("opt_reverse"): "reverse"}
        _dir_rev = {v: k for k, v in _dir_map.items()}
        _dir_var = tk.StringVar(value=_dir_rev.get(op.get("direction", "forward"), t("opt_forward")))
        cb_dir = ttk.Combobox(f_dir, values=list(_dir_map.keys()), textvariable=_dir_var,
                              state="readonly", width=16)
        cb_dir.pack(side="right", fill="x", expand=True)
        scroll_not_edit(cb_dir)
        def _on_dir(event=None, _i=idx, _v=_dir_var, _m=_dir_map):
            self.app.params["operations"][_i]["direction"] = _m.get(_v.get(), "forward")
            # R3 (one calc path): debounced async recalc.
            self._schedule_auto_calc()
        cb_dir.bind("<<ComboboxSelected>>", _on_dir)
        self.helper.bind_tooltip(cb_dir,
            "Pasın kesim (ilerleme) yönü.\n"
            "İleri (Forward): varsayılan yön.\n"
            "Ters (Reverse): kesim yönü tersine çevrilir (uç→kök).\n"
            "Çok paslı işlemde sadece her pasın kesim yönü değişir; "
            "pasların oluşturulma sırası aynı kalır.")

        # Tilt (B axis) — tilt-arm machines only (ID112). Per-op tilt source:
        # normal = follow surface normal (+offset), interp = linear in Z
        # between the op's Start Z and End Z (surface-position based).
        _adapter = getattr(self.app, "active_adapter", None)
        if _adapter is not None and _adapter.get_kinematics() == "tilt_arm":
            f_tm = ttk.Frame(self.f_prop_editor)
            f_tm._pkey = "tilt_mode"
            f_tm.pack(fill="x", padx=10, pady=2)
            ttk.Label(f_tm, text=t("lbl_tilt_mode"), width=15).pack(side="left")
            _tm_map = {t("opt_tilt_normal"): "normal", t("opt_tilt_interp"): "interp"}
            _tm_rev = {v: k for k, v in _tm_map.items()}
            _tm_var = tk.StringVar(value=_tm_rev.get(op.get("tilt_mode", "normal"),
                                                     t("opt_tilt_normal")))
            cb_tm = ttk.Combobox(f_tm, values=list(_tm_map.keys()), textvariable=_tm_var,
                                 state="readonly", width=16)
            cb_tm.pack(side="right", fill="x", expand=True)
            scroll_not_edit(cb_tm)
            def _on_tm(event=None, _i=idx, _v=_tm_var, _m=_tm_map):
                self.app.params["operations"][_i]["tilt_mode"] = _m.get(_v.get(), "normal")
                # R3 (one calc path): debounced async recalc.
                self._schedule_auto_calc()
                # Re-render so mode-specific fields (offset vs start/end) swap.
                self.on_op_select(None, _flush=False)
            cb_tm.bind("<<ComboboxSelected>>", _on_tm)
            self.helper.bind_tooltip(cb_tm,
                "Rulo eğim (B ekseni) kaynağı.\n"
                "Yüzey Normali: eğim her noktada mandrel yüzey normalini izler; "
                "Eğim Ofseti ile öne/arkaya yatırılabilir.\n"
                "Başlangıç→Bitiş: açı, noktanın Z konumuna bağlıdır — operasyonun "
                "Başlangıç Z'sinde başlangıç açısı, Bitiş Z'sinde bitiş açısı, "
                "arada Z'ye göre doğrusal geçiş.")
            if op.get("tilt_mode", "normal") == "interp":
                self._add_prop_entry(idx, "tilt_start", t("lbl_tilt_start"), op, is_float=True,
                                     tooltip="Operasyonun Başlangıç Z konumundaki eğim açısı (°). "
                                             "Açı yüzey konumuna (Z) bağlıdır, pasa değil — her pas "
                                             "aynı Z'de aynı açıyı kullanır. "
                                             "0° = radyal kızak (makine #1 ile aynı duruş), "
                                             "pozitif değer takımı +Z yönüne eğer.")
                self._add_prop_entry(idx, "tilt_end", t("lbl_tilt_end"), op, is_float=True,
                                     tooltip="Operasyonun Bitiş Z konumundaki eğim açısı (°). "
                                             "Aradaki noktalar Z'ye göre doğrusal geçer; bölge "
                                             "dışındaki Z değerleri uç açılara kırpılır.")
            else:
                self._add_prop_entry(idx, "tilt_offset", t("lbl_tilt_offset"), op, is_float=True,
                                     tooltip="Yüzey normaline eklenen sabit açı (°). "
                                             "Pozitif = takım ilerleme yönünde öne yatar (lead), "
                                             "negatif = geriye yatar (lag). B limitlerine kırpılır.")

        self._add_tool_change_fields(idx, op)

        # Zone range: Start Z to End Z  (with flat-section hint)
        try:
            flat_z = self.app.mandrel_mgr.get_flat_start_z()
            if flat_z is not None:
                f_hint = ttk.Frame(self.f_prop_editor)
                f_hint.pack(fill="x", padx=10, pady=(2, 0))
                hint_txt = t("lbl_flat_hint").format(f"{flat_z:.1f}")
                ttk.Label(f_hint, text=hint_txt,
                          foreground="#888800", font=("Arial", 8, "italic")).pack(side="left")
        except Exception:
            pass

        self._add_prop_entry(idx, "start_z", t("lbl_zone_start"), op, is_float=True,
                             tooltip="Bu operasyonun başladığı Z pozisyonu (mm, global koordinat). "
                                     "Pasların ilk temas noktasının Z değeri. "
                                     "Mandrel yüzünden itibaren ölçülür.")
        self._add_prop_entry(idx, "end_z", t("lbl_zone_end"), op, is_float=True,
                             tooltip="Bu operasyonun bittiği Z pozisyonu (mm, global koordinat). "
                                     "Pas bitiş noktasının Z değeri. "
                                     "Start Z'den büyük olmalı.")
        if op_type == "roughing":
            self._add_prop_entry(idx, "p2_z_extend", t("lbl_p2z_extend"), op, is_float=True,
                                 tooltip="Her pasın P2 temas noktasını Z ekseninde ileri kaydırır (mm). "
                                         "linear_approach modunda yaklaşım kolu bu kadar daha uzağa uzanır — "
                                         "paslar arasındaki boşluğu doldurmak için kullanılır. "
                                         "Önerilen değer: (Zone uzunluğu / pas sayısı) − P1 Z")

        self._add_prop_entry(idx, "proj_extend_bottom", t("lbl_proj_bottom"), op, is_float=True,
                             tooltip="Turkuaz projeksiyon çizgisini mandrel alt sınırının kaç mm altına uzat. "
                                     "Lineer şekillerde pozitif değer gir, küresel şekillerde 0 bırak.")
        self._add_prop_entry(idx, "proj_extend_top", t("lbl_proj_top"), op, is_float=True,
                             tooltip="Turkuaz projeksiyon çizgisini mandrel üst sınırının kaç mm üstüne uzat. "
                                     "Lineer şekillerde pozitif değer gir, küresel şekillerde 0 bırak.")

        # Per-op pass retract (#90, pure per-op): each operation carries its own
        # retract; there is no global value. Empty falls back to 50 mm.
        self._add_prop_entry(idx, "retract_x", t("lbl_op_retract_x"), op, is_float=True,
                             default_hint=50.0,
                             tooltip="Bu operasyonun pas geri çekilmesi için X ofseti (mm). "
                                     "Her şekillendirme pası (ve geri pası) sonrası rulo bu kadar "
                                     "DIŞARI çekilir. İŞARET ÖNEMSİZ — yön makineden gelir "
                                     "(rulo negatif taraftaysa −X). Boş = 50 mm.")
        self._add_prop_entry(idx, "retract_z", t("lbl_op_retract_z"), op, is_float=True,
                             default_hint=50.0,
                             tooltip="Bu operasyonun pas geri çekilmesi için Z ofseti (mm). Boş = 50 mm.")
        self._add_retract_motion_field(idx, op)
        self._add_mandrel_link_fields(idx, op, op_type)
        self._add_stop_short_field(idx, op)
        self._add_start_from_last_field(idx, op)

        if op_type == "roughing":
            _hdr = self._add_section_header("path_shape", t("lbl_path_shape_hdr"))
            ttk.Button(_hdr, text=" ? ", width=3,
                       command=lambda _op=op: self._show_pass_diagram(_op)).pack(side="right", padx=(4, 0))

            # Pass shape mode
            f_shape = ttk.Frame(self.f_prop_editor)
            f_shape._pkey = "pass_shape"
            f_shape.pack(fill="x", padx=2, pady=1)
            ttk.Label(f_shape, text=t("lbl_shape_mode"), width=15).pack(side="left")
            _shape_opts = ["spline", "linear_approach", "linear_full"]
            _shape_var = tk.StringVar(value=op.get("pass_shape", "spline"))
            cb_shape = ttk.Combobox(f_shape, values=_shape_opts, textvariable=_shape_var,
                                    state="readonly", width=16)
            cb_shape.pack(side="right", fill="x", expand=True)
            scroll_not_edit(cb_shape)
            def _on_shape(event=None, _i=idx, _v=_shape_var):
                self.app.params["operations"][_i]["pass_shape"] = _v.get()
                # R3 (one calc path): debounced async recalc.
                self._schedule_auto_calc()
                # Re-render so fields that only apply to certain shape modes
                # (P1 X, P2 Radius, Exit Tension, Exit Mid Rot/t, Approach ∥ Surf)
                # show/hide immediately.
                self.on_op_select(None)
            cb_shape.bind("<<ComboboxSelected>>", _on_shape)
            self.helper.bind_tooltip(cb_shape,
                "spline: P1→P2→P3 tam spline eğrisi (varsayılan).\n"
                "linear_approach: Z ekseninde yatay yaklaşım (P1X yoksayılır), P2→P3 spline eğrisi.\n"
                "linear_full: Z ekseninde yatay yaklaşım + P2→P3 düz çizgi — tamamen lineer, eğri yok.")

            pass_shape_val = op.get("pass_shape", "spline")
            is_linear = pass_shape_val in ("linear_approach", "linear_full")

            if is_linear:
                self._add_prop_entry(idx, "p2_radius", t("lbl_p2_radius"), op, is_float=True,
                                     tooltip="P2 köşesinde gerçek sabit-yarıçaplı bir daire yayı (fileto) oluşturur. "
                                             "linear_approach ve linear_full modlarında etkilidir.\n"
                                             "0 veya boş = keskin köşe (varsayılan).\n"
                                             "Yay, düz yaklaşım koluna ve çıkışa (P2→P3) tam tanjant olacak şekilde "
                                             "geometrik olarak hesaplanır — yaklaşıklama değil, gerçek yarıçap.\n"
                                             "Çok büyük değerler mevcut kol uzunluklarına göre otomatik sınırlanır.\n"
                                             "Tipik: 5–15 mm.")
                # #99: fillet point cap — PLC/SCL reçetesindeki nokta sayısını sınırlar.
                self._add_prop_entry(idx, "p2_radius_max_points", t("lbl_p2_max_pts"), op,
                                     is_int=True, default_hint="= ∞",
                                     tooltip="P2 fileto yayının PLC reçetesinde kaç noktaya kadar "
                                             "inebileceği (en fazla). BOŞ/0 = sınır yok (varsayılan, "
                                             "bugünkü davranış).\n"
                                             "NEDEN: tezgah her noktada durup hızlanıyor; sık noktalı "
                                             "fileto yavaş ve kesik kesik çalışıyor. Az nokta = daha "
                                             "akıcı hareket, daha kaba köşe.\n"
                                             "⚠️ SADECE PLC/SCL çıktısını etkiler — 3B görünüm ve normal "
                                             ".nc dosyası tam çözünürlükte kalır, yani ekranda bir "
                                             "değişiklik GÖRMEZSİNİZ. Etkisi SCL İnceleme penceresinde "
                                             "görülür.\n"
                                             "GÜVENLİK: sınır clearance'ı düşürecekse UYGULANMAZ; o pas "
                                             "sınırsız haliyle kalır ve size bildirilir.\n"
                                             "Tipik: 4–8 nokta.")
                # #101: the exit-leg twin of the fillet cap. Sits with the exit
                # shape controls (bow / arc / curl) because it caps whichever of
                # them produced the leg.
                self._add_prop_entry(idx, "exit_max_points", t("lbl_exit_max_pts"), op,
                                     is_int=True, default_hint="= ∞",
                                     tooltip="Çıkış kolunun (P2→P3) PLC reçetesinde kaç noktaya "
                                             "kadar inebileceği (en fazla). BOŞ/0 = sınır yok "
                                             "(varsayılan, bugünkü davranış).\n"
                                             "NEDEN: tezgah her noktada DURUYOR. Ölçüldü: düz bir "
                                             "çıkış 1 nokta, Çıkış Kavisi 14 mm ise 8 nokta.\n"
                                             "HANGİ ŞEKİL OLURSA OLSUN geçerlidir — Çıkış Kavisi "
                                             "(exit_bow), Çıkış Yay Açısı ve Kıvrım (exit_mid) "
                                             "hepsi bu kolda oluşur.\n"
                                             "⚠️ SADECE PLC/SCL çıktısını etkiler — 3B görünüm ve "
                                             ".nc dosyası tam çözünürlükte kalır; ekranda değişiklik "
                                             "GÖRMEZSİNİZ. Etkisi SCL İnceleme penceresinde görülür.\n"
                                             "GÜVENLİK: sınır clearance'ı düşürecekse UYGULANMAZ; o "
                                             "pas sınırsız haliyle kalır ve size bildirilir.\n"
                                             "ELLE ÇİZİLEN çıkış yoluna (#100) ASLA uygulanmaz — "
                                             "orada noktalar zaten sizin koyduklarınızdır.\n"
                                             "Tipik: 4–8 nokta.")
                # #81: exit_arc_angle is now PER-OP (this field); the Process-tab
                # spinbox is only the default for ops that leave this empty.
                self._add_prop_entry(idx, "exit_arc_angle", t("lbl_exit_arc"), op, is_float=True,
                                     default_hint="= global",
                                     tooltip="P2→P3 çıkış eğrisinin yay açısı (°, tanjant-kiriş). "
                                             "Pozitif = dışa doğru kavis, negatif = içe, 0 = düz çizgi.\n"
                                             "BOŞ = Process sekmesindeki genel değer kullanılır (eski davranış).\n"
                                             "Bu alan doluysa SADECE bu operasyonu etkiler (#81).\n"
                                             "Ters yönlü (reverse) paslarda kavis çıkış koluna taşınır; "
                                             "mandrele giren bacak düz kalır (#82).")
                # Exit Bow (mm) — kararlı P2→P3 kavis kontrolü (açı yerine YÜKSEKLİK).
                self._add_prop_entry(idx, "exit_bow", t("lbl_exit_bow"), op, is_float=True,
                                     tooltip="P2→P3 çıkış eğrisinin kavis YÜKSEKLİĞİ (mm). "
                                             "Pozitif = mandrel tepesine (+Z), negatif = tabana (−Z), 0/boş = kapalı.\n"
                                             "Çıkış Yay Açısı'ndan (°) FARKI: açıyla değil MİLİMETREYLE ölçülür, "
                                             "bu yüzden P3'ü OYNATMAZ ve asla kendi üstüne katlanmaz.\n"
                                             "Sabit el-yönü: kademeli açı yelpazesinde TÜM paslar aynı yöne "
                                             "kavislenir — ilk pas ters yöne kaçmaz.\n"
                                             "Reach-follow + kademeli açı ile dikleşen SON paslarda bile bozulmaz "
                                             "(Yay Açısı bu bölgede yarım daireyi aşıp 'komik hareket' yapar).\n"
                                             "P2 ile P3 aynı Z'ye yakınken (kavis yapıp geri dön) idealdir.\n"
                                             "Clearance'ı asla ihlal etmez (bkz. Kavis Kırp). "
                                             "DOLUYSA Çıkış Yay Açısı'nın yerini alır. Tipik: 5–30 mm.")
                # Exit Bow Bias — where the fullest part of the bow sits.
                self._add_prop_entry(idx, "exit_bow_bias", t("lbl_exit_bow_bias"), op, is_float=True,
                                     tooltip="Kavisin EN DOLGUN noktasının kiriş üzerindeki konumu (0.05–0.95, "
                                             "varsayılan 0.5 = orta).\n"
                                             "< 0.5 → tepe P2'ye yakın (önce yüzeyi kucaklar, sonra ayrılır).\n"
                                             "> 0.5 → tepe P3'e yakın (geç kalkış, P3'e yakın dolgunlaşır).\n"
                                             "Kavis YÜKSEKLİĞİNİ değiştirmez, yalnızca tepenin yerini kaydırır. "
                                             "Sadece exit_bow doluyken etkilidir.")
                # Exit Bow Trim toggle — how the bow respects clearance.
                f_ebt = ttk.Frame(self.f_prop_editor)
                f_ebt._pkey = "exit_bow_trim"
                f_ebt.pack(fill="x", padx=2, pady=1)
                ttk.Label(f_ebt, text=t("lbl_exit_bow_trim"), width=15).pack(side="left")
                ebt_var = tk.BooleanVar(value=bool(op.get("exit_bow_trim", True)))
                def toggle_ebt(i=idx, _v=ebt_var):
                    self.app.params["operations"][i]["exit_bow_trim"] = _v.get()
                    self._schedule_auto_calc()
                ttk.Checkbutton(f_ebt, variable=ebt_var, command=toggle_ebt).pack(side="right")
                self.helper.bind_tooltip(f_ebt,
                    "Çıkış Kavisi clearance'ı nasıl korusun (sadece exit_bow doluyken).\n"
                    "AÇIK (varsayılan) = KIRP: kavis TAM boyunda üretilir; parçaya fazla "
                    "yaklaşan kısım op'un KENDİ clearance yüzeyine kadar dışarı itilir "
                    "(o bölgede yüzeye paralel gider), sonra kavis devam eder. "
                    "Kısa/dik son pasta bile büyük kavis korunur; küçük teğet kırılması olur.\n"
                    "KAPALI = KISALT: kavis GENLİĞİ, hiçbir nokta clearance'ı ihlal etmeyene "
                    "kadar küçültülür — daha küçük ama tamamen pürüzsüz kavis (kırılmasız).\n"
                    "Her iki modda da P3 ve P1→P2 kolu YERİNDE kalır (clearance ihlali yok).")

            if pass_shape_val == "linear_approach":
                # #92 Çıkış Kıvrımı: M'ye kadar DÜZ, M'den sonra teğet yay.
                # Yarıçap doluyken Çıkış Orta Rot devre dışı kalır (karşılıklı dışlayan).
                def _num_set(_k):
                    try:
                        return abs(float(str(op.get(_k, "")).strip() or 0)) > 1e-4
                    except (TypeError, ValueError):
                        return False
                # Either radius alone switches the curl on (yalnız bitiş yarıçapı =
                # M'de düz başla, o yarıçapa yumuşakça gir).
                _curl_on = _num_set("exit_mid_radius") or _num_set("exit_mid_radius_end")

                self._add_prop_entry(idx, "exit_mid_radius", t("lbl_exit_mid_radius"), op,
                                     is_float=True, rebuild=True,
                                     tooltip="ÇIKIŞ KIVRIMI (mm, işaretli). T2→M arası DÜZ kalır, "
                                             "M'den sonrası bu yarıçapta SABİT bir yayla kıvrılır.\n"
                                             "Neden: düz kısım makinede daha akıcı/hızlıdır ve PLC "
                                             "seyreltmesinde 2 satıra iner; kavis sadece sac kenarına "
                                             "yakın, işe yaradığı yerde harcanır (kenarı kıvırarak "
                                             "parçayı SAĞLAMLAŞTIRIR).\n"
                                             "M'nin yeri = Çıkış Orta t (T2→P3 KİRİŞİ üzerinde oran).\n"
                                             "Kuyruk UZUNLUĞU = kalan |M→P3| — yani pas boyu değişmez, "
                                             "reach 'ne kadar gider'i, yarıçap 'ne kadar kıvrılır'ı belirler.\n"
                                             "Yarıçap AYNEN uygulanır: R1 sıkı bir kanca, R60 yayvan bir açılma.\n"
                                             "Bitiş noktası SERBEST: kuyruk kenardan ayrıldıktan sonra "
                                             "takip edilecek sac kenarı kalmaz (P3 artık hedef değil).\n"
                                             "İşaret: + = mandrel tepesine (+Z), − = tabana (−Z) — "
                                             "exit_bow ile AYNI sabit el-yönü, yelpazede ilk pas ters dönmez.\n"
                                             "Dönüş 90° ile SINIRLI (asla katlanmaz): sıkı bir yarıçapta yay "
                                             "90°'de durur ve kalan uzunluk o yönde DÜZ devam eder — yarıçap "
                                             "bozulmaz, toplam boy korunur.\n"
                                             "BOŞ/0 = kapalı (eski davranış birebir). DOLUYSA Çıkış Kavisi, "
                                             "Çıkış Yay Açısı ve Çıkış Orta Rot'un YERİNE geçer.\n"
                                             "Sadece ileri yönlü linear_approach paslarda geçerli.")

                # Bitiş yarıçapı — eğrilik kuyruk boyunca DEĞİŞİR (klotoid/ara faz).
                self._add_prop_entry(idx, "exit_mid_radius_end", t("lbl_exit_mid_radius_end"), op,
                                     is_float=True, rebuild=True,
                                     tooltip="Kuyruğun SONUNDAKİ yarıçap (mm). BOŞ = sabit yarıçap "
                                             "(yukarıdaki değer boyunca aynı) = eski davranış birebir.\n"
                                             "Doluysa eğrilik M'den uca doğru DOĞRUSAL değişir (klotoid — "
                                             "karayolu/demiryolu geçiş eğrisiyle aynı matematik).\n"
                                             "NEDEN: sabit yarıçapta düz kolun bittiği M noktasında bir "
                                             "EĞRİLİK SIÇRAMASI vardır (yön sürekli ama eğrilik 0'dan 1/R'ye "
                                             "anında atlar) — takım büküme çarparak girer, sac bükümü tek "
                                             "noktada toplanır. Değişken yarıçap bu bükümü duvara yayar.\n"
                                             "TİPİK KULLANIM: üstteki Kıvrım Yarıçapı'nı BOŞ bırak "
                                             "(M'de dümdüz başlar) ve buraya kenardaki sıkı değeri yaz "
                                             "(örn. −30) → yumuşak giriş, kenarda sıkı büküm.\n"
                                             "YÖN: işaret üstteki alandan gelir (o boşsa buradan); "
                                             "bu alanın yalnız BÜYÜKLÜĞÜ kullanılır → ters işaretle "
                                             "kuyruk ortada S yapamaz.\n"
                                             "90° dönüş sınırı ve clearance koruması aynen geçerlidir.")

                # Kıvrım clearance davranışı — exit_bow_trim ile aynı model.
                f_emt = ttk.Frame(self.f_prop_editor)
                f_emt._pkey = "exit_mid_trim"
                f_emt.pack(fill="x", padx=2, pady=1)
                ttk.Label(f_emt, text=t("lbl_exit_mid_trim"), width=15).pack(side="left")
                emt_var = tk.BooleanVar(value=bool(op.get("exit_mid_trim", True)))
                def toggle_emt(i=idx, _v=emt_var):
                    self.app.params["operations"][i]["exit_mid_trim"] = _v.get()
                    self._schedule_auto_calc()
                ttk.Checkbutton(f_emt, variable=emt_var, command=toggle_emt).pack(side="right")
                self.helper.bind_tooltip(f_emt,
                    "Çıkış Kıvrımı clearance'ı nasıl korusun (sadece Kıvrım Yarıçapı doluyken).\n"
                    "AÇIK (varsayılan) = KIRP: yay tam boyunda üretilir; parçaya fazla yaklaşan "
                    "noktalar op'un KENDİ clearance yüzeyine itilir (o bölgede yüzeye paralel gider). "
                    "M sabit kalır, düz kol asla oynamaz.\n"
                    "KAPALI = DÜZLEŞTİR: yayın GENLİĞİ yoktur, karşılığı EĞRİLİKTİR — hiçbir nokta "
                    "clearance'ı ihlal etmeyene kadar YARIÇAP BÜYÜTÜLÜR (daha yayvan ama tamamen "
                    "pürüzsüz kıvrım; en kötü halde düze yaklaşır).\n"
                    "Sadece İÇE kıvrım (−R) parçaya girebilir; dışa kıvrımda bu koruma zaten boştadır.")

                # #102: "Çıkış Orta Rot" (exit_mid_rotation) BU PANELDEN KALDIRILDI —
                # yerini pas başına Kırılma Noktaları aldı (Pas tablosu ▸ Kırılma
                # noktaları…), çünkü artık BİRDEN FAZLA kırılma olabiliyor ve her biri
                # pasa özel. Anahtar SİLİNMEDİ: eski programlarda duruyorsa motor onu
                # tek elemanlı bir kırılma listesi olarak okumaya devam ediyor
                # (`exit_breaks.legacy_break`), yani geometri birebir aynı kalıyor.
                # Editörde OK'a basıldığı an op'tan silinip pas listelerine yazılır.
                #
                # `exit_mid_t` KALDI: kıvrım (curl) M noktasını hâlâ ondan okuyor
                # (path_generator.py, `_make_curl_leg` çağrısı) — sadece kırılmaya ait
                # bir alan değil, bu yüzden kaldırılamaz.
                self._add_prop_entry(idx, "exit_mid_t", t("lbl_exit_mid_t"), op, is_float=True,
                                     tooltip="M noktasının çıkış üzerindeki konumu (oran, 0–1, varsayılan 0.5).\n"
                                             "Küçük = M P2'ye yakın (kıvrım erken başlar, düz kısım kısa), "
                                             "büyük = P3'e yakın (uzun düz kol, kısa kıvrım).\n"
                                             "0.05–0.95 arasına sınırlanır.\n"
                                             "ÇIKIŞ KIVRIMI için kullanılır: T2→P3 KİRİŞİ üzerinde oran "
                                             "(nokta yoğunluğundan bağımsız).\n"
                                             "⚠ Eski programlarda kalan 'Çıkış Orta Rot' değeri de bu konumu kullanır "
                                             "(orada oran nokta DİZİSİ üzerindedir). Yeni işlerde kırılma konumları "
                                             "Pas tablosu ▸ Kırılma noktaları… penceresinden verilir.")

            f_conf = ttk.Frame(self.f_prop_editor)
            f_conf._pkey = "conformal_clearance_operation_specific"
            f_conf.pack(fill="x", padx=2, pady=1)
            ttk.Label(f_conf, text=t("lbl_conformal_clr"), width=15).pack(side="left")
            # Show what the ENGINE will do, not a bare False. An op that has never
            # been touched inherits the global "Conformal Path - Rough"; showing
            # False there made the checkbox and the pass diagram disagree with the
            # machine, and made the first click write an explicit False that
            # silently flipped the pass to pure radial placement (F3, 2026-09-10).
            conf_var = tk.BooleanVar(value=resolve_conformal(op, self.app.params))
            lbl_inh = ttk.Label(f_conf, text=(t("lbl_conformal_inherited")
                                              if conformal_is_inherited(op) else ""),
                                foreground="#888")
            lbl_inh.pack(side="right", padx=(0, 4))
            def toggle_conformal(i=idx, _lbl=lbl_inh):
                # Writes the state the operator can actually see themselves
                # selecting, and the op stops inheriting from this point on.
                self.app.params["operations"][i]["conformal_clearance_operation_specific"] = conf_var.get()
                _lbl.config(text="")
                # R3 (one calc path): debounced async recalc.
                self._schedule_auto_calc()
            ttk.Checkbutton(f_conf, variable=conf_var, command=toggle_conformal).pack(side="right")
            self.helper.bind_tooltip(f_conf,
                "Temas noktası P2'yi mandrel yüzey normaline göre yerleştir (finishing gibi). "
                "Eğimli yüzeylerde clearance'ı doğru tutar. "
                "Kapalıysa saf radyal offset kullanılır.\n"
                "Hiç dokunulmamış operasyon, İşlem sekmesindeki genel "
                "'Konformal Yol – Kaba' ayarını devralır; kutuyu bir kez "
                "değiştirdiğinizde bu operasyon artık kendi değerini kullanır.")

            if is_linear:
                f_afs = ttk.Frame(self.f_prop_editor)
                f_afs._pkey = "approach_follow_surface"
                f_afs.pack(fill="x", padx=2, pady=1)
                ttk.Label(f_afs, text=t("lbl_approach_surf"), width=15).pack(side="left")
                afs_var = tk.BooleanVar(value=bool(op.get("approach_follow_surface", False)))
                def toggle_afs(i=idx):
                    self.app.params["operations"][i]["approach_follow_surface"] = afs_var.get()
                    # R3 (one calc path): debounced async recalc instead of a
                    # synchronous update_scene("paths") on the UI thread.
                    self._schedule_auto_calc()
                ttk.Checkbutton(f_afs, variable=afs_var, command=toggle_afs).pack(side="right")
                self.helper.bind_tooltip(f_afs,
                    "Yalnızca linear_approach / linear_full modunda.\n"
                    "Açık: P1→P2 yaklaşım kolu, mandrel yüzey teğetine PARALEL gider — eğimli "
                    "yüzeyde kol boyunca clearance SABİT kalır ve P2 fazladan dışarı itilmez.\n"
                    "Kapalı (varsayılan): kol dik (Z eksenine paralel) — sadece P2 yüzeye göre "
                    "yerleşir, kol açılı yüzeye paralel olmayabilir.\n"
                    "Dik (silindirik) yüzeyde iki mod da aynıdır.")

            if not is_linear:
                # Spline bow (2026-11-02): own key, NOT exit_bow — old spline ops
                # still carry a leftover exit_bow the spline always ignored.
                self._add_prop_entry(idx, "spline_bow", t("lbl_spline_bow"), op, is_float=True,
                                     tooltip="Spline'ın P2→P3 kısmının kavis YÜKSEKLİĞİ (mm). "
                                             "Pozitif = mandrel tepesine (+Z), negatif = tabana (−Z), "
                                             "0/boş = kapalı (eski spline birebir).\n"
                                             "P1, P2 ve P3 YERİNDE KALIR: Pas Açısı ve Reach "
                                             "aynı anlamı taşır, sadece aradaki eğri bükülür.\n"
                                             "P2'den çıkış ve P3'e varış yönü değişmez — temas "
                                             "noktasında yeni köşe oluşmaz.\n"
                                             "Lineer paslardaki Çıkış Kavisi ile aynı işaret ve "
                                             "aynı clearance kuralı (KIRP): parçaya fazla yaklaşan "
                                             "kısım op'un clearance yüzeyinde gider. Kavis yolu "
                                             "parçaya hiçbir zaman eskisinden daha yakın getirmez.\n"
                                             "Tipik: 3–15 mm.")
                self._add_prop_entry(idx, "spline_bow_bias", t("lbl_spline_bow_bias"), op, is_float=True,
                                     tooltip="Spline kavisinin EN DOLGUN noktasının P2→P3 üzerindeki "
                                             "konumu (0.05–0.95, varsayılan 0.5 = orta).\n"
                                             "< 0.5 → tepe P2'ye yakın, > 0.5 → P3'e yakın.\n"
                                             "Kavis YÜKSEKLİĞİNİ değiştirmez. Sadece Spline Kavisi "
                                             "doluyken etkilidir.")
                self._add_prop_entry(idx, "p1_x", t("lbl_p1x"), op, is_float=True,
                                     tooltip="Spline giriş noktasının (P1) temas noktasından X eksenindeki uzaklığı (mm). "
                                             "Büyük değer = rulo daha dışarıdan yanaşır, yumuşak giriş eğrisi. "
                                             "Tipik: 30–60 mm.\n"
                                             "Yalnızca spline modunda kullanılır.")
            self._add_prop_entry(idx, "p1_z", t("lbl_p1z"), op, is_float=True,
                                 tooltip="Spline giriş noktasının (P1) temas noktasından Z eksenindeki uzaklığı (mm). "
                                         "Büyük değer = rulo temas öncesi daha uzaktan yaklaşır. "
                                         "Tipik: 30–70 mm.")
            # ── Exit-mode indicator (#68 A2, #72 fix). pass_angle set = ANGULAR
            # (polar) mode: direction comes from Pass Angle. p3_x/p3_z are locked
            # ONLY when the engine truly ignores them — i.e. polar AND an explicit
            # length source is active (reach set, or follow mode). In polar mode
            # with reach EMPTY the legacy fallback still takes the LENGTH from
            # |p3|, so the fields stay editable there (#72).
            _polar = op.get("pass_angle", None) is not None
            _follow_pre = bool(op.get("reach_follow_blank", False))
            try:
                _rv = op.get("reach", None)
                _reach_set = _rv not in (None, "") and float(_rv) > 0
            except (TypeError, ValueError):
                _reach_set = False
            _p3_locked = _polar and (_reach_set or _follow_pre)
            # #100 D3: a hand-drawn exit tail OWNS the end of the pass — the last
            # waypoint is where it stops. Reach / Pass Angle / P3 no longer produce
            # anything, so they go read-only rather than sitting there looking live.
            # Nothing is deleted: remove the tail and they come straight back.
            _tail_owned = _has_exit_waypoints(op)
            if _tail_owned:
                _p3_locked = True
            f_xmode = ttk.Frame(self.f_prop_editor)
            f_xmode._section = "path_shape"   # #78: follows section visibility
            f_xmode.pack(fill="x", padx=2, pady=(4, 1))
            tk.Label(f_xmode,
                     text=(t("lbl_exit_mode_tail") if _tail_owned else
                           (t("lbl_exit_mode_polar") if _polar else t("lbl_exit_mode_raw"))),
                     font=("Arial", 8, "italic"),
                     fg=("#a05000" if _tail_owned else "#446688"),
                     anchor="w").pack(side="left", padx=10)

            self._add_prop_entry(idx, "p3_x", t("lbl_p3x"), op, is_float=True,
                                 readonly=_p3_locked,
                                 tooltip="Çıkış noktasının (P3) temas noktasından X eksenindeki uzaklığı (mm). "
                                         "P1 X'ten bağımsız olarak ayarlanabilir. "
                                         "Default: boş = P1 X değeri kullanılır.\n"
                                         "AÇISAL modda Reach doluysa (veya blank takibi açıksa) motor bu "
                                         "alanı KULLANMAZ → gri. Reach BOŞSA uzunluk hâlâ |p3|'ten gelir "
                                         "→ düzenlenebilir kalır.")
            self._add_prop_entry(idx, "p3_z", t("lbl_p3z"), op, is_float=True,
                                 readonly=_p3_locked,
                                 tooltip="Spline çıkış noktasının (P3) temas noktasından Z eksenindeki uzaklığı (mm). "
                                         "Negatif değer = rulo temas sonrası mandrel'in içine doğru ilerler (pas uzunluğu). "
                                         "Tipik: -10 ile -40 mm arası.\n"
                                         "AÇISAL modda Reach doluysa (veya blank takibi açıksa) gri; "
                                         "Reach boşsa uzunluk kaynağı budur → düzenlenebilir.")

            # ── Reach source (#68 A1, reworked for engine-side follow): Elle
            # (manual) / Sacı takip (live). Same stored key (reach_follow_blank);
            # old .ssp files map 1:1. Follow mode is computed INSIDE the engine
            # per pass — the op dict is never auto-rewritten, so switching back
            # to Elle at ANY time simply reveals the untouched manual values (R2).
            _follow = bool(op.get("reach_follow_blank", False))
            f_rsrc = ttk.Frame(self.f_prop_editor)
            f_rsrc._pkey = "reach_follow_blank"
            f_rsrc.pack(fill="x", padx=2, pady=1)
            ttk.Label(f_rsrc, text=t("lbl_reach_source"), width=15).pack(side="left")
            rfb_var = tk.BooleanVar(value=_follow)
            def _set_reach_source(i=idx, v=rfb_var):
                _op = self.app.params["operations"][i]
                if v.get() and not _op.get("reach_follow_blank", False):
                    # #73: robust follow needs a computable flange model — refuse
                    # honestly instead of silently freezing a stale value.
                    if self._blank_reach_values(_op) is None:
                        v.set(False)
                        messagebox.showinfo(t("msg_reach_title"), t("msg_follow_blocked"))
                        return
                # #77: mode switch is undoable. With quick batch armed, the copy
                # makes ONE undo step for every row — a second one here would
                # also pause the copy (an undo step means "a button did this").
                if not (self._qb is not None and self.var_quick_batch.get()):
                    self._push_undo(t("lbl_reach_source"))
                _op["reach_follow_blank"] = v.get()
                self.on_op_select(None, _flush=False)  # rebuild: lock/unlock + modifier rows
                self._schedule_auto_calc()
            btn_fill_now = ttk.Button(f_rsrc, text=t("btn_fill_reach_now"), width=9,
                                      state="disabled" if _follow else "normal",
                                      command=self.compute_reach_from_blank)
            btn_fill_now.pack(side="right", padx=(4, 0))
            self.helper.bind_tooltip(btn_fill_now,
                "Reach'i kalan sac flanşından BİR KEZ tahmin edip alana doldurur "
                "(toolbar Reach⟲ ile aynı iş; Ctrl+Z ile geri alınır). "
                "'Blank'i takip et' açıkken gereksizdir (motor pas başına zaten hesaplar) — gri.")
            rb_follow = ttk.Radiobutton(f_rsrc, text=t("rb_reach_follow"), value=True,
                                        variable=rfb_var, command=_set_reach_source)
            rb_follow.pack(side="right", padx=(4, 0))
            rb_manual = ttk.Radiobutton(f_rsrc, text=t("rb_reach_manual"), value=False,
                                        variable=rfb_var, command=_set_reach_source)
            rb_manual.pack(side="right")
            self.helper.bind_tooltip(f_rsrc,
                "Reach'in nereden geldiğini seçer.\n"
                "Elle: aşağıdaki Reach alanına kendin yazarsın.\n"
                "Blank'i takip et: motor HER PASIN reach'ini o pasın Z'sindeki kalan "
                "sac flanşından hesaplar — çıkış her pasta sacın ucunu 'öper'. "
                "Elle girilen değerler ASLA üzerine yazılmaz: Elle'ye döndüğünde "
                "aynen durur. Çarpan (×) ve Kaydırma (mm) senin kontrolündedir. "
                "TAHMİN; Blank Yarıçapı gerekir. Geçiş Ctrl+Z ile geri alınır.")

            _reach_var = self._add_prop_entry(
                idx, "reach", t("lbl_reach"), op, is_float=True,
                readonly=_follow or _tail_owned,   # #100 D3: the tail owns the end
                tooltip="Çıkış kolu uzunluğu |P2→P3| (mm) — tek 'erişim' parametresi (#61). "
                        "Boş/0 = eski davranış: uzunluk p3_x/p3_z'den gelir. "
                        "Değer girilince yön KORUNUR (Pass Angle varsa ondan, yoksa p3_x/p3_z "
                        "oranından) ve yalnızca uzunluk bu değere ölçeklenir.\n"
                        "'Blank'i takip et' açıkken motor pas başına hesaplar; alan salt-okunur "
                        "olur ve pas aralığını 'oto a→b' olarak gösterir. Elle değerin "
                        "altta saklı kalır ve Elle'ye dönünce aynen geri gelir.")
            if _follow:
                # Read-out only: the reach the ENGINE really used, first pass →
                # last pass, from its own record (path_generator.last_op_follow).
                # It used to be re-estimated here (_blank_reach_values), which
                # skips the slant correction, the offset and the reach_follow_min
                # floor and measures at start/end Z instead of each pass's own Z —
                # so the box could show a number no pass actually had
                # (2026-10-24). No saver exists, so this text is never written
                # back into the op.
                self._follow_reach_var = (idx, _reach_var)
                f_finfo = ttk.Frame(self.f_prop_editor)
                f_finfo._pkey = "reach_follow_blank"
                f_finfo.pack(fill="x", padx=2, pady=(0, 2))
                self._lbl_follow_info = tk.Label(
                    f_finfo, text="", font=("Arial", 8), anchor="w", justify="left",
                    wraplength=300)
                self._lbl_follow_info.pack(fill="x", padx=10)
                self.refresh_follow_info()

            if _follow:
                # Follow-mode MODIFIERS (user-owned, user request 2026-07-07):
                # factor (×) and offset (mm) shape the blank-derived reach.
                self._add_prop_entry(idx, "reach_blank_factor", t("lbl_reach_factor"), op, is_float=True,
                                     rebuild=True, force_calc=True,
                                     tooltip="Sactan hesaplanan reach'i ÇARPAN ile ölçekler.\n"
                                             "1.00 = tam sac ucunu öp (varsayılan), 0.90 = %90 (ucundan "
                                             "önce dur), 1.10 = %110 (ucunu geç).\n"
                                             "Boş = 1.00. Elle girilen reach'e ETKİSİZ.")
                self._add_prop_entry(idx, "reach_blank_offset", t("lbl_reach_offset"), op, is_float=True,
                                     rebuild=True, force_calc=True,
                                     tooltip="Sactan hesaplanan reach'e EKLENEN sabit mesafe (mm).\n"
                                             "-5 = sac ucundan 5 mm ÖNCE dur, +3 = ucu 3 mm geç.\n"
                                             "Çarpandan SONRA uygulanır: reach = flanş × çarpan + kaydırma.\n"
                                             "Boş = 0. Elle girilen reach'e ETKİSİZ.")

            # Progressive Reach fan (#68 A4: next to Reach — one concept, one
            # home). Gating unchanged: pass-angle mode + multi-pass. The checkbox
            # is YOURS (R2): follow mode never flips it — it is greyed there only
            # because the engine's per-pass follow supersedes the fan while active.
            if _polar and count > 1:
                f_reach = ttk.Frame(self.f_prop_editor)
                f_reach._pkey = "progressive_reach_enabled"
                f_reach.pack(fill="x", padx=2, pady=1)
                ttk.Label(f_reach, text=t("lbl_progressive_reach"), width=15).pack(side="left")
                reach_var = tk.BooleanVar(value=bool(op.get("progressive_reach_enabled", False)))
                def toggle_reach(i=idx):
                    self.app.params["operations"][i]["progressive_reach_enabled"] = reach_var.get()
                    self.on_op_select(None)
                    # R3 (one calc path): debounced async recalc.
                    self._schedule_auto_calc()
                _cb_reach = ttk.Checkbutton(f_reach, variable=reach_var, command=toggle_reach)
                _cb_reach.pack(side="right")
                if _follow:
                    _cb_reach.config(state="disabled")
                self.helper.bind_tooltip(f_reach,
                    "P2→P3 kol uzunluğunu (stroke) paslar boyunca lineer değiştir.\n"
                    "İlk pas: mevcut Reach değerini kullanır.\n"
                    "Son pas: Son Pas Reach değerine ulaşır (kısaltmak için daha küçük gir).\n"
                    "Ara paslar: lineer interpolasyon.\n"
                    "Açı yelpazesinden bağımsızdır — yön açıyla, uzunluk bununla ayarlanır.\n"
                    "Pass Angle boşsa etkisizdir. 'Blank'i takip et' açıkken motor pas başına "
                    "zaten hesapladığı için devre dışıdır (işaretin DEĞİŞMEZ, senindir).")
                if op.get("progressive_reach_enabled", False):
                    self._add_prop_entry(idx, "progressive_reach_end", t("lbl_reach_end"), op,
                                         is_float=True, readonly=_follow,
                                         tooltip="P2→P3 kolunun SON pasta ulaşacağı uzunluk (mm). "
                                                 "İlk pas mevcut Reach değerini kullanır, "
                                                 "son pas bu değere iner/çıkar. "
                                                 "'Blank'i takip et' açıkken motor pas başına hesaplar — "
                                                 "bu alan o sırada salt-okunurdur (değerin korunur).")

            self._add_section_header("pass_angle", t("lbl_pass_angle_hdr"))

            self._add_prop_entry(idx, "pass_angle", t("lbl_pass_angle"), op, is_float=True, rebuild=True,
                                 readonly=_tail_owned,   # #100 D3
                                 tooltip="P2 temas noktasındaki iç açı (derece). "
                                         "P2→P1 ve P2→P3 vektörleri arasındaki açı.\n"
                                         "180° = düz geçiş (P1-P2-P3 doğrusal). Küçük açı = P2'de sivri dönüş.\n"
                                         "P2→P3 kol uzunluğu (L3) korunur, sadece P3 yönü değişir.\n"
                                         "Boş bırakılırsa P3 X/Z değerleri doğrudan kullanılır (devre dışı).\n"
                                         "linear_approach'ta tipik aralık: 90°–180°.")

            if op.get("pass_angle", None) is not None and count > 1:
                f_prog = ttk.Frame(self.f_prop_editor)
                f_prog._pkey = "progressive_angle_enabled"
                f_prog.pack(fill="x", padx=2, pady=1)
                ttk.Label(f_prog, text=t("lbl_progressive"), width=15).pack(side="left")
                prog_var = tk.BooleanVar(value=bool(op.get("progressive_angle_enabled", False)))
                def toggle_progressive(i=idx):
                    self.app.params["operations"][i]["progressive_angle_enabled"] = prog_var.get()
                    # Re-render the editor so the fan end-angle field appears/hides
                    self.on_op_select(None)
                    # R3 (one calc path): debounced async recalc instead of a
                    # synchronous update_scene("paths") on the UI thread.
                    self._schedule_auto_calc()
                ttk.Checkbutton(f_prog, variable=prog_var, command=toggle_progressive).pack(side="right")
                self.helper.bind_tooltip(f_prog,
                    "Açıyı paslar boyunca Pass Angle'dan yelpaze bitiş açısına doğru lineer artır.\n"
                    "İlk pas: Pass Angle değerini kullanır.\n"
                    "Son pas: Yelpaze Bitiş Açısı (varsayılan 180° = düz geçiş).\n"
                    "Ara paslar: lineer interpolasyon.\n"
                    "Pass Angle boşsa bu ayar etkisizdir.")
                if op.get("progressive_angle_enabled", False):
                    self._add_prop_entry(idx, "progressive_angle_end", t("lbl_progressive_end"), op,
                                         is_float=True,
                                         tooltip="Yelpazenin SON pasta ulaşacağı açı (derece). "
                                                 "Boş = 180° (malzeme yüzey boyunca yatırılır). "
                                                 "Daha küçük bir değer yelpazeyi erken durdurur — "
                                                 "her pası 180°'ye kadar bükmek istemediğinde kullan. "
                                                 "Pass Angle'dan küçük değer yelpazeyi ters yöne açar.")
                # (Progressive Reach moved next to the Reach field — #68 A4.)
            self._add_prop_entry(idx, "clearance", t("lbl_clearance"), op, is_float=True,
                                 default_hint="= target clr",
                                 tooltip="Rulo temas noktasının blank yüzeyinden boşluğu (mm). "
                                         "Tüm pas tiplerinde aynı anlam: 0 = yüzeye temas (r_tool + part kalınlığı), "
                                         "pozitif = yüzeyden o kadar uzak. min_safety_gap güvenlik tabanıdır.")
            self._add_prop_entry(idx, "rot", t("lbl_rotation"), op, is_float=True,
                                 tooltip="Rulonun spline yolunun mandrel yüzeyine göre açısı (derece). "
                                         "Auto-Calc Angle açıksa bu değer otomatik hesaplanır. "
                                         "Manuel modda: 0° = Z eksenine paralel, pozitif değer = mandrel'e dönük.")

            self._add_section_header("contact_zone", t("lbl_contact_zone_hdr"))
            self._add_prop_entry(idx, "contact_zone_mm", t("lbl_zone_size"), op, is_float=True,
                                 tooltip="P2 etrafındaki yavaş besleme bölgesinin yarıçapı (mm). "
                                         "Bu mesafe içinde normal Feed yerine Feed Contact kullanılır. "
                                         "Default: 0 = devre dışı.")
            self._add_prop_entry(idx, "feed_contact", t("lbl_feed_contact"), op, is_float=True,
                                 tooltip="Temas bölgesinde kullanılacak yavaş besleme hızı (ilk pas için). "
                                         "Default: boş = normal pas Feed'i kullanılır.")
            if count > 1:
                self._add_prop_entry(idx, "feed_contact_end", t("lbl_feed_contact_end"), op, is_float=True,
                                     tooltip="Son pastaki temas bölgesi besleme hızı. Feed Contact'tan bu değere interpolasyon. "
                                             "Default: boş = Feed Contact sabit kalır.")

            self._add_section_header("back_pass", t("lbl_back_pass_hdr"))
            f_bp = ttk.Frame(self.f_prop_editor)
            f_bp._pkey = "back_pass_enabled"
            f_bp.pack(fill="x", padx=2, pady=1)
            ttk.Label(f_bp, text=t("lbl_enable"), width=15).pack(side="left")
            bp_var = tk.BooleanVar(value=bool(op.get("back_pass_enabled", False)))
            def toggle_bp(i=idx):
                self.app.params["operations"][i]["back_pass_enabled"] = bp_var.get()
                # R3 (one calc path): debounced async recalc.
                self._schedule_auto_calc()
                # Swap Order / Back Feed / Back Arc X/Z only matter when back-pass
                # is enabled — rebuild so they show/hide immediately.
                self.on_op_select(None)
            ttk.Checkbutton(f_bp, variable=bp_var, command=toggle_bp).pack(side="right")
            self.helper.bind_tooltip(f_bp,
                "Her ileri pasın ardından aynı yolu ters yönde tekrar geçer. "
                "Malzeme dağılımını dengeler, springback azaltır, yüzey kalitesini artırır.")

            if op.get("back_pass_enabled", False):
                f_bps = ttk.Frame(self.f_prop_editor)
                f_bps._pkey = "back_pass_swapped"
                f_bps.pack(fill="x", padx=2, pady=1)
                ttk.Label(f_bps, text=t("lbl_swap_order"), width=15).pack(side="left")
                bps_var = tk.BooleanVar(value=bool(op.get("back_pass_swapped", False)))
                def toggle_bps(i=idx):
                    self.app.params["operations"][i]["back_pass_swapped"] = bps_var.get()
                    # R3 (one calc path): debounced async recalc instead of a
                    # synchronous update_scene("paths") on the UI thread.
                    self._schedule_auto_calc()
                ttk.Checkbutton(f_bps, variable=bps_var, command=toggle_bps).pack(side="right")
                self.helper.bind_tooltip(f_bps,
                    "İleri ve geri pas sırasını ters çevirir. "
                    "Aktifken: geri pas şekli (P2→P3 ark) ilk olarak çalışır, "
                    "ardından ileri pas ters yönde (P3→P1) geri döner. "
                    "Sadece Back Pass Enable ile birlikte etkilidir.")
                self._add_prop_entry(idx, "back_pass_feed", t("lbl_back_feed"), op, is_float=True,
                                     tooltip="Geri pas besleme hızı (mm/dak). "
                                             "Boş = operasyonun normal besleme hızı kullanılır. "
                                             "Genellikle ileri pastan yavaş (ütüleme etkisi için).")
                self._add_prop_entry(idx, "back_pass_arc_x", t("lbl_back_arc_x"), op, is_float=True,
                                     tooltip="Geri pas, ileri pasın forming eğrisinin (P2 fileto + P3 çıkışı dahil) "
                                             "tam tersidir — yani P2 Radius'u ve çıkış eğrisini birebir izler.\n"
                                             "Back Arc X, bu eğriye X ekseninde parabolik bir bombe ekler: uçlarda "
                                             "(P3 ve T1) sıfır, orta noktada maksimum. 0 = ileri pasın tam aynası.\n"
                                             "Mandrel'e çok yaklaşırsa otomatik olarak minimum clearance'a geri çekilir "
                                             "(çarpışma riski yok).\n"
                                             "Pozitif = mandrel'den uzaklaşır, negatif = mandrel'e doğru.")
                self._add_prop_entry(idx, "back_pass_arc_z", t("lbl_back_arc_z"), op, is_float=True,
                                     tooltip="Geri pas forming eğrisine Z ekseninde parabolik bombe ekler (uçlarda sıfır, "
                                             "ortada maksimum). 0 = ileri pasın tam aynası.\n"
                                             "Mandrel'e çok yaklaşırsa otomatik olarak minimum clearance'a geri çekilir "
                                             "(çarpışma riski yok).")
        else:
            self._add_prop_entry(idx, "clearance", t("lbl_clearance"), op, is_float=True,
                                 default_hint="= allow.+safety",
                                 tooltip="Finishing pasının mandrel yüzeyinden ekstra uzaklığı (mm). "
                                         "0 = tam yüzey teması (r_tool + part_thickness). "
                                         "Pozitif değer = paso yüzeyden bu kadar daha uzakta kalır.")

            # Pass shape mode
            f_shape = ttk.Frame(self.f_prop_editor)
            f_shape._pkey = "pass_shape"
            f_shape.pack(fill="x", padx=2, pady=1)
            ttk.Label(f_shape, text=t("lbl_shape_mode"), width=15).pack(side="left")
            _shape_opts = ["spline", "linear_approach", "linear_full"]
            _shape_var = tk.StringVar(value=op.get("pass_shape", "spline"))
            cb_shape = ttk.Combobox(f_shape, values=_shape_opts, textvariable=_shape_var,
                                    state="readonly", width=16)
            cb_shape.pack(side="right", fill="x", expand=True)
            scroll_not_edit(cb_shape)
            def _on_shape(event=None, _i=idx, _v=_shape_var):
                self.app.params["operations"][_i]["pass_shape"] = _v.get()
                # R3 (one calc path): debounced async recalc.
                self._schedule_auto_calc()
            cb_shape.bind("<<ComboboxSelected>>", _on_shape)
            self.helper.bind_tooltip(cb_shape,
                "spline: P1→P2→P3 tam spline eğrisi (varsayılan).\n"
                "linear_approach: Z ekseninde yatay yaklaşım (P1X yoksayılır), P2→P3 spline eğrisi.\n"
                "linear_full: Z ekseninde yatay yaklaşım + P2→P3 düz çizgi — tamamen lineer, eğri yok.")

            # Straight Line Mode
            f_sl = ttk.Frame(self.f_prop_editor)
            f_sl._pkey = "straight_line_mode"
            f_sl.pack(fill="x", padx=2, pady=1)
            ttk.Label(f_sl, text=t("lbl_straight_line"), width=15).pack(side="left")
            sl_var = tk.BooleanVar(value=bool(op.get("straight_line_mode", False)))

            def toggle_straight_line(i=idx):
                self.app.params["operations"][i]["straight_line_mode"] = sl_var.get()
                # R3 (one calc path): debounced async recalc.
                self._schedule_auto_calc()

            ttk.Checkbutton(f_sl, variable=sl_var, command=toggle_straight_line).pack(side="right")
            self.helper.bind_tooltip(f_sl, "Bitirme pasını mandrel konturunu takip eden çok noktalı yol yerine "
                                           "iki nokta arası tek düz G1 hamlesi olarak oluştur. "
                                           "Basit konik veya düz yüzeyler için idealdir.")

        # Basic/Advanced gating: hide advanced-tagged fields (and now-empty
        # section headers) unless the global Advanced toggle is on. Runs for
        # both the roughing and finishing branches.
        self._apply_field_visibility(op_type)
        self._apply_label_highlights(op_type)   # #84

    def _add_prop_combo(self, op_idx, key, label, values, op_dict, tooltip="", current=None):
        f = ttk.Frame(self.f_prop_editor)
        f._pkey = key
        f.pack(fill="x", padx=2, pady=1)
        ttk.Label(f, text=label, width=15).pack(side="left")

        # `current` overrides the stored value for fields whose effective value
        # is resolved elsewhere (speed_mode: a disabled CSS op runs as RPM).
        # Without it the box would display a mode the engine will not use.
        curr = current if current is not None else op_dict.get(key, values[0])
        cb = ttk.Combobox(f, values=values, state="readonly")
        cb.set(curr)
        cb.pack(side="right", fill="x", expand=True)
        scroll_not_edit(cb)   # wheel scrolls the panel, never cycles the value

        def save(e):
            # Read the combo BEFORE flushing: _flush_entries() runs the entry
            # savers, and any field with rebuild=True (Pass Count, Pass Angle…)
            # calls on_op_select() which DESTROYS this combobox and rebuilds the
            # panel. Reading cb.get() afterwards would hit a dead widget and lose
            # the selection — the reason Speed/Feed Mode "wouldn't change" while
            # Direction (reads a StringVar) did. (user report 2026-07-08)
            new_val = cb.get()
            self.app.params["operations"][op_idx][key] = new_val
            self._flush_entries()
            self.on_op_select(None)
            self.update_time_estimate()

        cb.bind("<<ComboboxSelected>>", save)
        self.helper.bind_tooltip(cb, tooltip)
        self.helper.bind_tooltip(f, tooltip)

    def _add_prop_entry(self, op_idx, key, label, op_dict, is_int=False, is_float=False, tooltip="", rebuild=False,
                        default_hint=None, readonly=False, force_calc=False):
        f = ttk.Frame(self.f_prop_editor)
        f._pkey = key
        f.pack(fill="x", padx=2, pady=1)
        ttk.Label(f, text=label, width=15).pack(side="left")

        # Faded default hint at the far right (packed before the entry so the
        # entry still expands to fill the space between label and hint).
        # default_hint overrides the table for fields whose default depends on
        # op type (e.g. clearance).
        _dflt = default_hint if default_hint is not None else OP_PARAM_DEFAULTS.get(key)
        if _dflt is not None:
            _dtxt = _dflt if isinstance(_dflt, str) else _fmt_num(_dflt)
            tk.Label(f, text=f"{t('hint_default')} {_dtxt}",
                     fg=self.helper.HINT_COLOR, font=self.helper.HINT_FONT,
                     anchor="e").pack(side="right", padx=(4, 2))

        val = op_dict.get(key, "")
        var = tk.StringVar(value=str(val))

        def save(e=None):
            try:
                op = self.app.params["operations"][op_idx]
                raw = var.get().strip()
                # No-change guard: a plain selection flush re-runs EVERY field saver
                # with its existing value. If nothing actually changed, do no work
                # (no table refresh, no recalc, no panel rebuild) — this is what
                # makes a row click cheap. Real edits fall through unchanged.
                had = key in op
                if raw == "":
                    if not had:
                        return
                    op.pop(key, None)
                else:
                    v = raw
                    if is_int: v = int(v)
                    elif is_float: v = float(v)
                    if had and op.get(key) == v:
                        return
                    op[key] = v
                self.refresh_ops_tree()
                if self.app.params.get("auto_calculate_paths", False):
                    self._schedule_auto_calc()
                elif force_calc:
                    # Follow-mode visual tuning knobs (reach factor/offset): recompute
                    # even with manual calc, so the 3D/sim blank overlay reflects the
                    # new reach. Without this the overlay keeps the cached reach and
                    # the factor looks ignored (user report 2026-07-08).
                    self._schedule_forced_calc()
                if rebuild:
                    # Re-render the property panel so visibility of fields that
                    # depend on this value (e.g. Pass Count -> Feed Contact End,
                    # Pass Angle -> Progressive) updates immediately. _flush=False
                    # avoids re-entering this same save() via _flush_entries.
                    self.on_op_select(None, _flush=False)
            except: pass

        entry = ttk.Entry(f, textvariable=var)
        entry.pack(side="right", fill="x", expand=True)
        if readonly:
            # #68: display-only field (e.g. reach under follow-blank). No saver
            # is registered and no save bindings exist, so this field can NEVER
            # write a (possibly stale) value back into the op.
            entry.config(state="readonly")
        else:
            self._active_entry_savers.append(save)
            entry.bind("<FocusOut>", save)
            entry.bind("<Return>", save)
            entry.bind("<Button-1>", lambda e: e.widget.focus_force())
        self.helper.bind_tooltip(entry, tooltip)
        self.helper.bind_tooltip(f, tooltip)
        return var

    # ── Pass Diagram Popup ────────────────────────────────────────────────
    def _show_pass_diagram(self, op):
        """Open a canvas-based visual guide: which parameter affects which part of the pass."""
        dlg = tk.Toplevel(self.frame.winfo_toplevel())
        dlg.title(t("dlg_pass_diagram"))
        dialog_sizing.fit(dlg, 980, 560)
        dlg.resizable(True, True)

        frm_top = ttk.Frame(dlg)
        frm_top.pack(fill="x", padx=10, pady=(8, 2))
        ttk.Label(frm_top, text=t("lbl_shape"), font=("Arial", 9, "bold")).pack(side="left", padx=(0, 6))
        shape_var = tk.StringVar(value=op.get("pass_shape", "spline"))
        for s in ("spline", "linear_approach", "linear_full"):
            ttk.Radiobutton(frm_top, text=s, variable=shape_var, value=s).pack(side="left", padx=6)

        # Two-column layout: diagram canvas (left, resizable) + formula panel (right, fixed)
        frm_main = ttk.Frame(dlg)
        frm_main.pack(fill="both", expand=True, padx=10, pady=4)

        canvas = tk.Canvas(frm_main, bg="#1a1a2e", highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True)

        frm_form = tk.Frame(frm_main, bg="#0d1520", width=232)
        frm_form.pack(side="right", fill="y")
        frm_form.pack_propagate(False)

        tk.Label(frm_form, text=t("lbl_param_formulas"),
                 bg="#0d1520", fg="#7799cc",
                 font=("Consolas", 9, "bold")).pack(pady=(6, 2))
        tk.Frame(frm_form, bg="#223355", height=1).pack(fill="x", padx=4, pady=(0, 3))

        form_text = tk.Text(frm_form, bg="#0d1520", fg="#cce0ff",
                            font=("Consolas", 8), width=29, wrap=tk.WORD,
                            state="disabled", relief="flat",
                            cursor="arrow", padx=8, pady=2,
                            highlightthickness=0, insertwidth=0)
        form_text.pack(fill="both", expand=True)
        form_text.tag_config("hdr",  foreground="#6699cc", font=("Consolas", 8, "bold"))
        form_text.tag_config("fml",  foreground="#88ccaa")
        form_text.tag_config("val",  foreground="#ffbb55")
        form_text.tag_config("note", foreground="#778899")

        ttk.Button(dlg, text=t("btn_close"), command=dlg.destroy).pack(pady=(0, 8))

        def _update_formulas(shape):
            form_text.config(state="normal")
            form_text.delete("1.0", tk.END)

            def h(s): form_text.insert(tk.END, s + "\n", "hdr")
            def f(s): form_text.insert(tk.END, s + "\n", "fml")
            def v(s): form_text.insert(tk.END, s + "\n", "val")
            def n(s): form_text.insert(tk.END, s + "\n", "note")
            def sp():  form_text.insert(tk.END, "\n")

            p1x_  = float(op.get("p1_x",  40.0))
            p1z_  = float(op.get("p1_z",  50.0))
            p3z_  = abs(float(op.get("p3_z", -20.0)))
            p3x_r = op.get("p3_x", None)
            p3x_  = float(p3x_r) if p3x_r is not None else p1x_
            step_ = max(float(op.get("step",  5.0)), 1.0)
            rot_  = float(op.get("rot",   0.0))
            p2r_  = float(op.get("p2_radius", 0.0))
            cf_   = resolve_conformal(op, self.app.params)
            pa_r  = op.get("pass_angle", None)
            pa_   = float(pa_r) if pa_r is not None else None
            bow_  = float(op.get("exit_bow", 0.0) or 0.0)

            h("── P1  (entry point) ───")
            f("P1.Z = P2.Z − p1_z")
            v(f"     = P2.Z − {p1z_:.0f} mm")
            if shape == "spline":
                f("P1.X = P2.X + p1_x")
                v(f"     = P2.X + {p1x_:.0f} mm")
                n("  radial lift before contact")
            else:
                f("P1.X = P2.X")
                n("  horizontal approach (no X lift)")
            sp()
            h("── P3  (exit point) ────")
            f("P3.Z = P2.Z + |p3_z|")
            n("  p3_z stored as negative,")
            n("  abs() applied at runtime")
            v(f"     = P2.Z + {p3z_:.0f} mm")
            f("P3.X = P2.X + p3_x")
            v(f"     = P2.X + {p3x_:.0f} mm")
            sp()
            if pa_ is not None:
                h("── pass_angle ───────────")
                f("angle at P2 between")
                f("  P1→P2 (incoming) and")
                f("  P2→P3 (outgoing)")
                v(f"= {pa_:.0f}°")
                n("  larger → steeper exit")
                sp()

            # ── Reach family cheat-sheet (#68 A5): the precedence chain the
            # engine actually applies, with this op's live values.
            _reach_ = op.get("reach", None)
            _folw_  = bool(op.get("reach_follow_blank", False))
            _fac_   = op.get("reach_blank_factor", 1.0)
            _prE_   = bool(op.get("progressive_reach_enabled", False))
            h("── reach = |P2→P3| ─────")
            if pa_ is not None:
                f("ANGULAR mode (pass_angle set):")
                f("  direction ← pass_angle")
                f("  length    ← reach")
                n("  p3_x/p3_z NOT used")
                n("  (legacy: length falls back")
                n("   to |p3| if reach empty)")
            else:
                f("RAW mode (pass_angle empty):")
                f("  P3 = (p3_x, p3_z)")
                f("  reach rescales the vector,")
                f("  X/Z ratio preserved")
            if _reach_ not in (None, ""):
                v(f"reach = {float(_reach_):.1f} mm")
                n("  reach set → exit END is")
                n("  clearance-independent")
            else:
                v("reach = (empty → legacy)")
            if _folw_:
                f("FOLLOW BLANK is ON:")
                f("  reach ← flange model ×factor")
                v(f"  factor = {float(_fac_ or 1.0):.2f}")
                n("  refreshed before EVERY calc;")
                n("  release: switch back to Elle")
            if _prE_ and pa_ is not None:
                f("reach fan: pass1 = reach,")
                _pre_ = op.get("progressive_reach_end", "?")
                v(f"  last pass = {_pre_} mm")
            sp()
            if shape == "spline" and abs(rot_) > 0.1:
                h("── rot  (rotation) ─────")
                f("tilts the P1-P2-P3 spline")
                f("around P2 in the X-Z plane")
                v(f"= {rot_:.0f}°")
                n("  +° rotates toward tip")
                sp()
            if shape in ("linear_approach", "linear_full") and abs(bow_) > 1e-4:
                h("── exit_bow ─────────────")
                f("P2→P3 bow HEIGHT (mm):")
                f("  Bézier, endpoints fixed")
                v(f"  = {bow_:+.0f} mm")
                n("  + → top(+Z), − → base")
                n("  same side every pass;")
                n("  keeps P3 pinned; trims")
                n("  to clr; never folds")
                bias_ = min(max(float(op.get("exit_bow_bias", 0.5) or 0.5),
                                0.05), 0.95)
                f(f"bias {bias_:.2f}: peak pos")
                n("  0=near P2 · 1=near P3")
                n("  (height unchanged)")
                sp()
            h("── step ─────────────────")
            f("radial spacing per pass")
            f("next P2.X = P2.X − step")
            v(f"= {step_:.1f} mm")
            sp()
            if p2r_ > 0.5:
                h("── p2_radius ────────────")
                f("corner fillet at P2")
                v(f"= {p2r_:.1f} mm")
                sp()
            if cf_:
                h("── conformal_clearance_operation_specific ──")
                f("shifts P2 along mandrel")
                f("surface normal for uniform")
                f("roller-to-blank gap")
                n("  uses profile normals")
                if conformal_is_inherited(op):
                    n("  inherited from the global")
                    n("  Conformal Path - Rough setting")

            form_text.config(state="disabled")

        zoom = [1.0]
        pan  = [0.0, 0.0]
        drag = [None, None]

        def _redraw(event=None):
            canvas.delete("all")
            w = canvas.winfo_width()  or 700
            h = canvas.winfo_height() or 460
            self._draw_pass_diagram(canvas, w, h, shape_var.get(), op,
                                    zoom[0], (pan[0], pan[1]))

        def _on_scroll(event):
            factor = 1.15
            delta = getattr(event, "delta", 0)
            if delta > 0 or getattr(event, "num", 0) == 4:
                zoom[0] = min(zoom[0] * factor, 8.0)
            else:
                zoom[0] = max(zoom[0] / factor, 0.25)
            _redraw()

        def _on_drag_start(event):
            drag[0] = event.x;  drag[1] = event.y

        def _on_drag(event):
            if drag[0] is not None:
                pan[0] += event.x - drag[0]
                pan[1] += event.y - drag[1]
                drag[0] = event.x;  drag[1] = event.y
                _redraw()

        def _on_drag_end(event):
            drag[0] = None

        canvas.bind("<MouseWheel>",      _on_scroll)
        canvas.bind("<Button-4>",        _on_scroll)
        canvas.bind("<Button-5>",        _on_scroll)
        canvas.bind("<ButtonPress-1>",   _on_drag_start)
        canvas.bind("<B1-Motion>",       _on_drag)
        canvas.bind("<ButtonRelease-1>", _on_drag_end)
        canvas.bind("<Double-Button-1>",
                    lambda e: (zoom.__setitem__(0, 1.0),
                               pan.__setitem__(0, 0.0),
                               pan.__setitem__(1, 0.0),
                               _redraw()))

        def _on_shape_change(*_):
            _redraw()
            _update_formulas(shape_var.get())

        shape_var.trace_add("write", _on_shape_change)
        canvas.bind("<Configure>", _redraw)
        dlg.after(80, lambda: (_redraw(), _update_formulas(shape_var.get())))

    def _draw_pass_diagram(self, canvas, W, H, shape, op, zoom=1.0, pan=(0.0, 0.0)):
        """Static representative pass diagram — positions are fixed for visual clarity;
        actual param values appear only in annotation labels.
        zoom: scroll-wheel factor; pan: (dx,dy) drag offset in canvas pixels."""
        import math as _m
        import numpy as _np

        # ── Palette ──────────────────────────────────────────────────────
        C_MAND   = "#3a7abf";  C_MFILL = "#1e3a5a"
        C_PATH   = "#ff9944"
        C_GHOST  = "#7755bb"
        C_PT_C   = "#ff5555"   # P2 contact
        C_PT_A   = "#55dd88"   # P1/P3
        C_DZ     = "#6699ff"   # Z-dimension
        C_DX     = "#ffaa44"   # X-dimension
        C_ANG    = "#ffee44"   # angle arc
        C_STEP   = "#bb88ff"   # step ghost
        C_RADIUS = "#44eecc"   # P2 fillet
        C_CONF   = "#44aaff"   # conformal normal
        C_LBL    = "#ddeeff"
        C_OFF    = "#4a5060"   # inactive
        C_AX     = "#2a3a4a"

        # ── Read actual values (labels only — positions are fixed) ───────
        p1x  = float(op.get("p1_x",  40.0))
        p1z  = float(op.get("p1_z",  50.0))
        p3z  = abs(float(op.get("p3_z", -20.0)))
        p3x_raw = op.get("p3_x", None)
        p3x  = float(p3x_raw) if p3x_raw is not None else p1x
        step = max(float(op.get("step",  5.0)), 1.0)
        rot  = float(op.get("rot",   0.0))
        p2r  = float(op.get("p2_radius", 0.0))
        conformal   = resolve_conformal(op, self.app.params)
        pa_raw      = op.get("pass_angle", None)
        pa          = float(pa_raw) if pa_raw is not None else None
        exit_bow    = float(op.get("exit_bow", 0.0) or 0.0)
        exit_bow_bias = min(max(float(op.get("exit_bow_bias", 0.5) or 0.5), 0.05), 0.95)
        pos_x = self.app.params.get("roller_positive_x_side", True)
        xs = 1.0 if pos_x else -1.0   # +1 = mandrel below, -1 = mandrel above
        # exit_bow (mm) → perpendicular Bézier control point (visual only, scaled
        # + clamped). Fixed handedness (chord rotated +90°), sign carried by the
        # bow value — mirrors the engine's _bezier_bow so every pass bows the same
        # way (no first-pass flip). The control point also slides along the chord
        # by exit_bow_bias (peak position). Peak of a quadratic Bézier is half the
        # control offset, so lift by 2× to match.
        _bow_px = max(-70.0, min(70.0, exit_bow * 3.0))
        def ebow_ctrl(A, B):
            mx = A[0] + exit_bow_bias * (B[0] - A[0])
            my = A[1] + exit_bow_bias * (B[1] - A[1])
            dx, dy = B[0] - A[0], B[1] - A[1]
            L = _m.hypot(dx, dy) or 1.0
            px, py = -dy / L, dx / L        # fixed +90° handedness (no flip)
            return (mx + px * 2.0 * _bow_px, my + py * 2.0 * _bow_px)

        is_linear = shape in ("linear_approach", "linear_full")
        is_full   = (shape == "linear_full")

        # ── Fixed representative canvas positions ──────────────────────────
        # These are chosen to always look clear regardless of actual param values.
        # xs=+1: mandrel is below (large canvas Y); xs=-1: mandrel is above (small Y).
        cx_p2 = W * 0.42
        cy_p2 = H * (0.52 if xs > 0 else 0.48)

        P2  = (cx_p2, cy_p2)
        # Mandrel block: below (xs=1) or above (xs=-1)
        mand_near = cy_p2 + xs * H * 0.14
        mand_far  = cy_p2 + xs * H * 0.26

        # P1: entry
        if is_linear:
            P1 = (W * 0.10, cy_p2)                        # horizontal approach
        else:
            P1 = (W * 0.10, cy_p2 - xs * H * 0.30)       # above/below (spline arch)

        # P3: exit (always angled away from mandrel)
        P3 = (W * 0.80, cy_p2 - xs * H * 0.25)

        # Ghost pass (one step farther from mandrel)
        STEP_PX = 32                                       # fixed visual step height
        P2g = (cx_p2, cy_p2 - xs * STEP_PX)
        if is_linear:
            P1g = (W * 0.10, cy_p2 - xs * STEP_PX)
        else:
            P1g = (W * 0.10, cy_p2 - xs * (H * 0.30 + STEP_PX))
        P3g = (W * 0.80, cy_p2 - xs * (H * 0.25 + STEP_PX))

        # ── Draw helpers ──────────────────────────────────────────────────
        def circle(cx_, cy_, r, fill, outline=""):
            canvas.create_oval(cx_-r, cy_-r, cx_+r, cy_+r,
                               fill=fill, outline=outline or fill, width=2)

        def text(cx_, cy_, s, color, anchor="center", bold=False, sz=9):
            fnt = ("Consolas", sz, "bold") if bold else ("Consolas", sz)
            canvas.create_text(cx_, cy_, text=s, fill=color, font=fnt, anchor=anchor)

        def qbez(a, ctrl, b, n=36):
            """Quadratic bezier a→b via ctrl → flat point list."""
            a, ctrl, b = (_np.array(a, dtype=float), _np.array(ctrl, dtype=float),
                          _np.array(b, dtype=float))
            pts = []
            for i in range(n + 1):
                t = i / n
                p = (1-t)**2*a + 2*(1-t)*t*ctrl + t**2*b
                pts += [float(p[0]), float(p[1])]
            return pts

        def arch(a, mid, b, n=40):
            """Quadratic bezier that passes through 'mid' at t=0.5, guaranteed visible."""
            a, mid, b = (_np.array(a, dtype=float), _np.array(mid, dtype=float),
                         _np.array(b, dtype=float))
            midAB = (a + b) * 0.5
            ctrl  = 2.0*mid - midAB          # passes through mid at t=0.5
            # Guarantee ≥40px perpendicular bow
            chord = b - a
            cl = float(_np.linalg.norm(chord)) + 1e-9
            cu = chord / cl
            perp = _np.array([-cu[1], cu[0]])
            if float(_np.dot(perp, mid - midAB)) < 0:
                perp = -perp
            if float(_np.dot(ctrl - midAB, perp)) < 80.0:
                ctrl = midAB + perp * 80.0
            return qbez(a, ctrl, b, n)

        # ── Zoom helpers (all positions are "base space"; zp() → canvas space) ──
        zcx, zcy = W / 2, H / 2

        def zp(x, y):
            return (zcx + (x - zcx) * zoom + pan[0],
                    zcy + (y - zcy) * zoom + pan[1])

        def zpts(lst):
            out = []
            for i in range(0, len(lst), 2):
                out += list(zp(lst[i], lst[i+1]))
            return out

        def zsz(base): return max(7, int(base * zoom))
        def zlw(base): return max(1, int(base * zoom))

        # ── Draw helpers (take BASE coords, apply zp internally) ──────────
        def circle(cx_, cy_, r, fill, outline=""):
            zx, zy = zp(cx_, cy_)
            zr = max(2, r * zoom)
            canvas.create_oval(zx-zr, zy-zr, zx+zr, zy+zr,
                               fill=fill, outline=outline or fill, width=zlw(2))

        def text(cx_, cy_, s, color, anchor="center", bold=False, sz=9):
            zx, zy = zp(cx_, cy_)
            fnt = ("Consolas", zsz(sz), "bold") if bold else ("Consolas", zsz(sz))
            canvas.create_text(zx, zy, text=s, fill=color, font=fnt, anchor=anchor)

        def bracket_h(x1, x2, y, color, label):
            zx1, zy  = zp(x1, y);  zx2, _ = zp(x2, y)
            zt = max(3, int(5 * zoom))
            for zxv in (zx1, zx2):
                canvas.create_line(zxv, zy-zt, zxv, zy+zt, fill=color, width=1)
            canvas.create_line(zx1, zy, zx2, zy, fill=color, width=1, dash=(3,3))
            ly = zy - zsz(12) if xs > 0 else zy + zsz(12)
            canvas.create_text((zx1+zx2)/2, ly, text=label,
                               fill=color, font=("Consolas", zsz(8)), anchor="center")

        def bracket_v(x, y1, y2, color, label, right=True):
            zx, zy1 = zp(x, y1);  _, zy2 = zp(x, y2)
            zt = max(3, int(5 * zoom))
            for zyv in (zy1, zy2):
                canvas.create_line(zx-zt, zyv, zx+zt, zyv, fill=color, width=1)
            canvas.create_line(zx, zy1, zx, zy2, fill=color, width=1, dash=(3,3))
            anch = "w" if right else "e"
            off  = max(6, int(6 * zoom))
            canvas.create_text(zx + (off if right else -off), (zy1+zy2)/2,
                               text=label, fill=color,
                               font=("Consolas", zsz(8)), anchor=anch)

        def dashline(a, b, color):
            canvas.create_line(*zp(*a), *zp(*b), fill=color, dash=(2,5), width=1)

        def leader_text(anchor_base, label_base, s, color, sz=8, anchor="w"):
            """Label with a dashed leader line; both coords in base space."""
            zax, zay = zp(*anchor_base)
            zlx, zly = zp(*label_base)
            dr = max(2.5, 3.0 * zoom)
            canvas.create_oval(zax-dr, zay-dr, zax+dr, zay+dr, fill=color, outline="")
            canvas.create_line(zax, zay, zlx, zly, fill=color, dash=(2, 4), width=1)
            canvas.create_text(zlx, zly, text=s, fill=color,
                               font=("Consolas", zsz(sz)), anchor=anchor)

        # ── Axes ──────────────────────────────────────────────────────────
        az_y = cy_p2 + xs * H * 0.04
        canvas.create_line(*zp(W*0.06, az_y), *zp(W*0.93, az_y),
                           fill=C_AX, width=1, arrow=tk.LAST)
        text(W*0.94, az_y, "Z", C_LBL, anchor="w", bold=True, sz=10)

        ax_x0 = W * 0.055
        ax_bot = cy_p2 + xs * H * 0.30
        ax_top = cy_p2 - xs * H * 0.38
        canvas.create_line(*zp(ax_x0, max(ax_bot, ax_top)),
                           *zp(ax_x0, min(ax_bot, ax_top)),
                           fill=C_AX, width=1, arrow=tk.LAST)
        text(ax_x0, min(ax_bot, ax_top) - 8,
             "X ↑ away" if xs > 0 else "X ↓ away", C_LBL, bold=True, sz=8)

        # ── Mandrel block ─────────────────────────────────────────────────
        my1, my2 = min(mand_near, mand_far), max(mand_near, mand_far)
        mr1x, mr1y = zp(W*0.04, my1);  mr2x, mr2y = zp(W*0.96, my2)
        canvas.create_rectangle(mr1x, mr1y, mr2x, mr2y,
                                fill=C_MFILL, outline=C_MAND, width=zlw(2))
        rw_b = int(W * 0.92);  rh_b = int(my2 - my1)
        HS = max(8, rw_b // 12)
        for k in range(-rh_b, rw_b, HS):
            xa = W*0.04 + max(0, k);       ya = my1 + max(0, -k)
            xb = W*0.04 + min(rw_b, k+rh_b); yb = ya + (xb - (W*0.04 + max(0, k)))
            yb = min(yb, my2)
            if xa < xb and ya < my2:
                canvas.create_line(*zp(xa, ya), *zp(xb, yb), fill=C_MAND, width=1)
        text(W*0.50, (my1+my2)/2, "MANDREL", C_MAND, bold=True, sz=9)
        canvas.create_line(*zp(P2[0], P2[1]),
                           *zp(P2[0], my1 if xs > 0 else my2),
                           fill=C_MAND, dash=(3,4), width=1)

        # ── Ghost pass ────────────────────────────────────────────────────
        if is_linear:
            canvas.create_line(*zp(*P1g), *zp(*P2g), fill=C_GHOST, width=1, dash=(4,3))
            if is_full:
                canvas.create_line(*zp(*P2g), *zp(*P3g), fill=C_GHOST, width=1, dash=(4,3))
            else:
                gctrl = ebow_ctrl(P2g, P3g)
                canvas.create_line(*zpts(qbez(P2g, gctrl, P3g, n=24)),
                                   fill=C_GHOST, width=1, dash=(4,3))
        else:
            canvas.create_line(*zpts(arch(P1g, P2g, P3g, n=28)),
                               fill=C_GHOST, width=1, dash=(4,3))
        dashline(P2, P2g, C_STEP)
        _step_mid = ((P2[0]+P2g[0])/2, (P2[1]+P2g[1])/2)
        leader_text(_step_mid, (P2[0]-68, _step_mid[1]),
                    f"step = {step:.1f}mm", C_STEP, sz=8, anchor="e")
        circle(*P2g, 4, C_GHOST)

        # ── Main toolpath ─────────────────────────────────────────────────
        pw = zlw(3)
        if shape == "spline":
            canvas.create_line(*zpts(arch(P1, P2, P3)), fill=C_PATH, width=pw)

        elif shape == "linear_approach":
            canvas.create_line(*zp(*P1), *zp(*P2), fill=C_PATH, width=pw)
            ctrl_e = ebow_ctrl(P2, P3)
            canvas.create_line(*zpts(qbez(P2, ctrl_e, P3)), fill=C_PATH, width=pw)
            if p2r > 0.5:
                zx2, zy2 = zp(*P2);  zrr = max(5, int(18*zoom))
                canvas.create_arc(zx2-zrr, zy2-zrr, zx2+zrr, zy2+zrr,
                                  start=0, extent=90*xs,
                                  outline=C_RADIUS, style=tk.ARC, width=zlw(2))
                leader_text((P2[0]+18, P2[1]-xs*9),
                            (P2[0]+58, P2[1]-xs*30),
                            f"p2_radius\n{p2r:.1f}mm", C_RADIUS, sz=8)

        else:  # linear_full
            canvas.create_line(*zp(*P1), *zp(*P2), fill=C_PATH, width=pw)
            canvas.create_line(*zp(*P2), *zp(*P3), fill=C_PATH, width=pw)
            if p2r > 0.5:
                zx2, zy2 = zp(*P2);  zrr = max(5, int(18*zoom))
                canvas.create_arc(zx2-zrr, zy2-zrr, zx2+zrr, zy2+zrr,
                                  start=0, extent=90*xs,
                                  outline=C_RADIUS, style=tk.ARC, width=zlw(2))
                leader_text((P2[0]+18, P2[1]-xs*9),
                            (P2[0]+58, P2[1]-xs*30),
                            f"p2_radius\n{p2r:.1f}mm", C_RADIUS, sz=8)

        # ── Dimension annotations — format: "param_name = value  (what it sets)" ──
        ann_y_z1 = P1[1] - xs * 22
        dashline(P1, (P1[0], ann_y_z1), C_DZ)
        dashline(P2, (P2[0], ann_y_z1), C_DZ)
        bracket_h(P1[0], P2[0], ann_y_z1, C_DZ, f"p1_z  {p1z:.0f}mm")

        ann_y_z3 = P3[1] - xs * 22
        dashline(P3, (P3[0], ann_y_z3), C_DZ)
        dashline(P2, (P2[0], ann_y_z3), C_DZ)
        bracket_h(P2[0], P3[0], ann_y_z3, C_DZ, f"p3_z  {p3z:.0f}mm")

        if not is_linear:
            bracket_v(P1[0]-24, P1[1], P2[1], C_DX,
                      f"p1_x\n{p1x:.0f}mm", right=False)
        bracket_v(P3[0]+10, P3[1], P2[1], C_DX, f"p3_x\n{p3x:.0f}mm")

        # Pass Angle arc
        if pa is not None and not is_full:
            ar = 24
            v1 = (P1[0]-P2[0], P1[1]-P2[1]);  v2 = (P3[0]-P2[0], P3[1]-P2[1])
            a1 = _m.degrees(_m.atan2(-v1[1], v1[0]))
            a2 = _m.degrees(_m.atan2(-v2[1], v2[0]))
            lo, ext = min(a1, a2), abs(a2-a1)
            if ext > 180: lo, ext = max(a1, a2), 360-ext
            zx2, zy2 = zp(*P2);  zar = max(12, int(ar*zoom))
            canvas.create_arc(zx2-zar, zy2-zar, zx2+zar, zy2+zar,
                              start=lo, extent=ext, outline=C_ANG, style=tk.ARC, width=zlw(2))
            am = _m.radians(lo + ext/2)
            _ang_off = ar + 40
            _ang_ax = P2[0] + _ang_off * _m.cos(am)
            _ang_ay = P2[1] - _ang_off * _m.sin(am)
            leader_text((P2[0] + ar*_m.cos(am), P2[1] - ar*_m.sin(am)),
                        (_ang_ax, _ang_ay),
                        f"pass_angle\n{pa:.0f}°", C_ANG, sz=8,
                        anchor="w" if _m.cos(am) >= 0 else "e")

        # Exit bow label (uses leader line to avoid crowding P2)
        if shape == "linear_approach" and abs(exit_bow) > 1e-4:
            ctrl_e_pt = ebow_ctrl(P2, P3)
            _et_lbl = (ctrl_e_pt[0] + 8, ctrl_e_pt[1] + xs * 34)
            leader_text(ctrl_e_pt, _et_lbl,
                        f"exit_bow\n{exit_bow:+.0f}mm", C_ANG, sz=8)

        # Rotation arc (spline only) — leader line keeps label away from pass_angle text
        if not is_linear and abs(rot) > 0.5:
            rr = 16
            vis_ext = max(20, min(int(abs(rot)*2), 110)) * (1 if rot > 0 else -1)
            zx2, zy2 = zp(*P2);  zrr = max(8, int(rr*zoom))
            canvas.create_arc(zx2-zrr, zy2-zrr, zx2+zrr, zy2+zrr,
                              start=90, extent=vis_ext,
                              outline="#dd66ff", style=tk.ARC, width=zlw(2), dash=(3,2))
            _rot_anchor = (P2[0] + rr*_m.cos(_m.radians(90 + vis_ext/2)),
                           P2[1] - rr*_m.sin(_m.radians(90 + vis_ext/2)))
            leader_text(_rot_anchor, (P2[0] + 52, P2[1] - xs*36),
                        f"rot  {rot:.0f}°", "#dd66ff", sz=8)

        # Conformal normal arrow
        if conformal:
            cn_end = (P2[0]+6, P2[1] - xs * 44)
            ash = (max(4,int(8*zoom)), max(5,int(10*zoom)), max(2,int(4*zoom)))
            canvas.create_line(*zp(*P2), *zp(*cn_end), fill=C_CONF, width=zlw(2),
                               arrow=tk.LAST, arrowshape=ash)
            leader_text(cn_end, (cn_end[0]+12, cn_end[1]-8),
                        "conformal\nclearance ON", C_CONF, sz=8, anchor="w")

        # ── Point markers ──────────────────────────────────────────────────
        lbl_off = -18 if xs > 0 else +28
        circle(*P1, 6, C_PT_A, "#001100")
        text(P1[0], P1[1]+lbl_off, "P1\n(Entry)",   C_PT_A, bold=True, sz=9)
        circle(*P2, 7, C_PT_C, "#110000")
        text(P2[0], P2[1]-lbl_off, "P2\n(Contact)", C_PT_C, bold=True, sz=9)
        circle(*P3, 6, C_PT_A, "#001100")
        text(P3[0], P3[1]+lbl_off, "P3\n(Exit)",    C_PT_A, bold=True, sz=9)

        # ── Legend (fixed at bottom — text capped at 8pt, no inactive items) ──
        leg_y = H - 18
        if shape == "spline":
            items = [
                (C_PT_A,    "P1/P3 — approach & exit"),
                (C_PT_C,    "P2 — contact point"),
                (C_DZ,      "Z offsets"),
                (C_DX,      "X offsets"),
                (C_ANG,     "Pass Angle"),
                ("#dd66ff", "Rotation"),
                (C_STEP,    "Step per pass"),
            ]
        elif shape == "linear_approach":
            items = [
                (C_PT_A,   "P1 approach / P3 exit"),
                (C_PT_C,   "P2 contact"),
                (C_DZ,     "Approach Z / P3 Z"),
                (C_DX,     "P3 X — exit height"),
                (C_RADIUS, "P2 Radius — fillet"),
                (C_ANG,    "Pass Angle / Exit Tension"),
                (C_STEP,   "Step"),
            ]
        else:
            items = [
                (C_PT_A,   "P1 approach / P3 exit"),
                (C_PT_C,   "P2 contact"),
                (C_DZ,     "Approach Z / P3 Z"),
                (C_DX,     "P3 X — exit height"),
                (C_RADIUS, "P2 Radius — fillet"),
                (C_STEP,   "Step"),
            ]
        lsz = 8   # legend text never scales — keeps rows from overlapping
        col_w = max(1, (W - 20) / len(items))
        for k, (color, lbl) in enumerate(items):
            lx = 10 + k * col_w
            canvas.create_rectangle(lx, leg_y-2, lx+10, leg_y+8, fill=color, outline="")
            canvas.create_text(lx+14, leg_y+3, text=lbl,
                               fill=color, font=("Consolas", lsz), anchor="w")

    # ── Reference Points ──────────────────────────────────────────────────

    _REF_COLORS = ["yellow", "deeppink", "cyan", "lime", "orange", "magenta", "white"]

    def _build_ref_points_panel(self):
        frm = ttk.LabelFrame(self.frame, text=t("frm_ref_points"))
        frm.pack(fill="x", padx=5, pady=(0, 3))

        f_tv = ttk.Frame(frm)
        f_tv.pack(fill="x", padx=2, pady=(2, 0))

        cols = ("Z", "X", "Label")
        self.tree_refs = ttk.Treeview(f_tv, columns=cols, show="headings", height=3)
        self.tree_refs.heading("Z",     text="Z (mm)"); self.tree_refs.column("Z",     width=75,  anchor="center")
        self.tree_refs.heading("X",     text="X (mm)"); self.tree_refs.column("X",     width=75,  anchor="center")
        self.tree_refs.heading("Label", text="Label");  self.tree_refs.column("Label", width=130)
        sb_r = ttk.Scrollbar(f_tv, orient="vertical", command=self.tree_refs.yview)
        self.tree_refs.configure(yscrollcommand=sb_r.set)
        sb_r.pack(side="right", fill="y")
        self.tree_refs.pack(fill="x")
        self.tree_refs.bind("<Double-1>", lambda e: self._edit_ref_point())

        f_btns = ttk.Frame(frm)
        f_btns.pack(fill="x", padx=2, pady=(2, 3))
        ttk.Button(f_btns, text=t("btn_ref_add"),    width=7, command=self._add_ref_point).pack(side="left", padx=(0, 2))
        ttk.Button(f_btns, text=t("btn_ref_remove"), width=9, command=self._remove_ref_point).pack(side="left", padx=2)
        ttk.Button(f_btns, text=t("btn_edit"),       width=5, command=self._edit_ref_point).pack(side="left", padx=2)

        self.refresh_ref_points_tree()

    def refresh_ref_points_tree(self):
        try: tv = self.tree_refs
        except AttributeError: return
        tv.delete(*tv.get_children())
        for i, pt in enumerate(self.app.params.get("reference_points", [])):
            z   = float(pt.get("z", 0.0))
            x   = float(pt.get("x", 0.0))
            lbl = str(pt.get("label", ""))
            tv.insert("", "end", iid=str(i), values=(f"{z:.1f}", f"{x:.1f}", lbl))

    def _ref_point_dialog(self, title, z=0.0, x=0.0, label=""):
        """Show a small dialog; returns (z, x, label) or None.
        z/x are offsets from the current roller tip — (0,0) = at tip."""
        dlg = tk.Toplevel(self.frame.winfo_toplevel())
        dlg.title(title)
        dialog_sizing.fit(dlg, 290, 165)
        dlg.resizable(False, False)
        dlg.grab_set()
        result = [None]

        for row, (text, var_val) in enumerate([(t("lbl_z_offset_tip"), str(z)),
                                               (t("lbl_x_offset_tip"), str(x)),
                                               (t("lbl_label_colon"),  label)]):
            ttk.Label(dlg, text=text).grid(row=row, column=0, padx=10, pady=5, sticky="w")
            v = tk.StringVar(value=var_val)
            ttk.Entry(dlg, textvariable=v, width=14).grid(row=row, column=1, padx=8, pady=5)
            if row == 0: var_z = v
            elif row == 1: var_x = v
            else: var_lbl = v

        def _ok():
            try: result[0] = (float(var_z.get()), float(var_x.get()), var_lbl.get().strip())
            except ValueError: return
            dlg.destroy()

        f_b = ttk.Frame(dlg)
        f_b.grid(row=3, column=0, columnspan=2, pady=6)
        ttk.Button(f_b, text=t("btn_ok"),     command=_ok,           width=8).pack(side="left",  padx=4)
        ttk.Button(f_b, text=t("btn_cancel"), command=dlg.destroy,   width=8).pack(side="right", padx=4)
        dlg.bind("<Return>", lambda e: _ok())
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        dlg.wait_window()
        return result[0]

    def _add_ref_point(self):
        tip_x = float(self.app.params.get("home_x", 0.0))
        tip_z = float(self.app.params.get("home_z", 0.0))
        res = self._ref_point_dialog(t("dlg_add_ref_point"), z=0.0, x=0.0)
        if res is None: return
        dz, dx, label = res
        z, x = tip_z + dz, tip_x + dx
        pts = self.app.params.setdefault("reference_points", [])
        color = self._REF_COLORS[len(pts) % len(self._REF_COLORS)]
        pts.append({"z": z, "x": x, "label": label, "color": color})
        self.refresh_ref_points_tree()
        self.app.update_scene("ref_points")

    def _remove_ref_point(self):
        sel = self.tree_refs.selection()
        if not sel: return
        idx = int(sel[0])
        pts = self.app.params.get("reference_points", [])
        if 0 <= idx < len(pts):
            pts.pop(idx)
        self.refresh_ref_points_tree()
        self.app.update_scene("ref_points")

    def _edit_ref_point(self):
        sel = self.tree_refs.selection()
        if not sel: return
        idx = int(sel[0])
        pts = self.app.params.get("reference_points", [])
        if not (0 <= idx < len(pts)): return
        pt = pts[idx]
        tip_x = float(self.app.params.get("home_x", 0.0))
        tip_z = float(self.app.params.get("home_z", 0.0))
        res = self._ref_point_dialog(t("dlg_edit_ref_point"),
                                     z=float(pt.get("z", 0.0)) - tip_z,
                                     x=float(pt.get("x", 0.0)) - tip_x,
                                     label=str(pt.get("label", "")))
        if res is None: return
        dz, dx, lbl = res
        pt["z"], pt["x"], pt["label"] = tip_z + dz, tip_x + dx, lbl
        self.refresh_ref_points_tree()
        self.app.update_scene("ref_points")

    # ── Operations ────────────────────────────────────────────────────────

    def open_op_suggester(self):
        from ui.dialogs.op_suggester import OpSuggesterDialog
        OpSuggesterDialog(self.ui_root, self.app, self.ui_root.tool_library,
                          self._apply_suggested_ops)

    def _apply_suggested_ops(self, ops, blank_thickness):
        """Callback from OpSuggesterDialog Apply: insert the reviewed ops and,
        if the user changed the blank thickness in the dialog, route it through
        on_param_change so it persists like any other Process-tab edit."""
        cur = float(self.app.params.get("final_part_thickness_on_mandrel", 2.0))
        if blank_thickness and abs(float(blank_thickness) - cur) > 1e-9:
            self.app.on_param_change("final_part_thickness_on_mandrel", float(blank_thickness))
        if "operations" not in self.app.params:
            self.app.params["operations"] = []
        self._push_undo(t("btn_suggest_ops"))
        self.app.params["operations"].extend(ops)
        self.refresh_ops_tree()

    @staticmethod
    def _split_op(op, sizes, end_z_fallback):
        """Split a multi-pass op into contiguous chunk-ops that reproduce it EXACTLY (#64).

        `sizes` = list of chunk pass-counts (each >=1, must sum to op count).
        `end_z_fallback` = the Z the engine uses when end_z is None (mandrel top_z), so an
        open-ended op can still be sliced into concrete chunks. Returns a list of op dicts.

        Exact because Z, pass_angle (→progressive_angle_end), reach (→progressive_reach_end)
        and interp-tilt all progress LINEARLY across passes, so a chunk covering passes
        [a..b] with its endpoints set to the a/b sub-range values reproduces that slice.
        Single-pass chunks collapse the fan to a fixed value. Everything else is copied.
        """
        C = int(op.get("count", 1))
        sizes = [int(s) for s in sizes]
        if any(s < 1 for s in sizes) or sum(sizes) != C:
            raise ValueError(f"chunk sizes {sizes} must be >=1 and sum to count {C}")

        def lerp(v0, v1, i):
            return v0 if C <= 1 else v0 + (i / (C - 1)) * (v1 - v0)

        Zs = float(op.get("start_z", 10.0))
        Ze = float(op["end_z"]) if op.get("end_z") is not None else float(end_z_fallback)

        has_pa = op.get("pass_angle") is not None
        As = float(op.get("pass_angle")) if has_pa else None
        prog_a = has_pa and bool(op.get("progressive_angle_enabled", False)) and C > 1
        Ae = float(op.get("progressive_angle_end", 180.0)) if prog_a else As

        rv = op.get("reach", None)
        try:
            rv = float(rv) if rv not in (None, "") else None
        except (TypeError, ValueError):
            rv = None
        if rv is not None and rv <= 0:
            rv = None
        prog_r = has_pa and bool(op.get("progressive_reach_enabled", False)) and C > 1
        if prog_r:
            import math
            Rbase = rv if rv is not None else math.hypot(
                float(op.get("p3_x", 0.0) or 0.0), abs(float(op.get("p3_z", -20.0) or 0.0)))
            Rend = float(op.get("progressive_reach_end", Rbase))

        interp_tilt = op.get("tilt_mode") == "interp"
        Ts = float(op.get("tilt_start", 0.0)) if interp_tilt else None
        Te = float(op.get("tilt_end", 0.0)) if interp_tilt else None

        chunks, a = [], 0
        for m in sizes:
            b = a + m - 1
            ch = dict(op)
            ch["count"] = m
            ch["start_z"] = round(lerp(Zs, Ze, a), 6)
            ch["end_z"] = round(lerp(Zs, Ze, b), 6)
            if prog_a:
                ch["pass_angle"] = round(lerp(As, Ae, a), 6)
                ch["progressive_angle_enabled"] = m > 1
                if m > 1:
                    ch["progressive_angle_end"] = round(lerp(As, Ae, b), 6)
            elif has_pa:
                ch["pass_angle"] = As
            if prog_r:
                ch["reach"] = round(lerp(Rbase, Rend, a), 6)
                ch["progressive_reach_enabled"] = m > 1
                if m > 1:
                    ch["progressive_reach_end"] = round(lerp(Rbase, Rend, b), 6)
            elif rv is not None:
                ch["reach"] = rv
            if interp_tilt:
                ch["tilt_start"] = round(lerp(Ts, Te, a), 6)
                ch["tilt_end"] = round(lerp(Ts, Te, b), 6)
            # Per-pass pins (pass_edits) are keyed by op-LOCAL index — remap the
            # keys inside this chunk's range to chunk-local, drop the rest, so a
            # pin stays on the SAME physical pass after the split (#79).
            _pe_all = op.get("pass_edits") or {}
            if _pe_all:
                _ch_pe = {}
                for _k, _v in _pe_all.items():
                    try:
                        _ki = int(_k)
                    except (TypeError, ValueError):
                        continue
                    if a <= _ki <= b and isinstance(_v, dict) and _v:
                        _ch_pe[str(_ki - a)] = dict(_v)
                if _ch_pe:
                    ch["pass_edits"] = _ch_pe
                else:
                    ch.pop("pass_edits", None)
            chunks.append(ch)
            a = b + 1
        return chunks

    @staticmethod
    def _pass_series(op, end_z_fallback):
        """Per-pass {z, angle, reach, tilt} for an op, using the SAME linear formulas
        as ``_split_op``. This is the single source of truth for the per-pass geometry
        that split slices and merge concatenates. ``angle``/``reach``/``tilt`` are None
        when the op does not use that field (so equality means "both unused")."""
        import math
        C = int(op.get("count", 1))

        def lerp(v0, v1, i):
            return v0 if C <= 1 else v0 + (i / (C - 1)) * (v1 - v0)

        Zs = float(op.get("start_z", 10.0))
        Ze = float(op["end_z"]) if op.get("end_z") is not None else float(end_z_fallback)

        has_pa = op.get("pass_angle") is not None
        As = float(op.get("pass_angle")) if has_pa else None
        prog_a = has_pa and bool(op.get("progressive_angle_enabled", False)) and C > 1
        Ae = float(op.get("progressive_angle_end", 180.0)) if prog_a else As

        rv = op.get("reach", None)
        try:
            rv = float(rv) if rv not in (None, "") else None
        except (TypeError, ValueError):
            rv = None
        if rv is not None and rv <= 0:
            rv = None
        prog_r = has_pa and bool(op.get("progressive_reach_enabled", False)) and C > 1
        if prog_r:
            Rbase = rv if rv is not None else math.hypot(
                float(op.get("p3_x", 0.0) or 0.0), abs(float(op.get("p3_z", -20.0) or 0.0)))
            Rend = float(op.get("progressive_reach_end", Rbase))

        interp_tilt = op.get("tilt_mode") == "interp"
        Ts = float(op.get("tilt_start", 0.0)) if interp_tilt else None
        Te = float(op.get("tilt_end", 0.0)) if interp_tilt else None

        out = []
        for i in range(C):
            row = {
                "z": lerp(Zs, Ze, i),
                "angle": (lerp(As, Ae, i) if prog_a else As),
                "reach": (lerp(Rbase, Rend, i) if prog_r else rv),
                "tilt": (lerp(Ts, Te, i) if interp_tilt else None),
            }
            out.append(row)
        return out

    @staticmethod
    def _pass_previews(op, end_z_fallback):
        """Per-pass {z, angle} for the split dialog (delegates to _pass_series)."""
        return [{"z": r["z"], "angle": r["angle"]}
                for r in ProgramTab._pass_series(op, end_z_fallback)]

    # Keys that legitimately VARY across a split's chunks — everything else is a
    # "structural" field that must match for a merge to be exact.
    _MERGE_VARYING_KEYS = frozenset({
        "count", "start_z", "end_z", "name",
        "pass_angle", "progressive_angle_enabled", "progressive_angle_end",
        "reach", "progressive_reach_enabled", "progressive_reach_end",
        "tilt_start", "tilt_end", "pass_edits",
    })

    # --- per-op endpoint helpers (shared by _merge_ops and _unite_conflicts) -----
    @staticmethod
    def _op_start_angle(o):
        return float(o["pass_angle"]) if o.get("pass_angle") is not None else None

    @staticmethod
    def _op_end_angle(o):
        if o.get("pass_angle") is None:
            return None
        if o.get("progressive_angle_enabled") and int(o.get("count", 1)) > 1:
            return float(o.get("progressive_angle_end", 180.0))
        return float(o["pass_angle"])

    @staticmethod
    def _op_reach_base(o):
        rv = o.get("reach", None)
        try:
            rv = float(rv) if rv not in (None, "") else None
        except (TypeError, ValueError):
            rv = None
        if rv is not None and rv <= 0:
            rv = None
        return rv

    @staticmethod
    def _op_reach_start(o):
        import math
        rv = ProgramTab._op_reach_base(o)
        if rv is not None:
            return rv
        if o.get("progressive_reach_enabled") and int(o.get("count", 1)) > 1 \
                and o.get("pass_angle") is not None:
            return math.hypot(float(o.get("p3_x", 0.0) or 0.0),
                              abs(float(o.get("p3_z", -20.0) or 0.0)))
        return None

    @staticmethod
    def _op_reach_end(o):
        if o.get("progressive_reach_enabled") and int(o.get("count", 1)) > 1 \
                and o.get("pass_angle") is not None:
            return float(o.get("progressive_reach_end", ProgramTab._op_reach_start(o) or 0.0))
        return ProgramTab._op_reach_base(o)

    @staticmethod
    def _merge_ops(ops, end_z_fallback):
        """Unite ops into ONE op — the inverse of ``_split_op`` (#64/#85).

        ``ops`` = the source op dicts in list order. Returns a single op whose Z /
        pass_angle / reach / interp-tilt span the whole range, reproducing a prior
        split EXACTLY (``_merge_is_exact`` verifies) and giving a reasonable linear
        interpolation for genuinely different ops. Endpoints come from the first op's
        start and the last op's end; ``pass_edits`` are remapped chunk-local→global.
        The operator can override any conflicting field afterwards via the resolver
        dialog (see ``_unite_conflicts`` / ``_apply_unite_choices``)."""
        first, last = ops[0], ops[-1]
        merged = copy.deepcopy(first)
        counts = [int(o.get("count", 1)) for o in ops]
        total = sum(counts)
        merged["count"] = total

        merged["start_z"] = float(first.get("start_z", 10.0))
        merged["end_z"] = (float(last["end_z"]) if last.get("end_z") is not None
                           else float(end_z_fallback))

        a0, a1 = ProgramTab._op_start_angle(first), ProgramTab._op_end_angle(last)
        if a0 is not None:
            # Progressive if the endpoints differ, any child fans, or the children
            # carry different angles (i.e. a merge that must interpolate).
            child_angles = [ProgramTab._op_start_angle(o) for o in ops] + \
                           [ProgramTab._op_end_angle(o) for o in ops]
            fan = (total > 1) and (
                (a1 is not None and abs((a1 - a0)) > 1e-9)
                or any(o.get("progressive_angle_enabled") and int(o.get("count", 1)) > 1
                       for o in ops)
                or len({round(v, 6) for v in child_angles if v is not None}) > 1)
            merged["pass_angle"] = a0
            if fan:
                merged["progressive_angle_enabled"] = True
                merged["progressive_angle_end"] = a1 if a1 is not None else a0
            else:
                merged["progressive_angle_enabled"] = False
                merged.pop("progressive_angle_end", None)

        r0, r1 = ProgramTab._op_reach_start(first), ProgramTab._op_reach_end(last)
        if r0 is not None:
            child_r = [v for o in ops
                       for v in (ProgramTab._op_reach_start(o), ProgramTab._op_reach_end(o))
                       if v is not None]
            r_fan = (total > 1) and merged.get("pass_angle") is not None and (
                (r1 is not None and abs(r1 - r0) > 1e-9)
                or any(o.get("progressive_reach_enabled") and int(o.get("count", 1)) > 1
                       for o in ops)
                or len({round(v, 6) for v in child_r}) > 1)
            merged["reach"] = r0
            if r_fan:
                merged["progressive_reach_enabled"] = True
                merged["progressive_reach_end"] = r1 if r1 is not None else r0
            else:
                merged["progressive_reach_enabled"] = False
                merged.pop("progressive_reach_end", None)

        if first.get("tilt_mode") == "interp":
            merged["tilt_start"] = float(first.get("tilt_start", 0.0))
            merged["tilt_end"] = (float(last.get("tilt_end", 0.0))
                                  if last.get("tilt_mode") == "interp"
                                  else float(first.get("tilt_end", 0.0)))

        # Remap chunk-local pass_edits back to global indices (inverse of _split_op).
        merged_pe, off = {}, 0
        for o, c in zip(ops, counts):
            pe = o.get("pass_edits") or {}
            for k, v in pe.items():
                try:
                    ki = int(k)
                except (TypeError, ValueError):
                    continue
                if 0 <= ki < c and isinstance(v, dict) and v:
                    merged_pe[str(ki + off)] = copy.deepcopy(v)
            off += c
        if merged_pe:
            merged["pass_edits"] = merged_pe
        else:
            merged.pop("pass_edits", None)
        return merged

    @staticmethod
    def _merge_is_exact(ops, merged, end_z_fallback):
        """True iff uniting ``ops`` into ``merged`` reproduces every source pass exactly.

        Requires (a) all children share the same non-varying ("structural") fields, and
        (b) the concatenation of the children's per-pass series matches the merged op's
        per-pass series element-wise. False → the UI warns the merge is approximate."""
        def _structural(o):
            return {k: v for k, v in o.items()
                    if k not in ProgramTab._MERGE_VARYING_KEYS}

        ref = _structural(ops[0])
        for o in ops[1:]:
            if _structural(o) != ref:
                return False

        concat = []
        for o in ops:
            concat.extend(ProgramTab._pass_series(o, end_z_fallback))
        mser = ProgramTab._pass_series(merged, end_z_fallback)
        if len(concat) != len(mser):
            return False

        def _close(x, y):
            if x is None or y is None:
                return x is None and y is None
            return abs(float(x) - float(y)) <= 1e-4

        for a, b in zip(concat, mser):
            for key in ("z", "angle", "reach", "tilt"):
                if not _close(a.get(key), b.get(key)):
                    return False
        return True

    @staticmethod
    def _fmt_num(v):
        """Compact human number for the resolver labels (trims trailing zeros)."""
        if isinstance(v, bool):
            return str(v)
        if isinstance(v, (int, float)):
            s = f"{float(v):.3f}".rstrip("0").rstrip(".")
            return "0" if s in ("", "-0") else s
        return "—" if v is None else str(v)

    # Op keys handled explicitly below (or bookkeeping) — excluded from the generic
    # scalar conflict sweep so they don't produce duplicate/confusing rows.
    _UNITE_HANDLED_KEYS = frozenset({
        "count", "name", "pass_edits", "enabled", "type", "tool_id",
        "start_z", "end_z",
        "pass_angle", "progressive_angle_enabled", "progressive_angle_end",
        "reach", "progressive_reach_enabled", "progressive_reach_end",
        "tilt_start", "tilt_end", "tilt_mode",
    })

    def _unite_conflicts(self, children, merged, end_z_fallback):
        """Fields that differ across the ops being united, each with the resolution
        options offered in the resolver dialog. A conflict is
        ``{"key", "label", "options":[{"label","patch"}...]}`` where ``options[0]`` is
        the default (what ``_merge_ops`` already chose, so applying it is a no-op) and
        each ``patch`` is the op-fields to write when that option is picked."""
        F = ProgramTab._fmt_num
        confs = []
        concat = [r for o in children for r in self._pass_series(o, end_z_fallback)]
        mser = self._pass_series(merged, end_z_fallback)

        def _ambiguous(field):
            for a, b in zip(concat, mser):
                x, y = a.get(field), b.get(field)
                if x is None or y is None:
                    if (x is None) != (y is None):
                        return True
                elif abs(float(x) - float(y)) > 1e-4:
                    return True
            return False

        def _avg(field):
            vals = [r[field] for r in concat if r.get(field) is not None]
            return sum(vals) / len(vals) if vals else 0.0

        def _ramp_conf(key, start_field, end_field, a, b, av, ramp_patch, const_patch):
            return {"key": key, "label": self._param_label(key), "options": [
                {"label": t("unite_opt_ramp").format(a=F(a), b=F(b)), "patch": ramp_patch(a, b)},
                {"label": t("unite_opt_first").format(v=F(a)), "patch": const_patch(a)},
                {"label": t("unite_opt_last").format(v=F(b)), "patch": const_patch(b)},
                {"label": t("unite_opt_avg").format(v=F(av)), "patch": const_patch(av)},
            ]}

        # --- pass angle (ramp) ---
        a0 = ProgramTab._op_start_angle(children[0])
        a1 = ProgramTab._op_end_angle(children[-1])
        if a0 is not None and a1 is not None and _ambiguous("angle"):
            confs.append(_ramp_conf(
                "pass_angle", "angle", "angle", a0, a1, _avg("angle"),
                lambda a, b: {"pass_angle": a, "progressive_angle_enabled": True,
                              "progressive_angle_end": b},
                lambda v: {"pass_angle": v, "progressive_angle_enabled": False}))

        # --- reach (ramp) ---
        r0 = ProgramTab._op_reach_start(children[0])
        r1 = ProgramTab._op_reach_end(children[-1])
        if r0 is not None and r1 is not None and _ambiguous("reach"):
            confs.append(_ramp_conf(
                "reach", "reach", "reach", r0, r1, _avg("reach"),
                lambda a, b: {"reach": a, "progressive_reach_enabled": True,
                              "progressive_reach_end": b},
                lambda v: {"reach": v, "progressive_reach_enabled": False}))

        # --- interp tilt (ramp) ---
        if children[0].get("tilt_mode") == "interp" and _ambiguous("tilt"):
            t0 = float(children[0].get("tilt_start", 0.0))
            t1 = (float(children[-1].get("tilt_end", 0.0))
                  if children[-1].get("tilt_mode") == "interp" else t0)
            confs.append(_ramp_conf(
                "tilt_start", "tilt", "tilt", t0, t1, _avg("tilt"),
                lambda a, b: {"tilt_start": a, "tilt_end": b},
                lambda v: {"tilt_start": v, "tilt_end": v}))

        # --- Z span: the merged op runs from the first pick's start to the last pick's
        #     end. That is right for forward selections (even when passes redistribute),
        #     so only offer a Z choice when the picks are OUT OF Z ORDER — i.e. the
        #     list-order span isn't the natural min→max envelope. Then Min/Max let the
        #     operator recover the true extent. ---
        starts = [float(o.get("start_z", 10.0)) for o in children]
        ends = [float(o["end_z"]) if o.get("end_z") is not None else float(end_z_fallback)
                for o in children]
        if abs(starts[0] - min(starts)) > 1e-6 or abs(ends[-1] - max(ends)) > 1e-6:

            def _span_conf(key, ordered):
                seen, opts = set(), []
                for lbl, v in ordered:
                    rk = round(v, 6)
                    if rk in seen:
                        continue
                    seen.add(rk)
                    opts.append({"label": lbl, "patch": {key: v}})
                return {"key": key, "label": self._param_label(key), "options": opts}

            confs.append(_span_conf("start_z", [
                (t("unite_opt_first").format(v=F(starts[0])), starts[0]),
                (t("unite_opt_last").format(v=F(starts[-1])), starts[-1]),
                (t("unite_opt_min").format(v=F(min(starts))), min(starts)),
                (t("unite_opt_max").format(v=F(max(starts))), max(starts))]))
            confs.append(_span_conf("end_z", [
                (t("unite_opt_last").format(v=F(ends[-1])), ends[-1]),
                (t("unite_opt_first").format(v=F(ends[0])), ends[0]),
                (t("unite_opt_min").format(v=F(min(ends))), min(ends)),
                (t("unite_opt_max").format(v=F(max(ends))), max(ends))]))

        # --- every other differing op parameter (clearance, rotation, …) ---
        def _same(x, y):
            if isinstance(x, (int, float)) and isinstance(y, (int, float)) \
                    and not isinstance(x, bool) and not isinstance(y, bool):
                return abs(float(x) - float(y)) <= 1e-9
            return x == y

        seen_keys = []
        for o in children:
            for k in o.keys():
                if k not in ProgramTab._UNITE_HANDLED_KEYS and k not in seen_keys:
                    seen_keys.append(k)
        for k in seen_keys:
            vals = [o.get(k) for o in children]
            if all(_same(v, vals[0]) for v in vals):
                continue
            v0, vl = vals[0], vals[-1]
            opts = [{"label": t("unite_opt_first").format(v=F(v0)), "patch": {k: v0}},
                    {"label": t("unite_opt_last").format(v=F(vl)), "patch": {k: vl}}]
            nums = [float(v) for v in vals
                    if isinstance(v, (int, float)) and not isinstance(v, bool)]
            if len(nums) == len(vals):
                av = sum(nums) / len(nums)
                opts.append({"label": t("unite_opt_avg").format(v=F(av)), "patch": {k: av}})
            confs.append({"key": k, "label": self._param_label(k), "options": opts})

        return confs

    @staticmethod
    def _apply_unite_choices(merged, conflicts, choices):
        """Return a copy of the default merged op with the operator's resolver choices
        applied. ``choices`` = {conflict_key: chosen option index}; missing/out-of-range
        keys fall back to the default option (index 0)."""
        final = copy.deepcopy(merged)
        for c in conflicts:
            idx = choices.get(c["key"], 0)
            if not (0 <= idx < len(c["options"])):
                idx = 0
            final.update(c["options"][idx]["patch"])
        return final

    def refresh_follow_info(self):
        """Fill the follow-blank read-outs of the open editor from the engine's
        record of the LAST calculation: the blank radius it used and the reach
        follow-blank gave each pass. Says so when there is no record yet, when
        the blank radius changed since, and which passes fell back to the
        normal reach (blank used up / below the reach_follow_min floor)."""
        lbl = getattr(self, "_lbl_follow_info", None)
        pair = getattr(self, "_follow_reach_var", None)
        try:
            if lbl is None or pair is None or not lbl.winfo_exists():
                return
        except tk.TclError:
            return
        idx, reach_var = pair
        rec = (getattr(self.app.path_gen, "last_op_follow", {}) or {}).get(idx)
        ops = self.app.params.get("operations", []) or []
        if 0 <= idx < len(ops) and not ops[idx].get("enabled", True):
            # Switched-off rows are never calculated — "press Calculate" would
            # send the operator after something that cannot happen.
            reach_var.set(t("lbl_reach_auto_off"))
            lbl.config(text=t("follow_info_off"), fg="#777")
            return
        if not rec:
            reach_var.set(t("lbl_reach_auto_pending"))
            lbl.config(text=t("follow_info_none"), fg="#777")
            return
        used = [r["reach"] for r in rec]
        reach_var.set(f"oto {used[0]:.1f} → {used[-1]:.1f} mm")
        blank = rec[0]["blank"]
        src = getattr(self.app, "calc_blank_used", None)
        src_txt = {"manual": t("sheet_src_manual"),
                   "suggested": t("sheet_src_suggested")}.get(src[0] if src else "", "")
        lines = [t("follow_info_blank").format(v=blank, src=src_txt)]
        got = [(n + 1, r["follow"]) for n, r in enumerate(rec) if r["follow"] is not None]
        fell = [n + 1 for n, r in enumerate(rec) if r["follow_on"] and r["follow"] is None]
        if got:
            lines.append(t("follow_info_reach").format(
                a=got[0][1], b=got[-1][1], n=len(got)))
        color = "#2e7d32"
        if fell:
            lines.append(t("follow_info_fell").format(
                rows=", ".join(str(n) for n in fell)))
            color = "#c06000"
        now = float(self.app.params.get("blank_radius", 0.0) or 0.0)
        if abs(now - blank) > 1e-6:
            lines.append(t("follow_info_stale").format(v=now))
            color = "#c06000"
        lbl.config(text="\n".join(lines), fg=color)

    def _blank_reach_values(self, op):
        """Flange-model reach for an op → (r_start, r_end, fanned), or None if not
        computable (wrong type / no blank / fully consumed). Shared by the manual Reach⟲
        button and the auto 'reach follows blank' refresh (#61 option B)."""
        if op.get("type") in _NO_PASS_OP_TYPES:
            return None
        R = float(self.app.params.get("blank_radius", 0.0) or 0.0)
        if R <= 0:
            return None
        from process_planner import estimate_flange_reach
        mgr = self.app.mandrel_mgr
        top_z = float(mgr.props.get("top_z", op.get("end_z") or 0.0))
        start_z = float(op.get("start_z", 10.0))
        end_z = float(op["end_z"]) if op.get("end_z") is not None else top_z
        r_start = estimate_flange_reach(mgr, R, start_z)
        r_end = estimate_flange_reach(mgr, R, end_z)
        if r_start <= 0 and r_end <= 0:
            return None
        # Optional operator modifier: scale the blank-derived reach by a factor (default 1.0
        # = kiss the exact flange edge; 0.9 = 90% of it, stop short; 1.1 = 10% past). Applied
        # to both base and top of the fan.
        _fac = op.get("reach_blank_factor", 1.0)
        try:
            factor = float(_fac) if _fac not in (None, "") else 1.0
        except (TypeError, ValueError):
            factor = 1.0
        r_start = max(r_start * factor, 0.0)
        r_end = max(r_end * factor, 0.0)
        fanned = int(op.get("count", 1)) > 1 and op.get("pass_angle") is not None
        return (round(r_start, 2), round(r_end, 2), fanned)

    def _apply_blank_reach(self, op, vals):
        """Write flange-model reach into an op: reach (base flange) + progressive-reach
        fan end (top flange) when the op is a progressive-angle multi-pass op."""
        r_start, r_end, fanned = vals
        op["reach"] = r_start
        if fanned:
            op["progressive_reach_enabled"] = True
            op["progressive_reach_end"] = r_end

    # (_refresh_auto_reach removed 2026-07-07: follow-blank reach is computed
    #  INSIDE the engine per pass — see path_generator.calculate_paths. The op
    #  dict is never auto-rewritten; _blank_reach_values below remains for the
    #  one-shot fill button and the editor's "oto a→b" read-out.)

    def compute_reach_from_blank(self):
        """Opt-in (#61 step 4): estimate the selected op's reach from the remaining blank
        flange and FILL the reach field(s) — never silent. Uses the area-equivalence flange
        model (radial overhang from the clamped base). For a progressive-angle multi-pass op
        it also fans progressive_reach_end (bigger flange at the base → smaller near the top).
        The value is a starting estimate: the operator reviews it before running."""
        sel = self.tree_ops.selection()
        if not sel:
            messagebox.showinfo(t("msg_reach_title"), t("msg_reach_noselect"))
            return
        try:
            idx = int(sel[0])
        except (ValueError, IndexError):
            return
        ops = self.app.params.get("operations", [])
        if idx >= len(ops):
            return
        op = ops[idx]
        if op.get("type") in _NO_PASS_OP_TYPES:
            messagebox.showinfo(t("msg_reach_title"), t("msg_reach_badtype"))
            return
        if self._refuse_if_locked([idx], t("msg_reach_title")):
            return
        R = float(self.app.params.get("blank_radius", 0.0) or 0.0)
        if R <= 0:
            messagebox.showinfo(t("msg_reach_title"), t("msg_reach_noblank"))
            return
        # Guard against a DIAMETER typed into the (radius) Sheet Radius field — the classic
        # mistake that doubles the blank and roughly triples the estimated reach. Warn if the
        # blank radius exceeds 2.5× the mandrel base radius; still allow (operator judgement).
        base_r = float(self.app.mandrel_mgr.props.get("br", 0.0) or 0.0)
        if base_r > 1.0 and R > base_r * 2.5:
            if not messagebox.askyesno(t("msg_reach_title"),
                                       t("msg_reach_diam").format(r=R, b=base_r)):
                return
        vals = self._blank_reach_values(op)
        if not vals:
            messagebox.showinfo(t("msg_reach_title"), t("msg_reach_zero"))
            return
        self._push_undo(t("btn_compute_reach"))
        # #68 A3: report honestly when the fill flips the fan checkbox ON.
        _newly_fanned = vals[2] and not op.get("progressive_reach_enabled", False)
        self._apply_blank_reach(op, vals)
        r_start, r_end, fanned = vals

        self.refresh_ops_tree()
        self.tree_ops.selection_set(str(idx))
        self.on_op_select(None, _flush=False)
        self._start_async_calc()
        if fanned:
            _msg = t("msg_reach_done_fan").format(rs=round(r_start, 2),
                                                  re=round(r_end, 2))
            if _newly_fanned:
                _msg += "\n\n" + t("msg_reach_fan_note")
            messagebox.showinfo(t("msg_reach_title"), _msg)
        else:
            messagebox.showinfo(t("msg_reach_title"),
                                t("msg_reach_done").format(r=round(r_start, 2)))

    def compute_angle_from_surface(self):
        """Opt-in (#61): estimate the selected op's progressive-angle fan END from the
        mandrel surface and FILL it — never silent. The exit that lays material along the
        wall points along the surface tangent at the op's end Z; converting that to the
        pass-angle frame gives the fan-end angle (cylinder → 180°, cone → the wall slope).
        The value is a starting estimate: the operator confirms the forming direction and
        reviews it before running."""
        sel = self.tree_ops.selection()
        if not sel:
            messagebox.showinfo(t("msg_angle_title"), t("msg_reach_noselect"))
            return
        try:
            idx = int(sel[0])
        except (ValueError, IndexError):
            return
        ops = self.app.params.get("operations", [])
        if idx >= len(ops):
            return
        op = ops[idx]
        if op.get("type") in _NO_PASS_OP_TYPES:
            messagebox.showinfo(t("msg_angle_title"), t("msg_reach_badtype"))
            return
        if self._refuse_if_locked([idx], t("msg_angle_title")):
            return
        if op.get("pass_angle") in (None, ""):
            messagebox.showinfo(t("msg_angle_title"), t("msg_angle_nopassangle"))
            return

        from process_planner import estimate_surface_angle
        mgr = self.app.mandrel_mgr
        start_z = float(op.get("start_z", 0.0))
        end_z = float(op["end_z"]) if op.get("end_z") is not None else start_z
        forming_up = end_z >= start_z  # tangent points the way the passes travel in Z
        theta_end = estimate_surface_angle(mgr, end_z, forming_up)  # deg from +X

        # Approach direction θ_A (same convention as the path engine): linear approach is a
        # pure -Z entry (-90°); a spline entry follows the P1 offset direction.
        shape = op.get("pass_shape", "spline")
        if shape in ("linear_approach", "linear_full"):
            theta_a = -90.0
        else:
            px, pz = abs(float(op.get("p1_x", 0.0))), abs(float(op.get("p1_z", 0.0)))
            theta_a = math.degrees(math.atan2(-pz, px)) if px > 0.001 else -90.0

        ang_end = round(theta_end - theta_a, 1)
        self._push_undo(t("btn_compute_angle"))
        # #68 A3: report honestly when the fill flips the fan checkbox ON.
        _newly_fanned = (int(op.get("count", 1)) > 1
                         and not op.get("progressive_angle_enabled", False))
        op["progressive_angle_end"] = ang_end
        if int(op.get("count", 1)) > 1:
            op["progressive_angle_enabled"] = True  # fan only takes effect with >1 pass

        self.refresh_ops_tree()
        self.tree_ops.selection_set(str(idx))
        self.on_op_select(None, _flush=False)
        self._start_async_calc()
        _msg = t("msg_angle_done").format(a=ang_end,
                                          s=round(theta_end, 1),
                                          p=round(theta_a, 1))
        if _newly_fanned:
            _msg += "\n\n" + t("msg_angle_fan_note")
        messagebox.showinfo(t("msg_angle_title"), _msg)

    def open_pass_table(self):
        """Per-pass table popup (#80/#79): effective angle/reach/endpoint per
        pass, warnings, staged pin edits. Read-only until [Uygula]."""
        sel = self.tree_ops.selection()
        if not sel:
            messagebox.showinfo(t("pt_title_short"), t("msg_reach_noselect"))
            return
        try:
            idx = int(sel[0])
        except (ValueError, IndexError):
            return
        ops = self.app.params.get("operations", [])
        if idx >= len(ops):
            return
        if ops[idx].get("type") in _NO_PASS_OP_TYPES:
            messagebox.showinfo(t("pt_title_short"), t("msg_reach_badtype"))
            return
        # A locked row opens VIEW-ONLY (PassTableDialog._locked): reading a
        # value is allowed, writing — including the #106 pin lift — is not.
        from ui.dialogs.pass_table import PassTableDialog
        # Tracked so edits to the operation behind it keep the table in step
        # (_refresh_open_pass_table). The dialog clears this on destroy.
        self._qb_sync()
        self._open_pass_table = PassTableDialog(self.ui_root, self.app, self, idx)
        self._qb_absorb()            # the #106 pin lift is not an operator edit

    def open_pass_compare(self):
        """#104: compare any two passes side by side.

        Deliberately NOT gated on the tree selection the way Passes ▦ is: the
        two passes may live in different operations, so the window carries its
        own pickers. A single selected op only seeds side A — the operator is
        usually looking at one pass and wondering what the other one does
        differently.
        """
        ops = self.app.params.get("operations", [])
        if not ops:
            messagebox.showinfo(t("pc_title"), t("pc_no_ops"))
            return
        seed_a = seed_b = None
        sel = self.tree_ops.selection()
        if sel:
            try:
                idx = int(sel[0])
                if 0 <= idx < len(ops):
                    seed_a = (idx, 0)
                    # Second pass of the same op if it has one, else the next op —
                    # either way the window opens on a real comparison rather than
                    # an op against itself.
                    import pass_compare as _pc
                    if _pc.pass_count(ops[idx]) > 1:
                        seed_b = (idx, 1)
                    elif idx + 1 < len(ops):
                        seed_b = (idx + 1, 0)
            except (ValueError, IndexError):
                seed_a = seed_b = None
        from ui.dialogs.pass_compare_dialog import PassCompareDialog
        PassCompareDialog(self.ui_root, self.app, self, seed_a, seed_b)

    def open_split_op(self):
        """Split the selected multi-pass op into contiguous chunk-ops (#64). Opens the
        visual divider dialog; on confirm replaces the op in-place with the chunks (which
        reproduce it exactly). The chunks are ordinary ops — reorder them (Move Up/Down /
        drag) to interleave reverse passes between."""
        sel = self.tree_ops.selection()
        if not sel:
            messagebox.showinfo(t("msg_split_title"), t("msg_split_noselect"))
            return
        try:
            idx = int(sel[0])
        except (ValueError, IndexError):
            return
        ops = self.app.params.get("operations", [])
        if idx >= len(ops):
            return
        op = ops[idx]
        if op.get("type") in _NO_PASS_OP_TYPES:
            messagebox.showinfo(t("msg_split_title"), t("msg_split_badtype"))
            return
        if self._refuse_if_locked([idx], t("msg_split_title")):
            return
        if int(op.get("count", 1)) < 2:
            messagebox.showinfo(t("msg_split_title"), t("msg_split_toosmall"))
            return

        top_z = float(self.app.mandrel_mgr.props.get("top_z", op.get("end_z") or 0.0))
        from ui.dialogs.split_op_dialog import SplitOpDialog
        top = self.frame.winfo_toplevel()
        dlg = SplitOpDialog(top, int(op.get("count", 1)), self._pass_previews(op, top_z))
        top.wait_window(dlg)
        sizes = dlg.result
        if not sizes or len(sizes) < 2:
            return  # cancelled or no divider set

        chunks = self._split_op(op, sizes, top_z)
        self._push_undo(t("btn_split"))
        self._clear_batch_checks()  # #67: indices shift after the split
        # Discard stale property-editor state before mutating operations (see del_op / #56).
        self._active_entry_savers = []
        self._active_op_idx = None
        for w in self.f_prop_editor.winfo_children():
            w.destroy()
        ops[idx:idx + 1] = chunks
        self.refresh_ops_tree()
        self.tree_ops.selection_set(str(idx))
        self.on_op_select(None, _flush=False)
        self._start_async_calc()
        try:
            self.ui_root.lbl_info.config(text=t("msg_split_done").format(n=len(chunks)), fg="#ddd")
        except Exception:
            pass

    def _unite_targets(self):
        """Selected op indices for Unite: the tree selection, sorted & de-duped.
        Returns [] unless at least two are in range. They need NOT be adjacent — any
        operations sitting between the picks are kept and slide after the united op."""
        raw = []
        for item in self.tree_ops.selection():
            try:
                raw.append(int(item))
            except ValueError:
                pass
        n = len(self.app.params.get("operations", []))
        raw = sorted({i for i in raw if 0 <= i < n})
        return raw if len(raw) >= 2 else []

    def unite_ops(self):
        """Unite the selected ops into one (#85) — the inverse of Split. Re-joins chunks
        from a prior split EXACTLY; genuinely different ops are still merged (linear
        interpolation) after a warning. Picks need not be adjacent: any operations between
        them are preserved and moved to AFTER the united op (also warned). Only same-type,
        same-tool, non-cutting/bending ops may be united. The merged op takes the first
        pick's slot (in list order)."""
        targets = self._unite_targets()
        if not targets:
            messagebox.showinfo(t("msg_unite_title"), t("msg_unite_badsel"))
            return
        if self._refuse_if_locked(targets, t("msg_unite_title")):
            return
        ops = self.app.params.get("operations", [])
        children = [ops[i] for i in targets]
        types = {o.get("type", "roughing") for o in children}
        tools = {o.get("tool_id") for o in children}
        if (types & set(_NO_PASS_OP_TYPES)) or len(types) > 1 or len(tools) > 1:
            messagebox.showinfo(t("msg_unite_title"), t("msg_unite_incompat"))
            return

        top_z = float(self.app.mandrel_mgr.props.get("top_z", children[-1].get("end_z") or 0.0))
        merged = self._merge_ops(children, top_z)

        between = (targets[-1] - targets[0] + 1) - len(targets)  # unselected ops in the span
        exact = self._merge_is_exact(children, merged, top_z)
        if exact and between == 0:
            final = merged  # clean re-join of split chunks — apply silently
        else:
            # Conflicts and/or a relocation: let the operator resolve each field.
            conflicts = self._unite_conflicts(children, merged, top_z)
            from ui.dialogs.unite_resolve_dialog import UniteResolveDialog
            top = self.frame.winfo_toplevel()
            dlg = UniteResolveDialog(top, conflicts, between,
                                     (merged.get("start_z"), merged.get("end_z")),
                                     approx=not exact)
            top.wait_window(dlg)
            if dlg.result is None:
                return  # cancelled
            final = self._apply_unite_choices(merged, conflicts, dlg.result)

        self._push_undo(t("btn_unite"))
        self._clear_batch_checks()  # indices shift after the merge
        # Discard stale property-editor state before mutating operations (see split / #56).
        self._active_entry_savers = []
        self._active_op_idx = None
        for w in self.f_prop_editor.winfo_children():
            w.destroy()
        # Drop the picked ops and drop the merged op into the first pick's slot; every op
        # before that slot is unselected, so the slot index is simply targets[0].
        target_set = set(targets)
        remaining = [op for i, op in enumerate(ops) if i not in target_set]
        remaining.insert(targets[0], final)
        ops[:] = remaining
        self.refresh_ops_tree()
        self.tree_ops.selection_set(str(targets[0]))
        self.on_op_select(None, _flush=False)
        self._start_async_calc()
        try:
            self.ui_root.lbl_info.config(
                text=t("msg_unite_done").format(n=len(targets)), fg="#ddd")
        except Exception:
            pass

    @staticmethod
    def _continue_fill_values(prev, prev_end_z, prev_reach):
        """Pure computation for continue_from_previous (#61 step 2): the fields to copy
        into the next op from the previous op's LAST-pass end-state. `prev_end_z` /
        `prev_reach` are the path generator's computed values (or None → param fallback).
        Returns a dict; tool is deliberately excluded."""
        out = {}
        end_z = prev_end_z if prev_end_z is not None else prev.get("end_z", prev.get("start_z"))
        if end_z is not None:
            out["start_z"] = round(float(end_z), 3)
        # exit angle / direction of the previous op's last pass
        if prev.get("pass_angle") is not None:
            if prev.get("progressive_angle_enabled") and int(prev.get("count", 1)) > 1:
                out["pass_angle"] = float(prev.get("progressive_angle_end", 180.0))
            else:
                out["pass_angle"] = float(prev.get("pass_angle"))
        else:
            # raw mode: copy the exit direction (p3_x/p3_z ratio) so the angle matches
            if prev.get("p3_x") is not None:
                out["p3_x"] = prev.get("p3_x")
            if prev.get("p3_z") is not None:
                out["p3_z"] = prev.get("p3_z")
        reach = prev_reach if prev_reach is not None else prev.get("reach")
        if reach is not None:
            out["reach"] = round(float(reach), 3)
        if prev.get("clearance") is not None:
            out["clearance"] = prev.get("clearance")
        return out

    def continue_from_previous(self):
        """One-shot: fill the selected op's start-state from the op ABOVE it (#61 step 2).

        Copies the previous op's LAST forming pass end-state into the selected op so the
        new op begins where the previous one finished — Start Z (where it ended), the exit
        angle/direction (pass angle incl. progressive fan end, or the raw p3_x/p3_z ratio),
        the reach, and clearance. Then the op is INDEPENDENT (edit freely, e.g. flip
        Direction to Reverse). Prefers the path generator's computed end-state
        (last_op_end_z / last_op_reach — needs a prior calculation); falls back to the
        previous op's parameters when paths were not calculated yet. Tool is NOT copied.
        """
        sel = self.tree_ops.selection()
        if not sel:
            messagebox.showinfo(t("msg_continue_title"), t("msg_continue_noselect"))
            return
        try:
            idx = int(sel[0])
        except (ValueError, IndexError):
            return
        ops = self.app.params.get("operations", [])
        if idx <= 0 or idx >= len(ops):
            messagebox.showinfo(t("msg_continue_title"), t("msg_continue_nofirst"))
            return
        if self._refuse_if_locked([idx], t("msg_continue_title")):
            return
        prev, cur = ops[idx - 1], ops[idx]
        # #100 D12: a pass that ends at a waypoint has no P3, so "where the
        # previous op ended" is not the reach/angle end-state this fills from.
        # Refuse rather than invent an end-state other features would then
        # quietly consume.
        if _has_exit_waypoints(prev):
            messagebox.showinfo(t("msg_continue_title"), t("msg_continue_waypoints"))
            return
        pg = self.app.path_gen
        self._push_undo(t("btn_continue_prev"))
        cur.update(self._continue_fill_values(
            prev,
            getattr(pg, "last_op_end_z", {}).get(idx - 1),
            getattr(pg, "last_op_reach", {}).get(idx - 1)))

        self.refresh_ops_tree()
        self.tree_ops.selection_set(str(idx))
        self.on_op_select(None, _flush=False)
        self._start_async_calc()
        try:
            self.ui_root.lbl_info.config(
                text=t("msg_continue_done").format(idx=idx + 1, prev=idx), fg="#ddd")
        except Exception:
            pass

    def add_op(self, mode, factory=False):
        if "operations" not in self.app.params:
            self.app.params["operations"] = []
        self._push_undo(t("btn_add_op"))

        # Load from saved preset if available. factory=True bypasses the
        # preset on purpose — escape hatch when the saved preset itself has
        # been experimented into a corner (user request 2026-07-08).
        preset = None if factory else self.app.params.get("op_presets", {}).get(mode)
        if preset:
            new_op = dict(preset)
            new_op["type"] = mode
            new_op["enabled"] = True
            self.app.params["operations"].append(new_op)
            self.refresh_ops_tree()
            return

        self.app.params["operations"].append(self._factory_op(mode))
        self.refresh_ops_tree()

    def _factory_op(self, mode):
        """Clean factory-default op dict for ``mode`` — NEVER reads op_presets.
        Single source for '+ Ekle ▾ (fabrika temiz)' and 'Fabrika sıfırla'."""
        if mode == "point":
            # A fresh Point sits AT the machine's Program Start, so adding one is
            # a no-op move rather than a surprise dive at the part. The operator
            # types where they actually want to go.
            _ops = self.app.params.get("operations") or []
            return {
                "type": mode, "enabled": True, "count": 1,
                "tool_id": _ops[-1].get("tool_id", "T0101") if _ops else "T0101",
                "r_tool": 0.0,
                "point_mode": "absolute",
                "point_x": float(self.app.params.get("home_x", 300.0)),
                "point_z": float(self.app.params.get("home_z", 150.0)),
                "point_standoff": 0.0, "point_dx": 0.0, "point_dz": 0.0,
                "point_motion": "synchronized",
                "point_rapid": True,
                "feed": 300.0, "feed_mode": "mm_min",
                "speed": 300.0, "speed_mode": "RPM",
            }

        if mode in ("cutting", "bending"):
            # Cutting/bending: single radial plunge at mandrel end
            def_tool_id = "T0303"
            for tl in self.ui_root.tool_library:
                if tl["id"] == def_tool_id:
                    break
            else:
                # Fall back to first tool in library if T0303 not found
                if self.ui_root.tool_library:
                    def_tool_id = self.ui_root.tool_library[0].get("id", "T0303")

            return {
                "type": mode, "enabled": True, "count": 1,
                "tool_id": def_tool_id,
                "r_tool": 0.0,
                # Explicit start → end feed line; retract no longer sets the stroke.
                "plunge_start_x": 100.0, "plunge_start_z": 0.0,
                "plunge_end_x": 50.0,    "plunge_end_z": 0.0,
                "retract_x": 50.0, "retract_z": 50.0,   # #90 per-op retract
                "feed": 50.0, "feed_mode": "mm_min",
                "speed": 300.0, "speed_mode": "RPM",
            }

        # Inherit rotation from last op
        def_rot = 10.0
        if self.app.params["operations"]:
             def_rot = self.app.params["operations"][-1].get("rot", 10.0)

        # Choose default tool based on mode
        if mode == "roughing":
            def_tool_id = "T0101"
        else:
            def_tool_id = "T0202"

        # Look up tool radius from library — prefer calibrated r_tool, fall back to geometry radius
        def_r_tool = 25.0  # fallback default
        for tl in self.ui_root.tool_library:
            if tl["id"] == def_tool_id:
                # Explicit-None: a calibrated r_tool of 0.0 is valid and must not
                # fall through to the disc radius (matches sync_operation_r_tools).
                _rt = tl.get("r_tool")
                def_r_tool = _rt if _rt is not None else tl.get("radius", 25.0)
                break

        # If not found by default ID, try to use first available tool of matching type
        if def_r_tool == 25.0 and self.ui_root.tool_library:
            first_tool = self.ui_root.tool_library[0]
            def_tool_id = first_tool.get("id", def_tool_id)
            _rt = first_tool.get("r_tool")
            def_r_tool = _rt if _rt is not None else first_tool.get("radius", 25.0)

        return {
            "type": mode, "enabled": True, "count": 1,
            "tool_id": def_tool_id,
            "r_tool": def_r_tool,
            "p1_x": 40.0, "p1_z": 50.0, "p3_z": -20.0,
            "start_z": 0.0, "end_z": 200.0,
            "step": 1.0,
            "clearance": 0.0,
            "rot": def_rot,
            "retract_x": 50.0, "retract_z": 50.0,   # #90 per-op retract
            "feed": 100.0, "speed": 500.0,
            "pass_shape": "spline",
        }

    def reset_op_to_factory(self):
        """Escape hatch (user 2026-07-08): replace the selected op's parameters
        with clean factory defaults — ignores op_presets, drops pins, follow
        mode, fans, everything. Keeps type, name and enabled state. Undoable
        (Ctrl+Z restores the old parameters)."""
        sel = self.tree_ops.selection()
        if not sel:
            return
        idx = int(sel[0])
        ops = self.app.params.get("operations", [])
        if idx >= len(ops):
            return
        old = ops[idx]
        if self._refuse_if_locked([idx], t("ctx_reset_factory")):
            return
        if not messagebox.askyesno(t("ctx_reset_factory"),
                                   t("msg_reset_factory_confirm")):
            return
        self._push_undo(t("ctx_reset_factory"))
        # Same stale-saver hazard as del_op: the editor widgets still hold the
        # OLD op's values and would clobber the fresh dict on the next flush.
        self._active_entry_savers = []
        self._active_op_idx = None
        for w in self.f_prop_editor.winfo_children():
            w.destroy()
        new_op = self._factory_op(old.get("type", "roughing"))
        new_op["enabled"] = old.get("enabled", True)
        if old.get("name"):
            new_op["name"] = old["name"]
        ops[idx] = new_op
        self.refresh_ops_tree()
        self.tree_ops.selection_set(str(idx))
        self.on_op_select(None, _flush=False)
        self._schedule_auto_calc()

    def del_op(self):
        # Unified target rule (#67): ☑ ticks if any, otherwise the highlighted
        # selection — so multi-select delete removes every targeted op.
        targets = self._batch_targets()
        if not targets:
            return
        if len(targets) >= 2:
            from tkinter import messagebox
            if not messagebox.askyesno(
                    t("btn_del_op"),
                    t("msg_confirm_del_multi").format(n=len(targets)),
                    parent=self.frame.winfo_toplevel()):
                return
        first = targets[0]
        self._push_undo(t("btn_del_op"))
        self._clear_batch_checks()  # #67: indices shift after the removal
        # Discard the current property-editor state BEFORE removing the ops.
        # The entry-savers are bound to positional indices and still hold the
        # deleted op's widget values; if left in place, the next
        # _flush_entries() would write them into whichever op now occupies
        # that index (deleting the first set would clobber the second with
        # the first's values). Destroying the widgets also kills their own
        # FocusOut/Return bindings, which reference the stale index too.
        self._active_entry_savers = []
        self._active_op_idx = None
        for w in self.f_prop_editor.winfo_children():
            w.destroy()

        ops = self.app.params["operations"]
        for idx in sorted(targets, reverse=True):  # high→low keeps indices valid
            if 0 <= idx < len(ops):
                ops.pop(idx)
        self.refresh_ops_tree()

        # Rebuild the editor for whatever op now sits at (or before) the first
        # removed index.
        ops = self.app.params.get("operations", [])
        if ops:
            new_sel = min(first, len(ops) - 1)
            self.tree_ops.selection_set(str(new_sel))
            self.on_op_select(None, _flush=False)

    def move_op(self, d):
        # Unified target rule (#67): ☑ ticks if any, otherwise the highlighted
        # selection. The whole target set moves together as one block (even if
        # it started non-contiguous — it collapses into a contiguous block).
        targets = self._batch_targets()
        if not targets:
            return
        n, k = len(self.app.params.get("operations", [])), len(targets)
        if d < 0:
            new_start = max(0, targets[0] - 1)
        else:
            new_start = min(n - k, targets[0] + 1)
        self._reorder_to(targets, new_start)

    def _reorder_to(self, targets, new_start):
        """Move the ``targets`` ops (current indices) so the block starts at
        ``new_start`` in the remaining-op index space (0..n-k) — i.e. the index
        the block occupies once the moved ops are pulled out. Shared by the ▲▼
        buttons/menu (move_op), drag & drop, and "Move to #…". Handles the flush,
        undo push, batch-tick carry-over and reselection. No-op (returns False)
        if the block would not actually move."""
        targets = sorted(targets)
        if not targets:
            return False
        # Commit pending edits for the anchor op first (savers are still bound
        # to its current index), then discard them so the reselect below can't
        # write stale widget values into whichever op swaps into that index.
        self._flush_entries()
        ops = self.app.params.get("operations", [])
        n, k = len(ops), len(targets)
        new_start = max(0, min(new_start, n - k))
        tset = set(targets)
        remaining = [op for i, op in enumerate(ops) if i not in tset]
        sel_ops = [ops[i] for i in targets]
        new_ops = remaining[:new_start] + sel_ops + remaining[new_start:]
        # No-op guard: block already sits exactly where requested.
        if [id(o) for o in new_ops] == [id(o) for o in ops]:
            return False

        self._push_undo(t("act_move_op"))
        from_checks = bool(self._batch_checked)
        self._clear_batch_checks()  # indices shift with the reorder
        self._active_entry_savers = []
        self._active_op_idx = None
        self.app.params["operations"] = new_ops
        self.refresh_ops_tree()

        new_positions = list(range(new_start, new_start + k))
        # If the move was driven by ☑ ticks, keep them on the moved rows.
        if from_checks:
            self._batch_checked = set(new_positions)
            self._redraw_sel_cells()
            self._update_batch_button()
        self.tree_ops.selection_set(*[str(p) for p in new_positions])
        self.on_op_select(None, _flush=False)
        return True

    def move_op_to_position(self):
        """"Move to #…" (right-click menu): ask for a 1-based target line and move
        the current target block so its first row lands there. Keyboard-friendly
        alternative to dragging; shares the same _reorder_to core."""
        targets = self._batch_targets()
        if not targets:
            return
        n = len(self.app.params.get("operations", []))
        ans = simpledialog.askinteger(
            t("dlg_move_to_title"),
            t("dlg_move_to_prompt").format(n=n),
            initialvalue=targets[0] + 1, minvalue=1, maxvalue=n,
            parent=self.frame.winfo_toplevel())
        if ans is None:
            return
        # The block's first row ends up at index new_start in the rebuilt list,
        # so the requested 1-based line maps straight to new_start = ans - 1
        # (_reorder_to clamps it into range).
        self._reorder_to(targets, ans - 1)

    # ── Drag & drop reorder ────────────────────────────────────────────────
    def _drag_reset_state(self):
        self._drag_start_idx = None      # row grabbed on press (int) or None
        self._drag_press_y = 0           # y at press, for the motion threshold
        self._drag_pre_targets = None    # multi-row block captured at press
        self._drag_targets = None        # op block being dragged (list of idx)
        self._dragging = False           # True once past the motion threshold
        self._drag_last_y = 0            # last cursor y (for wheel re-anchor)
        self._drop_pos = None            # display insert index (0..n)
        # Old indicator frame belongs to the previous tree (rebuild destroyed it).
        self._drop_line = None

    def _on_drag_press(self, event):
        """Record a potential drag start. Runs before Tk collapses the selection,
        so the current target set is captured for multi-row drags. Never starts a
        drag by itself and never returns 'break' — a plain click still selects."""
        self._dragging = False
        self._drag_start_idx = None
        if self.tree_ops.identify_region(event.x, event.y) != "cell":
            return None
        if self.tree_ops.identify_column(event.x) == "#1":  # ☑ cell → tick, not drag
            return None
        row = self.tree_ops.identify_row(event.y)
        if not row:
            return None
        try:
            self._drag_start_idx = int(row)
        except ValueError:
            self._drag_start_idx = None
            return None
        self._drag_press_y = event.y
        # Capture the pre-collapse target set: if the grabbed row is part of a
        # multi-row batch/selection, the whole block travels together.
        pre = self._batch_targets()
        self._drag_pre_targets = pre if self._drag_start_idx in pre and len(pre) > 1 else None
        return None

    def _on_drag_motion(self, event):
        if self._drag_start_idx is None:
            return None
        if not self._dragging:
            if abs(event.y - self._drag_press_y) < 6:   # small threshold: real drag only
                return None
            self._dragging = True
            self._drag_targets = list(self._drag_pre_targets) if self._drag_pre_targets \
                else [self._drag_start_idx]
            self.tree_ops.config(cursor="hand2")
        self._drag_last_y = event.y
        self._update_drop_indicator(event.y)
        return "break"   # suppress the default range-select while dragging

    def _on_drag_wheel(self, event):
        """Scroll the list during a drag so off-screen drop targets are reachable.
        No-op (default scroll) when not dragging."""
        if not self._dragging:
            return None
        self.tree_ops.yview_scroll(-1 if event.delta > 0 else 1, "units")
        self._update_drop_indicator(self._drag_last_y)
        return "break"

    def _on_drag_release(self, event):
        if not self._dragging:
            self._drag_start_idx = None
            return None
        targets = self._drag_targets or []
        pos = self._drop_pos
        self._end_drag()
        if targets and pos is not None:
            tset = set(targets)
            # Display insert index → remaining-space start = non-target ops before it.
            new_start = sum(1 for i in range(pos) if i not in tset)
            self._reorder_to(targets, new_start)
        return "break"

    def _end_drag(self):
        self._dragging = False
        self._drag_start_idx = None
        self._drag_targets = None
        try:
            self.tree_ops.config(cursor="")
        except Exception:
            pass
        if getattr(self, "_drop_line", None) is not None:
            self._drop_line.place_forget()

    def _update_drop_indicator(self, y):
        """Position the blue insertion line and record the display insert index
        (0..n) for the drop. Above/below a row is decided by the cursor's half."""
        n = len(self.app.params.get("operations", []))
        kids = self.tree_ops.get_children()
        if not kids:
            self._drop_pos = 0
            return
        row = self.tree_ops.identify_row(y)
        if not row:
            first = self.tree_ops.bbox(kids[0])
            if first and y < first[1]:
                self._drop_pos, item, edge = 0, kids[0], "above"
            else:
                self._drop_pos, item, edge = n, kids[-1], "below"
        else:
            r = int(row)
            bbox = self.tree_ops.bbox(row)
            if bbox and y < bbox[1] + bbox[3] / 2:
                self._drop_pos, item, edge = r, row, "above"
            else:
                self._drop_pos, item, edge = r + 1, row, "below"
        bbox = self.tree_ops.bbox(item)
        if not bbox:
            return
        ly = bbox[1] if edge == "above" else bbox[1] + bbox[3]
        if getattr(self, "_drop_line", None) is None:
            self._drop_line = tk.Frame(self.tree_ops, height=2, bg="#1e88e5")
        self._drop_line.place(x=0, y=max(0, ly - 1), relwidth=1.0)
        self._drop_line.lift()

    def rebuild(self):
        for widget in self.frame.winfo_children():
            widget.destroy()
        self._create_widgets()
