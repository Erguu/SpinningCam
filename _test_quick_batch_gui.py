# -*- coding: utf-8 -*-
"""Widget test: Batch offers every field, and quick batch ("change all selected").

User request 2026-10-16. Quick batch copies a change made in the open row's
editor to the other selected rows — ONLY the field that changed.

    §1  Batch offers numbers, on/off and choices, Point rows included,
        favourites (Customize "Batch" ticks) first, never the row name
    §2  Batch window: a choice field (direction) is set on every row that has it
    §3  Batch: a tool change brings the tool's roller radius
    §4  quick batch switch: shown only with 2+ rows, OFF by default
    §5  switch off: an edit stays on the open row
    §6  switch on: an edit is copied to the selected rows that have the field
    §7  RISK #2: clicking away re-saves EVERY field — only the changed one is
        copied, the other rows do not become clones of the open row
    §8  on/off field: copied; a row type without it is skipped
    §9  locked row: skipped, and the status bar says so
    §10 what an explicit action writes (Reach⟲ etc.) is NOT copied
    §11 tool: copied together with each row's roller radius
    §12 one change = one Ctrl+Z, the open row included
    §13 switch turns itself off on a single selection; orange border while on
"""
import sys
import tkinter as tk
from tkinter import ttk
from unittest.mock import MagicMock

import batch_fields as bf
import pass_lock as pl
import ui.tabs.program_tab as ptm
from machine_adapter import StandardTwoAxisSpinningAdapter
from mandrel_analyzer import MandrelManager

fails = 0


def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1


ptm.messagebox = MagicMock()
root = tk.Tk()
root.withdraw()
mgr = MandrelManager(); mgr.create_default_cone(); mgr.update_geometry(0, 0, 0, 0.0, 0.0)
mz = float(mgr.props["min_z"])


def rough(name, sz, feed):
    return {"type": "roughing", "enabled": True, "name": name, "count": 2, "tool_id": "T0101",
            "r_tool": 30.0, "direction": "forward", "pass_shape": "linear_approach",
            "clearance": 1.0, "p1_x": 40.0, "p1_z": 50.0, "p3_x": 30.0, "p3_z": -25.0,
            "start_z": mz + sz, "end_z": mz + sz + 20, "pass_angle": 20.0, "reach": 40.0,
            "feed": feed}


app = MagicMock()
app.mandrel_mgr = mgr
app.gui_pass_overrides = {}
app.active_adapter = StandardTwoAxisSpinningAdapter()
app._calc_running = False
app.params = {"operations": [
    rough("A", 5, 300.0),
    rough("B", 15, 310.0),
    {"type": "finishing", "enabled": True, "name": "F", "count": 1, "tool_id": "T0101",
     "r_tool": 30.0, "start_z": mz + 30, "end_z": mz + 60, "feed": 320.0},
    {"type": "point", "enabled": True, "name": "P", "tool_id": "T0101", "point_x": 100.0,
     "point_z": 50.0, "feed": 330.0},
    rough("E", 40, 340.0),
], "blank_radius": 0.0, "target_clearance": 0.0, "min_safety_gap": -999.0,
    "final_part_thickness_on_mandrel": 0.0, "shell_thickness": 0.0, "auto_calc_angle": False}
ui_root = MagicMock()
ui_root.tool_library = [{"id": "T0101", "r_tool": 30.0, "radius": 28.0},
                        {"id": "T0202", "r_tool": None, "radius": 41.5}]
helper = MagicMock(); helper.HINT_COLOR = "#999"; helper.HINT_FONT = ("Arial", 7)
tab = ptm.ProgramTab(ttk.Frame(root), app, ui_root, helper)
tab.refresh_ops_tree()
ops = app.params["operations"]


def select(*rows):
    tab.tree_ops.selection_set([str(r) for r in rows])
    root.update()
    tab.on_op_select(None)
    root.update()


def note():
    c = ui_root.lbl_info.config.call_args
    return str(c) if c else ""


# ── §1 ────────────────────────────────────────────────────────────────────
opts = [k for k, _l in tab._batch_param_options([0, 2, 3])]
kinds = {bf.kind(k) for k in opts}
check(kinds == {bf.NUMBER, bf.BOOL, bf.CHOICE}, "§1 numbers, on/off and choices offered")
check("direction" in opts and "back_pass_enabled" in opts and "tool_id" in opts,
      "§1 direction / back pass / tool are in the list")
check("point_x" in opts and "retract_x" in opts and "tool_change_x" in opts,
      "§1 Point fields and the old-list gaps (retract, tool-change position) are in")
check("name" not in opts, "§1 the row name is never offered")
fav = tab._view_cfg("roughing")["batch"]
check(opts[:3] == [k for k in fav if k in opts][:3], "§1 Customize favourites come first (%s)" % opts[:3])
check(len(opts) > 70, "§1 %d fields offered (was 42 numbers)" % len(opts))

# ── §2 Batch window, choice field ─────────────────────────────────────────
from ui.dialogs.batch_edit_dialog import BatchEditDialog
dlg = BatchEditDialog(root, tab, [0, 1, 2, 3], tab._batch_param_options([0, 1, 2, 3]))
dlg.cmb_param.current([k for k, _ in dlg.options].index("direction"))
dlg._on_param_change()
check(dlg.var_mode.get() == "set" and "disabled" in dlg._mode_rbs["add"].state(),
      "§2 a choice field allows only 'Set to'")
dlg.cmb_value.current([v for v, _ in dlg._choice_vals].index("reverse"))
dlg._refresh_preview()
check(set(dlg._changes) == {0, 1, 2}, "§2 preview: rows with a direction change, Point skipped (%s)"
      % sorted(dlg._changes))
dlg._apply()
check([o.get("direction") for o in ops[:3]] == ["reverse"] * 3 and "direction" not in ops[3],
      "§2 applied")
tab.undo_op_action()
ops = app.params["operations"]
check(all(o.get("direction", "forward") == "forward" for o in ops), "§2 one Ctrl+Z undoes it")

# ── §3 Batch tool ─────────────────────────────────────────────────────────
dlg = BatchEditDialog(root, tab, [0, 1], tab._batch_param_options([0, 1]))
dlg.cmb_param.current([k for k, _ in dlg.options].index("tool_id"))
dlg._on_param_change()
dlg.cmb_value.current([v for v, _ in dlg._choice_vals].index("T0202"))
dlg._refresh_preview()
dlg._apply()
ops = app.params["operations"]
check(ops[0]["tool_id"] == "T0202" and ops[0]["r_tool"] == 41.5 and ops[1]["r_tool"] == 41.5,
      "§3 tool set, roller radius follows the library (41.5)")
tab.undo_op_action()
ops = app.params["operations"]

# ── §4 switch ─────────────────────────────────────────────────────────────
select(0)
check(not getattr(tab, "_qb_frame", None) or not tab._qb_frame.winfo_exists(),
      "§4 one row: no switch")
select(0, 1, 2)
check(tab._qb_frame.winfo_exists() and tab.var_quick_batch.get() is False,
      "§4 three rows: switch shown, OFF")

# ── §5 off ────────────────────────────────────────────────────────────────
ops[0]["feed"] = 999.0
tab.refresh_ops_tree()
check(ops[1]["feed"] == 310.0 and ops[2]["feed"] == 320.0, "§5 switch off: only the open row changed")
ops[0]["feed"] = 300.0

# ── §6 on: a real entry edit, saved the way the editor saves it ──────────
tab.var_quick_batch.set(True)
tab.on_op_select(None, _flush=False)
root.update()


def entry_of(key):
    for f in tab.f_prop_editor.winfo_children():
        if getattr(f, "_pkey", None) == key:
            for c in f.winfo_children():
                if c.winfo_class() == "TEntry":
                    return c
    return None


e = entry_of("feed")
check(e is not None, "§6 feed field found in the editor")
before_sz = [o.get("start_z") for o in ops]
before_angle = [o.get("pass_angle") for o in ops]
e.delete(0, "end"); e.insert(0, "455")
tab._flush_entries()          # = clicking away: EVERY field saver runs
root.update()
check([ops[i]["feed"] for i in (0, 1, 2)] == [455.0] * 3,
      "§6 feed 455 copied to the selected rows")
check(ops[3]["feed"] == 330.0 and ops[4]["feed"] == 340.0, "§6 rows NOT selected untouched")
check("455" in note() or "Feed" in note() or "→" in note(), "§6 status bar names it (%s)" % note()[:80])

# ── §7 RISK #2: nothing else copied ──────────────────────────────────────
check([o.get("start_z") for o in ops] == before_sz and [o.get("pass_angle") for o in ops] == before_angle,
      "§7 every field re-saved, only the changed one copied (Start Z / angle unchanged)")
tab.tree_ops.selection_set(["1", "0", "2"])        # a plain click to another row
root.update(); tab.on_op_select(None); root.update()
check([o.get("start_z") for o in ops] == before_sz and ops[1]["name"] == "B",
      "§7 clicking another row copies nothing")
select(0, 1, 2)

# ── §8 on/off field ───────────────────────────────────────────────────────
ops[0]["back_pass_enabled"] = True
tab._schedule_auto_calc()          # what the checkbox handler does
check(ops[1].get("back_pass_enabled") is True, "§8 back pass copied to the other roughing row")
check("back_pass_enabled" not in ops[2], "§8 finishing row has no back pass field: skipped")

# ── §9 locked row ─────────────────────────────────────────────────────────
ops[1][pl.LOCK_KEY] = pl.make_lock(ops[1], {}, paths=[[[0, 0, 0], [1, 0, 1]]])
ui_root.lbl_info.config.reset_mock()
ops[0]["clearance"] = 2.5
tab.refresh_ops_tree()
check(ops[1]["clearance"] == 1.0 and ops[2]["clearance"] == 2.5, "§9 locked row skipped, others copied")
check("skip" in note().lower() or "atland" in note().lower(), "§9 status bar mentions the skipped row")
ops[1].pop(pl.LOCK_KEY)
select(0, 1, 2)

# ── §10 explicit action is not copied ────────────────────────────────────
tab._push_undo("Reach")             # every explicit action starts like this
ops[0]["reach"] = 77.0
tab.refresh_ops_tree()
root.update()                       # idle: the action is over
ops[0]["feed"] = 456.0              # a later operator edit still works
tab.refresh_ops_tree()
check(ops[1]["reach"] == 40.0, "§10 the action's reach stayed on its own row")
check(ops[1]["feed"] == 456.0, "§10 the next real edit is copied again")

# ── §11 tool ──────────────────────────────────────────────────────────────
ops[0]["tool_id"] = "T0202"
ops[0]["r_tool"] = 41.5
tab.refresh_ops_tree()
check(ops[1]["tool_id"] == "T0202" and ops[1]["r_tool"] == 41.5 and ops[2]["r_tool"] == 41.5,
      "§11 tool copied with each row's roller radius")

# ── §12 undo ──────────────────────────────────────────────────────────────
# Through the real feed box, like an operator (§10/§11 wrote the rows
# directly, so rebuild the editor first: undo saves what the boxes show).
tab.on_op_select(None, _flush=False)
root.update()
e = entry_of("feed")
e.delete(0, "end"); e.insert(0, "500")
tab._flush_entries()
check(ops[1]["feed"] == 500.0, "§12 setup: copied")
tab.undo_op_action()
ops = app.params["operations"]
check(ops[0]["feed"] == 456.0 and ops[1]["feed"] == 456.0 and ops[2]["feed"] == 456.0,
      "§12 one Ctrl+Z takes back ALL rows, the open one included")

# ── §13 auto-off, border ─────────────────────────────────────────────────
select(0, 1)
tab.var_quick_batch.set(True); tab.on_op_select(None, _flush=False)
check(int(str(tab._prop_canvas.cget("highlightthickness"))) == 3, "§13 orange border while on")
select(1)
check(tab.var_quick_batch.get() is False and int(str(tab._prop_canvas.cget("highlightthickness"))) == 0,
      "§13 single row: switch off, no border")
ops[1]["feed"] = 111.0
tab.refresh_ops_tree()
check(ops[0]["feed"] != 111.0, "§13 and nothing is copied any more")

# ── §14 Batch: conformal clearance follows the program-wide setting ───────
# Check-up 2026-10-16: an untouched row inherits the global flag; Batch read it
# as plain Off, showed "Off" and SKIPPED the row when set to Off.
ops = app.params["operations"]
for o in ops:
    o.pop("conformal_clearance_operation_specific", None)
app.params["conformal_clearance_all_operations"] = True
dlg = BatchEditDialog(root, tab, [0, 1, 4], tab._batch_param_options([0, 1, 4]))
dlg.cmb_param.current([k for k, _ in dlg.options].index("conformal_clearance_operation_specific"))
dlg._on_param_change()
dlg.cmb_value.current([v for v, _ in dlg._choice_vals].index(False))
dlg._refresh_preview()
check(set(dlg._changes) == {0, 1, 4} and all(old is True for old, _n in dlg._changes.values()),
      "§14 rows inheriting ON are shown as On and WILL change (%s)" % dlg._changes)
dlg._apply()
check(all(ops[i].get("conformal_clearance_operation_specific") is False for i in (0, 1, 4)),
      "§14 Off written explicitly — the rows really stop running conformal")
app.params["conformal_clearance_all_operations"] = False

# ── §15 quick batch copies "Reach source: follow the blank" ──────────────
# Check-up 2026-10-16: that switch records its own undo step, and quick batch
# read the undo step as "a button did this" — nothing was copied.
app.params["blank_radius"] = 400.0
for o in ops[:2]:
    o["reach_follow_blank"] = False
select(0, 1)
tab.var_quick_batch.set(True)
tab.on_op_select(None, _flush=False)
root.update()
rb = None
for w in tab.f_prop_editor.winfo_children():
    for c in w.winfo_children():
        if c.winfo_class() == "TRadiobutton" and str(c.cget("text")) == ptm.t("rb_reach_follow"):
            rb = c
check(rb is not None, "§15 'follow the blank' option found in the editor")
can_follow = tab._blank_reach_values(ops[1]) is not None
n_undo = len(tab._op_undo._undo)
rb.invoke()
root.update()
check(ops[0].get("reach_follow_blank") is True, "§15 open row switched")
check(ops[1].get("reach_follow_blank") is can_follow,
      "§15 copied to the other row (blank available: %s)" % can_follow)
check(len(tab._op_undo._undo) == n_undo + 1, "§15 still ONE undo step for both rows")

root.destroy()
print("\n%s - %d failure(s)" % ("OK" if not fails else "FAILED", fails))
sys.exit(1 if fails else 0)
