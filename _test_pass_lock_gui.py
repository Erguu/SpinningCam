# -*- coding: utf-8 -*-
"""Widget test for the pass lock in the program list (pass_lock.py).

    §1 Lock column exists and is shown right after On
    §2 locking a row: 🔒 in the cell, snapshot stored
    §3 a locked row's editor is read-only, with a banner, and writes nothing back
    §4 a changed setting turns the cell to ⚠ and the banner says why
    §5 actions that rewrite a row refuse a locked one — with a status note, NO
       pop-up; the pass table opens view-only
    §5b a locked row is greyed out (amber when out of date)
    §6 Copy makes an UNLOCKED copy
    §7 locking waits for a pending calculation (no pop-up), then locks
    §8 export asks (warn, not block) when a lock is out of date
    §9 clicking the 🔒 cell again unlocks
    §10 undo restores the lock

Uses the golden "bundan devam" fixture; SKIPS if absent.
"""
import copy
import os
import sys
import tkinter as tk
from tkinter import ttk
from unittest.mock import MagicMock

import golden_snapshot as gs
import pass_lock as pl
from path_generator import PathGenerator

fails = 0


def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1


_c = [f for f in gs.fixtures() if os.path.basename(f).startswith("bundan devam")]
if not _c:
    print("SKIP - fixture missing")
    sys.exit(0)
params, overrides, step = gs.load_program(_c[0])
mgr, _ = gs.build_mandrel(params, gs.resolve_step(step))
pg = PathGenerator()
pg.calculate_paths(params, overrides, mgr)

import ui.tabs.program_tab as ptm
from machine_adapter import StandardTwoAxisSpinningAdapter

ptm.messagebox = MagicMock()
ptm.messagebox.askyesno.return_value = True

root = tk.Tk()
root.withdraw()
app = MagicMock()
app.params = params
app.path_gen = pg
app.mandrel_mgr = mgr
app.active_adapter = StandardTwoAxisSpinningAdapter()
app._calc_running = False
app.gui_pass_overrides = {}
ui_root = MagicMock()
ui_root.tool_library = [{"id": o.get("tool_id"), "r_tool": o.get("r_tool", 30.0), "radius": 28.0}
                        for o in params["operations"]]
helper = MagicMock()
helper.HINT_COLOR = "#888888"
helper.HINT_FONT = ("Arial", 7)
tab = ptm.ProgramTab(ttk.Frame(root), app, ui_root, helper)
tab.refresh_ops_tree()
root.update_idletasks()

ops = params["operations"]
ON = [i for i, o in enumerate(ops) if o.get("enabled", True)]
R = next(i for i in ON if ops[i].get("type") == "roughing")   # cutting rows are refused by those actions anyway
cols = list(tab.tree_ops["columns"])


def lock(rows):
    """toggle_lock now runs in a background thread: pump Tk until it lands."""
    import time as _t
    tab.toggle_lock(rows)
    for _ in range(600):
        root.update()
        if not getattr(tab, "_locking", False) and tab._auto_calc_debounce_id is None:
            break
        _t.sleep(0.02)


def cell(i):
    return str(tab.tree_ops.item(str(i))["values"][cols.index("Lock")])


# §1
disp = list(tab.tree_ops["displaycolumns"])
check("Lock" in cols, "§1 Lock column exists")
check(disp.index("Lock") == disp.index("On") + 1, "§1 shown right after On (%s)" % disp[:5])
check(cols.index("Lock") > cols.index("EndAngle"), "§1 data position at the end (positional readers unchanged)")
check(cell(R) == "", "§1 unlocked row: empty cell")

# §2
tab._auto_calc_debounce_id = None
tab.toggle_lock([R])
check(tab._locking and app._calc_running and not pl.is_locked(ops[R]),
      "§2 lock runs in the background, calculations held meanwhile")
lock([])
check(pl.is_locked(ops[R]) and not app._calc_running, "§2 row locked, calc flag released")
check(cell(R) == ptm.LOCK_GLYPH, "§2 cell shows the lock glyph (got %r)" % cell(R))
check(len(ops[R][pl.LOCK_KEY]["paths"]) >= 1, "§2 snapshot has the pass points")

# §3
tab.tree_ops.selection_set(str(R))
tab.on_op_select(None)
root.update_idletasks()
editable = []


def walk(w):
    for c in w.winfo_children():
        if c.winfo_class() in ("TEntry", "Entry", "TCombobox", "TCheckbutton", "Checkbutton"):
            if str(c.cget("state")) != "disabled":
                editable.append(c)
        walk(c)


walk(tab.f_prop_editor)
check(not editable, "§3 no editable field on a locked row (%d found)" % len(editable))
check(getattr(tab, "_lock_banner", None) is not None and tab._lock_banner.winfo_exists(),
      "§3 banner shown")
check(tab._active_entry_savers == [], "§3 no field saver can write back")
before = copy.deepcopy(ops[R])
tab._flush_entries()
check(ops[R] == before, "§3 flushing the editor changes nothing")

# §4
ops[R]["feed"] = float(ops[R].get("feed", 0)) + 50
tab.refresh_ops_tree()
check(cell(R) == "⚠", "§4 changed feed: cell shows ⚠ (got %r)" % cell(R))
tab.on_op_select(None, _flush=False)
txt = " ".join(str(w.cget("text")) for w in tab._lock_banner.winfo_children()
               if w.winfo_class() == "Label")
check("⚠" in txt and len(txt.splitlines()) >= 2, "§4 banner explains (%r)" % txt[:80])
ops[R]["feed"] = before["feed"]
tab.refresh_ops_tree()
check(cell(R) == ptm.LOCK_GLYPH, "§4 feed restored: lock glyph again")

# §5
def note():
    c = ui_root.lbl_info.config.call_args
    return str(c) if c else ""


def popups():
    return sum(getattr(ptm.messagebox, m).call_count
               for m in ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel"))


for name, fn in (("split", tab.open_split_op), ("reach", tab.compute_reach_from_blank),
                 ("reset", tab.reset_op_to_factory)):
    ptm.messagebox.reset_mock()
    ui_root.lbl_info.config.reset_mock()
    snap = copy.deepcopy(ops[R])
    tab.tree_ops.selection_set(str(R))
    fn()
    check(ops[R] == snap and "locked" in note().lower() and popups() == 0,
          "§5 %s refused on a locked row, status note, no pop-up" % name)
tab._batch_checked = {R, next(i for i in ON if i != R)}
ptm.messagebox.reset_mock()
ui_root.lbl_info.config.reset_mock()
tab.open_batch_edit()
check("locked" in note().lower() and popups() == 0, "§5 batch edit refused, no pop-up")
tab._batch_checked = set()

# pass table: opens, view-only, writes nothing (not even the #106 pin lift).
# On a SMALL program, like _test_single_pass_sync_gui: on the 80-row fixture the
# dialog walks MagicMock attributes until memory runs out (a test artefact —
# the real app has no mocks).
from mandrel_analyzer import MandrelManager
from ui.dialogs.pass_table import PassTableDialog
_m = MandrelManager(); _m.create_default_cone(); _m.update_geometry(0, 0, 0, 0.0, 0.0)
_mz = float(_m.props["min_z"])
app_s = MagicMock()
app_s.mandrel_mgr = _m
app_s.gui_pass_overrides = {}
app_s.tool_library = [{"id": "T0101", "r_tool": 30.0, "radius": 28.0}]
app_s.active_adapter = StandardTwoAxisSpinningAdapter()
app_s._calc_running = False
_op = {"type": "roughing", "enabled": True, "name": "Single", "count": 1,
       "tool_id": "T0101", "direction": "forward", "pass_shape": "linear_approach",
       "r_tool": 25.0, "clearance": 1.0, "p1_x": 40.0, "p1_z": 50.0,
       "p3_x": 30.0, "p3_z": -25.0, "start_z": _mz + 10, "end_z": _mz + 40,
       "pass_angle": 20.0, "reach": 40.0, "feed": 300.0, "single_pass_sync": True,
       "pass_edits": {"0": {"clearance": 0.5}}}
_op[pl.LOCK_KEY] = pl.make_lock(_op, {}, paths=[[[0.0, 0.0, 0.0], [1.0, 0.0, 1.0]]])
app_s.params = {"operations": [_op], "blank_radius": 0.0, "target_clearance": 0.0,
                "min_safety_gap": -999.0, "final_part_thickness_on_mandrel": 0.0,
                "shell_thickness": 0.0, "auto_calc_angle": False}
tab_s = ptm.ProgramTab(ttk.Frame(root), app_s, MagicMock(), helper)
snap = copy.deepcopy(_op)
ptm.messagebox.reset_mock()
# Opened directly with a REAL parent: open_pass_table passes ui_root, a
# MagicMock here, and Tk then walks mock.master forever (test-only hang).
dlg = PassTableDialog(root, app_s, tab_s, 0)
check(isinstance(dlg, PassTableDialog) and dlg._locked and popups() == 0,
      "§5 pass table opens view-only on a locked row, no pop-up")
check(_op == snap, "§5 opening it did NOT lift the pin into the row (#106)")
check(str(dlg.btn_apply.cget("state")) == "disabled", "§5 pass table Apply is disabled")
dlg.staged = {0: {"clearance": 0.25}}
dlg._apply(); dlg._unpin_selected()
check(_op == snap, "§5 Apply / Unpin change nothing")
dlg.staged = {}
dlg.destroy()

# §5b grey rows
tags = tab.tree_ops.item(str(R))["tags"]
check("op_locked" in tags, "§5b locked row greyed (tags %s)" % (tags,))
check(str(tab.tree_ops.tag_configure("op_locked", "foreground")) == "#9e9e9e", "§5b grey text")
_feed = ops[R].get("feed")
ops[R]["feed"] = float(ops[R].get("feed", 0)) + 1
tab.refresh_ops_tree()
check("op_lock_stale" in tab.tree_ops.item(str(R))["tags"], "§5b out of date: amber row")
ops[R]["feed"] = _feed
tab.refresh_ops_tree()
other = next(i for i in ON if i != R)
check(not any(t_.startswith("op_lock") for t_ in tab.tree_ops.item(str(other))["tags"]),
      "§5b an unlocked row keeps its colour")

# §6
n_before = len(ops)
tab.tree_ops.selection_set(str(R))
tab.copy_ops()
check(len(ops) == n_before + 1 and not pl.is_locked(ops[R + 1]) and pl.is_locked(ops[R]),
      "§6 copy is unlocked, original stays locked")
del ops[R + 1]
tab.refresh_ops_tree()

# §7
R2 = next(i for i in ON if i != R)
tab._auto_calc_debounce_id = "after#1"
ptm.messagebox.reset_mock()
tab.toggle_lock([R2])
check(not pl.is_locked(ops[R2]) and popups() == 0, "§7 calc pending: not locked yet, no pop-up")
tab._auto_calc_debounce_id = None
import time
for _ in range(750):
    root.update()
    if pl.is_locked(ops[R2]):
        break
    time.sleep(0.02)
check(pl.is_locked(ops[R2]), "§7 locked once the calculation is no longer pending")
tab.toggle_lock([R2])          # back to one locked row for the rest

# §8
import ui.main_window as mw
mw.messagebox = MagicMock()
mw.messagebox.askyesno.return_value = False
fake = MagicMock()
fake.app = app
fake.ui_program = tab
check(mw.SpinningCamWindow._confirm_stale_locks(fake, params) is True and not mw.messagebox.askyesno.called,
      "§8 fresh lock: export does not ask")
p8 = copy.deepcopy(params)
p8["mandrel_pos_x_offset"] = float(p8.get("mandrel_pos_x_offset", 0) or 0) + 1.0
mgr8, _ = gs.build_mandrel(p8, gs.resolve_step(step))
pg8 = PathGenerator()
pg8.calculate_paths(p8, overrides, mgr8)
app.path_gen = pg8
res = mw.SpinningCamWindow._confirm_stale_locks(fake, p8)
msg = str(mw.messagebox.askyesno.call_args)
check(mw.messagebox.askyesno.called and res is False, "§8 out of date: export asks, 'No' stops it")
check("mandrel X" in msg or "mandrel X position" in msg or "mm" in msg, "§8 the question says why")
mw.messagebox.askyesno.return_value = True
check(mw.SpinningCamWindow._confirm_stale_locks(fake, p8) is True, "§8 'Yes' exports")
app.path_gen = pg
tab._lock_cache_key = None

# §9 click on the cell
tab.tree_ops.selection_set(str(R))
tab.toggle_lock([R])
check(not pl.is_locked(ops[R]) and cell(R) == "", "§9 second toggle unlocks")

# §10 undo
tab.undo_op_action()
tab.refresh_ops_tree()
check(pl.is_locked(params["operations"][R]), "§10 undo brings the lock back")

# §11 rows moved while "Locking…" runs: the lock lands on the row it was
# taken from (check-up 2026-10-16: it was written back by row NUMBER).
ops = params["operations"]
R3 = next(i for i in ON if i not in (R,) and ops[i].get("type") == "roughing"
          and not pl.is_locked(ops[i]))
target_row = ops[R3]
if tab._auto_calc_debounce_id is not None:      # §10's undo left a calc pending
    tab.frame.after_cancel(tab._auto_calc_debounce_id)
    tab._auto_calc_debounce_id = None
tab.toggle_lock([R3])
check(tab._locking, "§11 lock running in the background")
neighbour = ops[R3 - 1]                     # slides into number R3 below
neighbour_lock = neighbour.get(pl.LOCK_KEY)
ops.insert(0, {"type": "point", "enabled": False, "name": "inserted while locking"})
lock([])
check(pl.is_locked(target_row), "§11 the row that was clicked got the lock")
check(ops[R3] is neighbour and neighbour.get(pl.LOCK_KEY) is neighbour_lock,
      "§11 the row now sitting at that NUMBER was not touched")
ops.pop(0)
pl.unlock_ops(ops, [ops.index(target_row)])

root.destroy()
print("\n%s - %d failure(s)" % ("OK" if not fails else "FAILED", fails))
sys.exit(1 if fails else 0)
