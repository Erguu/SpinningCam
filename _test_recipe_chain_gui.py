"""Widget smoke test for the recipe chain (2026-12-10).

_test_recipe_chain.py proves the files are right. This proves the operator can
reach it:

* Machine ▸ PLC has the "split over several slots" box and the two retract
  fields; they follow PLC mode / the box; the settings are MACHINE keys and
  default OFF.
* The export window plans, lets a split be moved, re-plans the rest, refuses a
  slot count that does not fit, and remembers a saved split.
"""
import tkinter as tk
from tkinter import ttk
from unittest.mock import MagicMock

from i18n import set_language, t
from machine_adapter import StandardTwoAxisSpinningAdapter
from machine_loader import MACHINE_PROFILE_KEYS
from ui.tabs.machine_tab import MachineTab

fails = 0


def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1


set_language("EN")
root = tk.Tk()
# Key events reach only a mapped, focused widget: off-screen, not withdrawn.
root.geometry("+-3000+-3000")
written = {}
app = MagicMock()
app.params = {"plc_mode": True, "plc_auto_tune": False, "plc_target_lines": 1000,
              "plc_pass_markers": False, "plc_tolerance": 0.5, "plc_exit_tolerance": 0.5,
              "plc_chain": False}
app.active_adapter = StandardTwoAxisSpinningAdapter()
app._calc_running = False


def _on_param_change(key, value, mode="none"):
    written[key] = value
    app.params[key] = value


app.on_param_change = _on_param_change
helper = MagicMock()
helper.bind_tooltip = lambda *a, **k: None
helper.register_param_var = lambda *a, **k: None
frame = ttk.Frame(root)
frame.pack()
try:
    MachineTab(frame, app, helper)
    built = True
except Exception as e:
    built = False
    print("   tab build raised:", repr(e))
check(built, "the Machine tab builds with the chain box in it")


def walk(w, out):
    for c in w.winfo_children():
        out.append(c)
        walk(c, out)
    return out


widgets = walk(frame, [])
boxes = [w for w in widgets if isinstance(w, ttk.Checkbutton)
         and str(w.cget("text")) == t("cb_plc_chain")]
check(len(boxes) == 1, f"one chain checkbox (found {len(boxes)})")
labels = [w for w in widgets if isinstance(w, tk.Label)
          and str(w.cget("text")) in (t("lbl_plc_chain_rx"), t("lbl_plc_chain_rz"))]
check(len(labels) == 2, "two retract fields")
entries = [w for lab in labels for w in lab.master.winfo_children()
           if isinstance(w, ttk.Entry)]
if boxes and len(entries) == 2:
    box = boxes[0]
    check(all(str(e.cget("state")) == "disabled" for e in entries),
          "retract fields are off while the box is off")
    box.invoke()
    check(written.get("plc_chain") is True, "ticking writes plc_chain=True")
    check(all(str(e.cget("state")) != "disabled" for e in entries),
          "retract fields come on with the box")
    e = entries[0]
    root.update()
    e.focus_force(); root.update()
    e.delete(0, "end"); e.insert(0, "-15")
    e.event_generate("<Return>"); root.update()
    check(written.get("plc_chain_retract_x") == 15.0, "a typed sign is dropped (distance only)")
    e.delete(0, "end"); e.insert(0, "0")
    e.event_generate("<Return>"); root.update()
    check(written.get("plc_chain_retract_x") == 15.0 and e.get() == "15.0",
          "0 is refused (a zero-length move), the old value comes back")
    box.invoke()

import re as _re, pathlib as _pl
src = _pl.Path("main.py").read_text(encoding="utf-8")
m = _re.search(r'"plc_chain":\s*(\w+)', src)
check(m is not None and m.group(1) == "False", "default OFF")
for k in ("plc_chain", "plc_chain_retract_x", "plc_chain_retract_z"):
    check(k in MACHINE_PROFILE_KEYS, f"{k} is a machine key")
check("plc_chain_export" not in MACHINE_PROFILE_KEYS,
      "the slot/split choices stay with the program")

# ── the export window ─────────────────────────────────────────────────────────
import recipe_chain as rc
from recipe_to_scl import GCodeToSCLConverter
from _test_recipe_chain import program  # noqa: E402  (synthetic program)

conv = GCodeToSCLConverter()
conv.parse_gcode(program())
prog = rc.ChainProgram(conv.lines, conv.boundaries, False)
CAP = 120
NEED = prog.stages_needed(CAP)
calls = []


def compute(slots):
    calls.append(slots)
    return {"program": prog, "lines": len(conv.lines), "status": "manual",
            "tolerance": 0.5, "message": "", "warning": ""}


from ui.dialogs import recipe_chain_dialog as rcd

seen = {}


def drive(dlg):
    combos = [w for w in walk(dlg, []) if isinstance(w, ttk.Combobox)]
    seen["combos"] = len(combos)
    seen["ok_state"] = str(dlg.btn_ok.cget("state"))
    auto_first = dlg._splits[0]
    # move the first split one option earlier
    opts = prog.options(CAP, NEED + 1, None, 0)
    target = opts[0]
    dlg._pick(0, target)
    seen["moved"] = dlg._splits[0] is target
    seen["rest_fits"] = all(c <= CAP for c in prog.stage_costs(dlg._splits))
    seen["auto_first"] = auto_first
    # too few slots: OK disabled
    dlg.var_slots.set(str(NEED - 1))
    dlg._recompute()
    seen["nofit_state"] = str(dlg.btn_ok.cget("state"))
    dlg.var_slots.set(str(NEED + 1))
    dlg._recompute()
    seen["kept_move"] = dlg._splits[0] is target
    dlg._ok()


orig_init = rcd.RecipeChainDialog.wait_window


def patched_wait(self, w=None):
    self.after(50, lambda: drive(self))
    return orig_init(self, w)


rcd.RecipeChainDialog.wait_window = patched_wait
dlg = rcd.RecipeChainDialog(root, compute, CAP, title="ProductA", first_slot=6,
                            slots=NEED + 1)
res = dlg.result
check(seen.get("combos") == NEED - 1, f"one drop-down per split ({seen.get('combos')})")
check(seen.get("ok_state") == "normal", "OK is enabled when it fits")
check(seen.get("moved") and seen.get("rest_fits"), "moving a split re-plans the rest within the slot")
check(seen.get("nofit_state") == "disabled", "too few slots: OK is disabled")
check(seen.get("kept_move"), "the moved split survives a slot-count change")
check(res is not None and res["first_slot"] == 6 and res["title"] == "ProductA",
      "result carries the first slot and the name")
check(calls == sorted(set(calls), key=calls.index), "compute is cached per slot count")

# a saved split comes back
saved = [res["splits"][0].key]
seen.clear()


def drive2(dlg):
    seen["first"] = dlg._splits[0].key
    dlg._cancel()


def patched_wait2(self, w=None):
    self.after(50, lambda: drive2(self))
    return orig_init(self, w)


rcd.RecipeChainDialog.wait_window = patched_wait2
dlg = rcd.RecipeChainDialog(root, compute, CAP, title="P", first_slot=1,
                            slots=NEED + 1, saved_splits=saved)
check(seen.get("first") == saved[0], "a saved split is offered again")
check(dlg.result is None, "cancel returns None")

import i18n
missing = [k for k in i18n.STRINGS if (k.startswith("dlg_chain") or k.startswith("msg_chain")
                                       or "plc_chain" in k)
           and not all(i18n.STRINGS[k].get(l) for l in ("EN", "TR", "ES"))]
check(not missing, f"chain strings translated in EN/TR/ES {missing}")

root.destroy()
print()
print("ALL PASS" if fails == 0 else f"{fails} FAILURES")
raise SystemExit(1 if fails else 0)
