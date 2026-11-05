"""Widget smoke test for the Machine-zero reference (2026-11-05).

Engine side is _test_machine_zero.py. This proves the operator can reach it:
the "Measured from" box exists on Cut/Bend and has the new option on Point,
switching CONVERTS the numbers so the spot stays put (and switching back gives
the original numbers), the stored value is the raw key in every language, and
the grey "same spot" line shows the right numbers.

Machine used = the real ID111-1 setup: negative roller side, origin = Safe
Home (-419.9, -175). There HMI X = CAM real X + 419.9, HMI Z = CAM Z + 175.
"""
import tkinter as tk
from tkinter import ttk
from unittest.mock import MagicMock

from i18n import set_language, t
from machine_adapter import StandardTwoAxisSpinningAdapter
from ui.tabs.program_tab import ProgramTab, OP_PARAM_UNIVERSE, _DEFAULT_BASIC

root = tk.Tk()
root.withdraw()

app = MagicMock()
app.params = {
    "operations": [
        {"type": "bending", "enabled": True, "count": 1, "tool_id": "T0303",
         "plunge_start_x": 110.0, "plunge_start_z": 10.0,
         "plunge_end_x": 60.0, "plunge_end_z": 45.0},
        {"type": "point", "enabled": True, "count": 1, "tool_id": "T0303",
         "point_mode": "absolute", "point_x": -120.0, "point_z": 80.0},
    ],
    "home_x": -419.9, "home_z": -175.0, "origin_use_home": True,
    "roller_positive_x_side": False, "mandrel_pos_x_offset": 0.0,
}
app.active_adapter = StandardTwoAxisSpinningAdapter()
app._calc_running = False

ui_root = MagicMock()
ui_root.tool_library = [{"id": "T0303", "r_tool": 0.0, "radius": 10.0}]
helper = MagicMock()
helper.HINT_COLOR = "#888888"
helper.HINT_FONT = ("Arial", 7)

frame = ttk.Frame(root)
tab = ProgramTab(frame, app, ui_root, helper)
root.update_idletasks()
ops = app.params["operations"]


def _select(i):
    tab.tree_ops.selection_set(str(i))
    tab.on_op_select(None, _flush=False)
    root.update_idletasks()


def _combo(pkey):
    found = []
    def walk(w):
        if isinstance(w, ttk.Combobox) and getattr(w.master, "_pkey", "") == pkey:
            found.append(w)
        for c in w.winfo_children():
            walk(c)
    walk(tab.f_prop_editor)
    assert found, f"combobox {pkey} not found"
    return found[0]


def _labels():
    out = []
    def walk(w):
        if isinstance(w, (ttk.Label, tk.Label)):
            try:
                out.append(str(w.cget("text")))
            except tk.TclError:
                pass
        for c in w.winfo_children():
            walk(c)
    walk(tab.f_prop_editor)
    return out


def _pick(cb, label):
    cb.set(label)
    cb.event_generate("<<ComboboxSelected>>")
    root.update_idletasks()


# ── 1. registration ────────────────────────────────────────────────────────
for typ in ("cutting", "bending"):
    assert "plunge_ref" in OP_PARAM_UNIVERSE[typ], typ
    assert "plunge_ref" in _DEFAULT_BASIC[typ], typ
print("plunge_ref registered for cutting/bending OK")

# ── 2. Bend: switch to machine zero converts, back restores ────────────────
_select(0)
cb = _combo("plunge_ref")
assert cb.get() == t("opt_ref_mandrel"), cb.get()
hint = "\n".join(l for l in _labels() if t("lbl_same_spot_hmi") in l)
# Negative side: typed 110 (canonical) is real -110 -> HMI 309.9
assert "X 309.90   Z 185.00" in hint and "X 359.90   Z 220.00" in hint, hint
_pick(cb, t("opt_ref_machine_zero"))
op = ops[0]
assert op["plunge_ref"] == "machine_zero", op
assert (op["plunge_start_x"], op["plunge_start_z"]) == (309.9, 185.0), op
assert (op["plunge_end_x"], op["plunge_end_z"]) == (359.9, 220.0), op
assert any(t("lbl_same_spot_cam") in l for l in _labels())
_pick(_combo("plunge_ref"), t("opt_ref_mandrel"))
assert op["plunge_ref"] == "mandrel"
assert (op["plunge_start_x"], op["plunge_start_z"]) == (110.0, 10.0), op
assert (op["plunge_end_x"], op["plunge_end_z"]) == (60.0, 45.0), op
print("bend: switching converts and switching back restores OK")

# ── 3. Point: absolute <-> machine zero converts ───────────────────────────
_select(1)
_pick(_combo("point_mode"), t("opt_point_machine_zero"))
op = ops[1]
assert op["point_mode"] == "machine_zero"
assert (op["point_x"], op["point_z"]) == (299.9, 255.0), op
_pick(_combo("point_mode"), t("opt_point_absolute"))
assert (op["point_x"], op["point_z"]) == (-120.0, 80.0), op
print("point: switching converts and switching back restores OK")

# ── 4. raw keys in every language ──────────────────────────────────────────
for lang in ("EN", "TR", "ES"):
    set_language(lang)
    _select(0)
    _pick(_combo("plunge_ref"), t("opt_ref_machine_zero"))
    assert ops[0]["plunge_ref"] == "machine_zero", lang
    _pick(_combo("plunge_ref"), t("opt_ref_mandrel"))
    assert ops[0]["plunge_ref"] == "mandrel", lang
    assert (ops[0]["plunge_start_x"], ops[0]["plunge_end_z"]) == (110.0, 45.0), lang
set_language("EN")
print("stored value is the raw key in EN/TR/ES OK")

root.destroy()
print("\nALL MACHINE-ZERO GUI CHECKS PASSED")
