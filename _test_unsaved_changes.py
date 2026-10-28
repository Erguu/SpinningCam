# -*- coding: utf-8 -*-
"""Unsaved-changes check, Save / Ctrl+S, questions before big changes (2026-10-28).

    §1  the fingerprint ignores what is not the program (camera, view
        switches, colours, language, machine settings, session keys)
    §2  it sees every program change: an op field, a new op, a pass
        override, the model, a process value; changing back = clean again
    §3  SpinningApp: no reference yet -> never "unsaved"; mark -> clean;
        edit -> unsaved; mark again -> clean; path kept / replaced
    §4  the real save_project -> load round trip gives the same fingerprint
    §5  the questions: Save / Don't save / Cancel return the right answer,
        the model window shows "Save, then change" only when unsaved
    §6  window logic: clean program = no question; Save that fails = stop;
        Ctrl+S without a file = Save As; with one = no file dialog
    §7  real shop programs: a full calculation + recipe changes nothing

Run:  run_tests.bat -k unsaved
"""
import copy
import glob
import json
import os
import sys
import tempfile
import tkinter as tk
import types

import unsaved_changes as u
from main import SpinningApp
from i18n import t

fails = 0


def check(cond, msg):
    global fails
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        fails += 1


def base_params():
    return {
        "operations": [{"type": "roughing", "enabled": True, "reach": 95.3,
                        "num_passes": 6}],
        "blank_radius": 150.0, "blank_radius_mode": "manual",
        "mandrel_rot_x": 90.0,
        # not the program:
        "cam_azimuth": 10.0, "camera_presets": [], "show_rapids": True,
        "ruler_x_start": 0.0, "pass_colors": {"a": 1}, "language": "EN",
        "_admin": False, "op_view_show_advanced": False,
        "changelog_seen_version": "1.0", "last_step_path": "C:/a.step",
    }


# §1 ──────────────────────────────────────────────────────────────────────
from machine_loader import MACHINE_PROFILE_KEYS
p0 = base_params()
f0 = u.fingerprint(p0, {}, "C:/a.step")
for key, val in (("cam_azimuth", 55.0), ("camera_presets", [1]), ("show_rapids", False),
                 ("ruler_x_start", 9.0), ("pass_colors", {"b": 2}), ("language", "TR"),
                 ("_admin", True), ("op_view_show_advanced", True),
                 ("changelog_seen_version", "9.9"), ("last_step_path", "C:/b.step"),
                 ("show_deformed_blank", True)):
    p = copy.deepcopy(p0)
    p[key] = val
    check(u.fingerprint(p, {}, "C:/a.step") == f0, f"§1 {key} is not the program")
mk = sorted(MACHINE_PROFILE_KEYS)[0]
p = copy.deepcopy(p0)
p[mk] = "changed-machine-value"
check(u.fingerprint(p, {}, "C:/a.step") == f0, f"§1 machine key {mk} is not the program")

# §2 ──────────────────────────────────────────────────────────────────────
p = copy.deepcopy(p0); p["operations"][0]["reach"] = 90.0
check(u.fingerprint(p, {}, "C:/a.step") != f0, "§2 an op field change is seen")
p = copy.deepcopy(p0); p["operations"].append({"type": "finishing"})
check(u.fingerprint(p, {}, "C:/a.step") != f0, "§2 a new op is seen")
check(u.fingerprint(p0, {0: {"x": 1}}, "C:/a.step") != f0, "§2 a pass override is seen")
check(u.fingerprint(p0, {}, "C:/b.step") != f0, "§2 a different model is seen")
p = copy.deepcopy(p0); p["blank_radius"] = 160.0
check(u.fingerprint(p, {}, "C:/a.step") != f0, "§2 a process value is seen")
p["blank_radius"] = 150.0
check(u.fingerprint(p, {}, "C:/a.step") == f0, "§2 changed back = same as saved")

# §3 ──────────────────────────────────────────────────────────────────────
app = types.SimpleNamespace(params=base_params(), gui_pass_overrides={},
                            step_file_path_global="C:/a.step",
                            project_path="", _saved_fingerprint=None)
for name in ("program_fingerprint", "mark_program_saved", "has_unsaved_changes"):
    setattr(app, name, types.MethodType(getattr(SpinningApp, name), app))
app.params["blank_radius"] = 1.0
check(not app.has_unsaved_changes(), "§3 before start-up is done: never 'unsaved'")
app.mark_program_saved()
check(not app.has_unsaved_changes() and app.project_path == "", "§3 start-up reference: clean, no file")
app.params["operations"][0]["num_passes"] = 7
check(app.has_unsaved_changes(), "§3 an edit makes it unsaved")
app.mark_program_saved("C:/p.ssp")
check(not app.has_unsaved_changes() and app.project_path == "C:/p.ssp", "§3 saved: clean, file name kept")
app.step_file_path_global = "C:/b.step"
check(app.has_unsaved_changes(), "§3 a model change makes it unsaved")
app.mark_program_saved()
check(app.project_path == "C:/p.ssp", "§3 mark without a path keeps the file name")

# §4 ──────────────────────────────────────────────────────────────────────
tmp = tempfile.mkdtemp()
ssp = os.path.join(tmp, "x.ssp")
app.save_project = types.MethodType(SpinningApp.save_project, app)
check(app.save_project(ssp) is True, "§4 save_project writes the file")
with open(ssp) as f:
    d = json.load(f)
ov = {int(k): v for k, v in d.get("overrides", {}).items()}
check(u.fingerprint(d["params"], ov, d["step"]) == app.program_fingerprint(),
      "§4 the saved file has the same fingerprint as the screen")
check(app.save_project(os.path.join(tmp, "no", "such", "dir", "x.ssp")) is False,
      "§4 a save that cannot write says False")

# §5 ──────────────────────────────────────────────────────────────────────
from ui.dialogs import unsaved_dialog
root = tk.Tk()
root.withdraw()
# A dialog that never closes must fail the run, not hang it.
root.after(60000, lambda: (print("FAIL  §5/§6 a window did not close (timeout)"), os._exit(1)))


def buttons_of(win):
    out = {}

    def walk(w):
        for c in w.winfo_children():
            if isinstance(c, tk.Button):
                out[c.cget("text")] = c
            walk(c)
    walk(win)
    return out


def answer_with(label, fn, *args):
    seen = {}

    def _click():
        wins = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
        seen["buttons"] = sorted(buttons_of(wins[-1]))
        if label is None:
            # the window's [x] (Escape needs keyboard focus, which a hidden
            # test window never gets)
            root.tk.call(wins[-1].protocol("WM_DELETE_WINDOW"))
        else:
            buttons_of(wins[-1])[label].invoke()
    root.after(150, _click)
    return fn(*args), seen.get("buttons", [])


r, _ = answer_with(t("uns_btn_save"), unsaved_dialog.ask_save, root, "x.ssp", "close")
check(r == "save", "§5 Save -> 'save'")
r, _ = answer_with(t("uns_btn_discard"), unsaved_dialog.ask_save, root, "x.ssp", "close")
check(r == "discard", "§5 Don't save -> 'discard'")
r, _ = answer_with(t("uns_btn_cancel"), unsaved_dialog.ask_save, root, "x.ssp", "close")
check(r is None, "§5 Cancel -> None")
r, _ = answer_with(None, unsaved_dialog.ask_save, root, "x.ssp", "close")
check(r is None, "§5 closing the window (x) -> None")
r, b = answer_with(t("mch_btn_change"), unsaved_dialog.ask_model_change,
                   root, "18", "20", 3, "blank 150", False, "x.ssp")
check(r == "change" and t("mch_btn_save_change") not in b, "§5 saved program: Change model / Cancel only")
r, b = answer_with(t("mch_btn_save_change"), unsaved_dialog.ask_model_change,
                   root, "18", "20", 3, "blank 150", True, "x.ssp")
check(r == "save" and t("mch_btn_change_nosave") in b, "§5 unsaved: 'Save, then change' offered")

# §6 ──────────────────────────────────────────────────────────────────────
from ui import main_window as mw
W = mw.SpinningCamWindow


class FakeWin:
    def __init__(self, dirty, path="", save_ok=True):
        self.app = types.SimpleNamespace(
            params={}, project_path=path, has_unsaved_changes=lambda: dirty,
            save_project=lambda p: save_ok, mark_program_saved=self._mark)
        self.saved_to, self.asked, self.lbl_info = None, 0, types.SimpleNamespace(config=lambda **k: None)

    def _mark(self, p=None):
        self.saved_to = p

    def _sync_all_fields(self):
        pass

    def _refresh_title(self):
        pass


for name in ("_ok_to_drop_program", "save_project_quick", "_save_to", "_program_name",
             "_start_dir"):
    setattr(FakeWin, name, getattr(W, name))

_real_ask = unsaved_dialog.ask_save
_real_err = mw.messagebox.showerror
_real_saveas = mw.filedialog.asksaveasfilename
try:
    calls = []
    unsaved_dialog.ask_save = lambda *a: calls.append(a) or "save"
    mw.messagebox.showerror = lambda *a, **k: None
    w = FakeWin(dirty=False)
    check(w._ok_to_drop_program("uns_why_close") is True and not calls, "§6 clean program: no question")
    w = FakeWin(dirty=True, path="C:/p.ssp")
    check(w._ok_to_drop_program("uns_why_close") is True and w.saved_to == "C:/p.ssp",
          "§6 Save -> saved to its own file, then go on")
    w = FakeWin(dirty=True, path="C:/p.ssp", save_ok=False)
    check(w._ok_to_drop_program("uns_why_close") is False, "§6 a failed save stops the close")
    unsaved_dialog.ask_save = lambda *a: "discard"
    check(FakeWin(dirty=True)._ok_to_drop_program("uns_why_open") is True, "§6 Don't save -> go on")
    unsaved_dialog.ask_save = lambda *a: None
    check(FakeWin(dirty=True)._ok_to_drop_program("uns_why_open") is False, "§6 Cancel -> stop")

    picked = []
    mw.filedialog.asksaveasfilename = lambda **k: picked.append(k) or "C:/new.ssp"
    W.save_project_action  # exists
    FakeWin.save_project_action = W.save_project_action
    w = FakeWin(dirty=True, path="C:/p.ssp")
    w.save_project_quick()
    check(not picked and w.saved_to == "C:/p.ssp", "§6 Ctrl+S with a file: no file dialog")
    w = FakeWin(dirty=True, path="")
    w.save_project_quick()
    check(len(picked) == 1 and w.saved_to == "C:/new.ssp", "§6 Ctrl+S without a file: Save As")
    mw.filedialog.asksaveasfilename = lambda **k: ""
    w = FakeWin(dirty=True, path="")
    check(w.save_project_quick() is False and w.saved_to is None, "§6 Save As cancelled: not saved")
finally:
    unsaved_dialog.ask_save = _real_ask
    mw.messagebox.showerror = _real_err
    mw.filedialog.asksaveasfilename = _real_saveas
root.destroy()

# §7 ──────────────────────────────────────────────────────────────────────
fixtures = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "golden", "fixtures", "*.ssp")))
if not fixtures:
    print("SKIP  §7 golden/fixtures not on this PC")
else:
    import golden_snapshot as g
    from path_generator import PathGenerator
    for f in fixtures:
        params, ov, step = g.load_program(f)
        mgr, _ = g.build_mandrel(params, g.resolve_step(step))
        a = u.fingerprint(params, ov, step)
        pg = PathGenerator()
        pg.calculate_paths(params, ov, mgr)
        pg.generate_gcode(params=params, for_recipe=True)
        check(u.fingerprint(params, ov, step) == a,
              f"§7 {os.path.basename(f)}: calculation + recipe leave it 'saved'")

print()
print("ALL PASS" if not fails else f"{fails} FAIL")
sys.exit(1 if fails else 0)
