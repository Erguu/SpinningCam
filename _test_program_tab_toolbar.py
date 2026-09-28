"""Widget smoke test for the reworked ProgramTab toolbar: +Add dropdown,
Suggest button, On/Off toggle, On column + gray rows, double-click toggle."""
import sys
import tkinter as tk
from tkinter import ttk
from unittest.mock import MagicMock

from machine_adapter import StandardTwoAxisSpinningAdapter
from ui.tabs.program_tab import ProgramTab

root = tk.Tk()
root.withdraw()

app = MagicMock()
app.params = {"operations": [
    {"type": "roughing", "enabled": True, "count": 3, "tool_id": "T0101"},
    {"type": "finishing", "enabled": True, "count": 1, "tool_id": "T0202"},
]}
app.active_adapter = StandardTwoAxisSpinningAdapter()
app._calc_running = False

ui_root = MagicMock()
ui_root.tool_library = [{"id": "T0101", "r_tool": 30.0, "radius": 28.0}]
helper = MagicMock()

frame = ttk.Frame(root)
tab = ProgramTab(frame, app, ui_root, helper)
root.update_idletasks()

# Tree has the On column and both rows enabled (values: Sel, Idx, On, ... — #67
# added the ☑ batch-tick column in front)
assert "On" in tab.tree_ops["columns"], "On column missing"
assert "Sel" in tab.tree_ops["columns"], "Sel (batch tick) column missing"
assert tab.tree_ops.item("0")["values"][2] == "✓", "enabled mark missing"
assert tab.tree_ops.item("0")["values"][0] == "☐", "batch tick should start unticked"

# Toggle selected op -> disabled mark + gray tag, params updated
tab.tree_ops.selection_set("0")
tab.toggle_op_enabled()
assert app.params["operations"][0]["enabled"] is False, "toggle did not passivate op"
assert tab.tree_ops.item("0")["values"][2] == "—", "disabled mark missing"
assert "op_disabled" in tab.tree_ops.item("0")["tags"], "gray tag missing"
tab.toggle_op_enabled()
assert app.params["operations"][0]["enabled"] is True, "re-toggle did not reactivate"
print("On/Off toggle + tree marks OK")

# On/Off acts on EVERY selected op, not just the first (field report 2026-09-29).
tab.tree_ops.selection_set(("0", "1"))
tab.toggle_op_enabled()
assert [o["enabled"] for o in app.params["operations"]] == [False, False], \
    "multi-select On/Off must switch every selected op off"
assert set(tab.tree_ops.selection()) == {"0", "1"}, "multi-selection must survive the toggle"
tab.toggle_op_enabled()
assert [o["enabled"] for o in app.params["operations"]] == [True, True], \
    "all selected off -> all selected back on"
# Mixed: one on, one off -> any on means all go off (same end state for all).
app.params["operations"][1]["enabled"] = False
_depth = len(tab._op_undo._undo)
tab.toggle_op_enabled()
assert [o["enabled"] for o in app.params["operations"]] == [False, False], \
    "mixed selection must end in one state (all off)"
assert len(tab._op_undo._undo) == _depth + 1, "a multi-toggle is ONE undo step"
assert [o["enabled"] for o in tab._op_undo._undo[-1][1]] == [True, False], \
    "that undo step holds the state from before the toggle"
app.params["operations"][1]["enabled"] = True
tab.refresh_ops_tree()
tab.tree_ops.selection_set("0")
print("Multi-select On/Off OK")

# +Add dropdown exists with the adapter's op types as menu entries
menubuttons = [w for w in tab.frame.winfo_children()[1].winfo_children()
               if isinstance(w, ttk.Menubutton)]
assert len(menubuttons) == 1, "Add dropdown missing"
menu = menubuttons[0].nametowidget(menubuttons[0]["menu"])
n_entries = menu.index("end") + 1
# One entry per op type, a separator, then a factory-clean variant of each
# (2026-07-08 escape hatch). Derived from the adapter rather than hard-coded:
# this count was pinned at 9 and broke the day a fifth op type ("point") was
# added, which is a change to the op set, not a regression in the toolbar.
_n_types = len(app.active_adapter.get_available_op_types())
_expected = 2 * _n_types + 1
assert n_entries == _expected, (
    f"expected {_expected} dropdown entries ({_n_types} + sep + {_n_types} "
    f"factory), got {n_entries}")
# selecting an entry adds an op
menu.invoke(0)  # roughing
assert len(app.params["operations"]) == 3, "dropdown add_op did not append"
assert app.params["operations"][-1]["type"] == "roughing"
print("+Add dropdown adds operations OK")

# --- Factory-clean escape hatch (user 2026-07-08): polluted preset must be
# used by the normal add, IGNORED by the factory add. ---
app.params["op_presets"] = {"roughing": {
    "type": "roughing", "count": 30, "reach": 40.0, "reach_follow_blank": True,
    "pass_edits": {"0": {"reach": 5.0}}, "pass_angle": 93.0}}
tab.add_op("roughing")                      # normal: inherits the pollution
assert app.params["operations"][-1].get("pass_edits"), "normal add must use the preset"
tab.add_op("roughing", factory=True)        # factory: clean
fresh = app.params["operations"][-1]
assert "pass_edits" not in fresh and "reach_follow_blank" not in fresh \
       and "pass_angle" not in fresh, "factory add must ignore op_presets"
assert fresh["type"] == "roughing" and fresh["enabled"] is True
app.params["operations"] = app.params["operations"][:3]   # drop the two probes
tab.refresh_ops_tree()
print("Factory-clean add bypasses polluted preset OK")

# Suggest button present (tk.Button with the i18n label)
from i18n import t
suggest_btns = [w for w in tab.frame.winfo_children()[1].winfo_children()
                if isinstance(w, tk.Button) and w["text"] == t("btn_suggest_ops")]
assert len(suggest_btns) == 1, "Suggest button missing"
print("Suggest button present OK")

# The full property-editor rebuild needs real app/tool objects the mocks can't
# provide; undo/batch correctness is asserted on params, so stub it out here.
tab.on_op_select = lambda *a, **k: None

# --- #66 Undo/Redo buttons: toggling pushed history -> undo enabled ---
assert str(tab.btn_undo["state"]) == "normal", "undo should be enabled after actions"
n_before = len(app.params["operations"])
tab.tree_ops.selection_set("0")
tab.toggle_op_enabled()          # one more tracked action
was_enabled = app.params["operations"][0]["enabled"]
tab.undo_op_action()
assert app.params["operations"][0]["enabled"] != was_enabled, "undo did not revert toggle"
assert str(tab.btn_redo["state"]) == "normal", "redo should be enabled after undo"
tab.redo_op_action()
assert app.params["operations"][0]["enabled"] == was_enabled, "redo did not re-apply"
assert len(app.params["operations"]) == n_before, "undo/redo changed op count"
print("Undo/Redo buttons + revert/reapply OK")

# --- #67 Batch targeting: <2 targets is not offered; ticks beat selection ---
#
# Asserted on _batch_targets(), the rule itself, instead of on a toolbar button.
# `btn_batch` moved into the right-click menu in the 2026-07-10 toolbar cleanup
# and this test was never updated, so it died HERE — taking with it every check
# below (batch apply, copy, library insert, pass table, unpin, factory reset:
# about ten assertions that simply stopped running). That is the real cost of
# leaving a test on the known-broken list: not one lost check, but everything
# downstream of it. Diagnosed and fixed 2026-09-10.
#
# `_update_batch_button` still exists and no-ops when the button is absent
# (program_tab.py:1909), so calling it here proves it stays harmless.
assert len(tab._batch_targets()) < 2, "batch should start with nothing to act on"
tab._update_batch_button()                        # must not raise without the button

tab.tree_ops.selection_set(("0", "1"))            # extended selection of 2 ops
assert len(tab._batch_targets()) == 2, "batch should target 2 selected ops"
tab.tree_ops.selection_set("0")                   # back to single
assert len(tab._batch_targets()) == 1, "batch should fall back to 1 target"
tab._batch_checked.update({0, 1, 2})              # ☑ ticks override selection
assert tab._batch_targets() == [0, 1, 2], \
    f"ticked targets should win over selection, got {tab._batch_targets()}"

# The gate the operator actually meets now: the right-click entry is greyed out
# below 2 targets. Same predicate as program_tab.py:2047.
assert (len(tab._batch_targets()) >= 2), "ticks should have enabled the batch entry"
tab._batch_checked.clear()
tab.tree_ops.selection_set("0")
assert not (len(tab._batch_targets()) >= 2), "single target must not enable batch"
tab._batch_checked.update({0, 1, 2})              # restore for the apply below
changes, skipped = tab._batch_compute(app.params["operations"], tab._batch_targets(),
                                      "count", "add", 1.0,
                                      {ot: tab._universe_for(ot)
                                       for ot in ("roughing", "finishing", "cutting", "bending")})
assert changes, "batch compute produced no changes"
tab._apply_batch("count", changes)                # writes + one undo snapshot
for i, (_old, new) in changes.items():
    assert app.params["operations"][i]["count"] == new, "batch write missing"
tab.undo_op_action()                              # single Ctrl+Z reverts the batch
for i, (old, _new) in changes.items():
    assert app.params["operations"][i].get("count", 1) == old, "batch undo failed"
print("Batch targets/compute/apply + single-step undo OK")

# --- #69 Copy: multi-target duplicate as a block after the last target ---
tab._batch_checked.clear()
n0 = len(app.params["operations"])
app.params["operations"][0]["name"] = "my rough"     # named op -> numbered copy
tab.refresh_ops_tree()
tab._batch_checked.update({0, 1})
tab.copy_ops()
assert len(app.params["operations"]) == n0 + 2, "copy did not add 2 clones"
assert app.params["operations"][2] == {**app.params["operations"][0],
                                       "name": app.params["operations"][2]["name"]}, \
    "first clone content differs"
# 2026-09-02: copies are numbered ("my rough 2"), not "(copy)"-suffixed —
# duplicating a duplicate used to pile the marker up. See _test_copy_naming.py.
assert app.params["operations"][2]["name"] == "my rough 2", \
    f"named copy not numbered: {app.params['operations'][2]['name']!r}"
assert app.params["operations"][3].get("name") is None, \
    "the unnamed op's clone must stay unnamed"
assert not tab._batch_checked, "ticks must clear after copy (indices shifted)"
tab.undo_op_action()
assert len(app.params["operations"]) == n0, "undo did not remove the copies"
print("Copy (multi, block insert, numbered name, undo) OK")

# --- #70 Name shown in Type column ---
tab.refresh_ops_tree()
assert tab.tree_ops.item("0")["values"][3] == "my rough", "custom name not shown"
assert str(tab.tree_ops.item("1")["values"][3]).startswith("FINISH"), \
    "unnamed op must show its type"
print("Name display in Type column OK")

# --- #71 Library insert: fresh op after anchor + r_tool re-sync called ---
import ops_library as ol
entry_ops = []
ol.add_entry(entry_ops, "lib rough", {"type": "roughing", "count": 4,
                                      "tool_id": "T0101", "r_tool": 999.0})
n1 = len(app.params["operations"])
tab.tree_ops.selection_set("0")
tab._insert_from_library(entry_ops[0])
assert len(app.params["operations"]) == n1 + 1, "library insert missing"
ins = app.params["operations"][1]
assert ins["name"] == "lib rough" and ins["count"] == 4 and ins["enabled"] is True
app.sync_operation_r_tools.assert_called()   # stale-reach guard invoked
tab.undo_op_action()
assert len(app.params["operations"]) == n1, "undo did not remove library insert"
print("Library insert (position, content, r_tool sync, undo) OK")

# --- R2 (2026-07-07 rework): follow mode NEVER rewrites the op dict — the
# engine computes per pass; the old UI-side auto-rewrite must be gone. ---
op0 = app.params["operations"][0]
op0["reach"] = 42.0
op0["reach_follow_blank"] = True
assert not hasattr(tab, "_refresh_auto_reach"), "UI-side auto reach rewrite must be gone"
assert op0["reach"] == 42.0, "manual reach must stay untouched under follow"
op0["reach_follow_blank"] = False
print("Follow mode leaves the op dict untouched (R2) OK")

# --- Per-pass table (#80/#79): rows, staged edit, Apply = ONE undo step ---
from mandrel_analyzer import MandrelManager
from ui.dialogs.pass_table import PassTableDialog
_mgr = MandrelManager(); _mgr.create_default_cone(); _mgr.update_geometry(0, 0, 0, 0.0, 0.0)
app.mandrel_mgr = _mgr
app.gui_pass_overrides = {}
_min_z = float(_mgr.props["min_z"])
op0.update({"count": 3, "pass_angle": 120.0, "reach": 40.0,
            "start_z": _min_z + 10, "end_z": _min_z + 30,
            "pass_shape": "linear_approach"})
app.params.setdefault("blank_radius", 0.0)
tab.tree_ops.selection_set("0")
dlg = PassTableDialog(root, app, tab, 0)
assert len(dlg.tree.get_children()) == 3, "pass table must show 3 rows"
assert str(dlg.btn_apply["state"]) == "disabled", "Apply enabled with nothing staged"
dlg.staged[2] = {"reach": 15.0}
dlg.refresh()
assert str(dlg.btn_apply["state"]) == "normal", "Apply not enabled by staging"
assert "pass_edits" not in op0, "staging must not touch the op (staged-only)"
n_undo_before = len(tab._op_undo._undo)
dlg._apply()
assert app.params["operations"][0].get("pass_edits") == {"2": {"reach": 15.0}}, \
    "Apply did not write the pin"
assert len(tab._op_undo._undo) == n_undo_before + 1, "Apply must be exactly ONE undo step"
tab.undo_op_action()
assert "pass_edits" not in app.params["operations"][0], "Ctrl+Z did not remove the pins"
dlg.destroy()
print("Pass table staged apply + single-step undo OK")

# --- Unpin also clears LEGACY hidden overrides, undoably (#79) ---
app.params["operations"][0]["pass_edits"] = {"1": {"reach": 9.0}}
app.gui_pass_overrides = {1: {"reach": 46.2}}   # op0 pass 1 (base_fwd_idx = 0)
tab.tree_ops.selection_set("0")
import tkinter.messagebox as _mb
_orig_info = _mb.showinfo
_mb.showinfo = lambda *a, **k: None            # swallow the "cleared" popup
dlg2 = PassTableDialog(root, app, tab, 0)
dlg2.tree.selection_set("1")
dlg2._unpin_selected()
_mb.showinfo = _orig_info
assert "pass_edits" not in app.params["operations"][0], "pin not cleared"
assert app.gui_pass_overrides == {}, "legacy override not cleared"
tab.undo_op_action()
assert app.gui_pass_overrides == {1: {"reach": 46.2}}, \
    "undo did not restore the legacy override sidecar (#79)"
dlg2.destroy()
print("Unpin clears pins + legacy overrides, undo restores both OK")

# --- Reset to factory defaults (right-click, user 2026-07-08): parameters
# replaced, type/name/enabled kept, one undo step restores everything. ---
op0 = app.params["operations"][0]
op0.update({"name": "my rough", "reach": 40.0, "reach_follow_blank": True,
            "pass_edits": {"0": {"reach": 5.0}}, "enabled": False})
old_snapshot = dict(op0)
tab.refresh_ops_tree()
tab.tree_ops.selection_set("0")
_orig_yesno = _mb.askyesno
_mb.askyesno = lambda *a, **k: True
tab.reset_op_to_factory()
_mb.askyesno = _orig_yesno
r = app.params["operations"][0]
assert "pass_edits" not in r and "reach_follow_blank" not in r and "reach" not in r, \
    "factory reset must drop experiment keys"
assert r["type"] == "roughing" and r["name"] == "my rough" and r["enabled"] is False, \
    "factory reset must keep type, name, enabled state"
tab.undo_op_action()
assert app.params["operations"][0] == old_snapshot, "undo did not restore the old op"
print("Factory reset (drop params, keep identity, undoable) OK")

root.destroy()
print("PROGRAM TAB TOOLBAR SMOKE TEST PASSED")
sys.exit(0)
