# -*- coding: utf-8 -*-
"""File > Settings (ui/dialogs/app_settings_dialog.py, 2026-10-28).

    §1  validate: good values pass; bad minutes / keep / backup folder /
        missing start folder each say what is wrong
    §2  "pref_" keys are this PC's: not saved into a .ssp, not a program
        change ("*")
    §3  the window: OK returns the values (numbers as numbers), Cancel
        returns None, "Show hidden warnings again" calls back at once
    §4  start folders: unset or gone = None (Windows' last folder, as
        before); set = that folder
    §5  hidden warnings: the reset clears every session "Don't show again"

Run:  run_tests.bat -k app_settings
"""
import json
import os
import sys
import tempfile
import tkinter as tk
import types

import autosave
import unsaved_changes as u
from i18n import t
from main import SpinningApp
from ui.dialogs import app_settings_dialog as d

fails = 0


def check(cond, msg):
    global fails
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        fails += 1


base = tempfile.mkdtemp()
good = {"pref_backup_on": True, "pref_backup_dir": "", "pref_backup_minutes": "10",
        "pref_backup_keep": "10", "pref_start_dir_project": "",
        "pref_start_dir_model": base, "pref_start_dir_export": ""}

# §1 ──────────────────────────────────────────────────────────────────────
check(d.validate(good, base) == "", "§1 good values pass")
for key, val, what in (("pref_backup_minutes", "0", "minutes 0"),
                       ("pref_backup_minutes", "2.5", "minutes 2.5"),
                       ("pref_backup_minutes", "999", "minutes 999"),
                       ("pref_backup_keep", "", "keep empty"),
                       ("pref_start_dir_export", os.path.join(base, "nope"), "missing start folder")):
    check(d.validate(dict(good, **{key: val}), base) != "", f"§1 {what} is refused")
blocker = os.path.join(base, "afile")
open(blocker, "w").close()
bad_dir = dict(good, pref_backup_dir=os.path.join(blocker, "sub"))
check(d.validate(bad_dir, base) != "", "§1 unwritable backup folder is refused")
check(d.validate(dict(bad_dir, pref_backup_on=False), base) == "",
      "§1 ... but not checked while backups are off")

# §2 ──────────────────────────────────────────────────────────────────────
params = {"operations": [{"type": "roughing"}], "blank_radius": 150.0}
f0 = u.fingerprint(params, {}, "")
p2 = dict(params, pref_backup_dir="D:/x", pref_backup_minutes=3, pref_start_dir_model="D:/m")
check(u.fingerprint(p2, {}, "") == f0, "§2 Settings changes are not a program change")
app = types.SimpleNamespace(params=p2, gui_pass_overrides={}, step_file_path_global="")
app.save_project = types.MethodType(SpinningApp.save_project, app)
ssp = os.path.join(base, "p.ssp")
app.save_project(ssp)
with open(ssp) as f:
    saved = json.load(f)["params"]
check(not [k for k in saved if k.startswith("pref_")] and saved.get("blank_radius") == 150.0,
      "§2 a saved .ssp carries no Settings, the program is complete")

# §3 ──────────────────────────────────────────────────────────────────────
root = tk.Tk()
root.withdraw()
root.after(60000, lambda: (print("FAIL  §3 a window did not close (timeout)"), os._exit(1)))


def widgets(w, cls):
    out = []
    for c in w.winfo_children():
        if isinstance(c, cls):
            out.append(c)
        out.extend(widgets(c, cls))
    return out


def run_dialog(action):
    calls = []

    def _go():
        win = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)][-1]
        action(win, calls)
    root.after(200, _go)
    r = d.ask(root, {"pref_backup_minutes": 10}, base,
              on_reset_messages=lambda: calls.append("reset"), language="EN")
    return r, calls


def _set_and_ok(win, calls):
    entries = widgets(win, tk.Entry)
    # order: backup folder, minutes, keep, 3 start folders
    entries[1].delete(0, "end"); entries[1].insert(0, "25")
    entries[2].delete(0, "end"); entries[2].insert(0, "4")
    entries[4].insert(0, base)
    btn = {b.cget("text"): b for b in widgets(win, tk.Button)}
    btn[t("set_messages_reset")].invoke()
    btn["OK"].invoke()


r, calls = run_dialog(_set_and_ok)
check(r is not None and r["pref_backup_minutes"] == 25 and r["pref_backup_keep"] == 4,
      "§3 OK returns the numbers as numbers")
check(r is not None and r["pref_start_dir_model"] == base and r["pref_backup_on"] is True,
      "§3 OK returns the start folder and the switch")
check(calls == ["reset"], "§3 'Show hidden warnings again' acts at once")
check(sorted(r) == sorted(list(good) + ["language"]), "§3 only 'pref_' keys + language come back")
check(r["language"] == "EN", "§3 language unchanged = the current one")


def _cancel(win, calls):
    {b.cget("text"): b for b in widgets(win, tk.Button)}[t("uns_btn_cancel")].invoke()


def _pick_tr(win, calls):
    rb = [b for b in widgets(win, tk.Radiobutton) if b.cget("value") == "TR"]
    rb[0].invoke()
    {b.cget("text"): b for b in widgets(win, tk.Button)}["OK"].invoke()


r, _ = run_dialog(_pick_tr)
check(r is not None and r["language"] == "TR", "§3 language picked in Settings comes back")

r, _ = run_dialog(_cancel)
check(r is None, "§3 Cancel returns None")

# §4 + §5 ─────────────────────────────────────────────────────────────────
from ui import main_window as mw
W = mw.SpinningCamWindow
fake = types.SimpleNamespace(app=types.SimpleNamespace(params={}))
fake._start_dir = types.MethodType(W._start_dir, fake)
check(fake._start_dir("model") is None, "§4 not set: None (Windows' last folder)")
fake.app.params["pref_start_dir_model"] = os.path.join(base, "gone")
check(fake._start_dir("model") is None, "§4 folder gone: None")
fake.app.params["pref_start_dir_model"] = base
check(fake._start_dir("model") == base, "§4 set: that folder")

fake._HIDDEN_MESSAGE_FLAGS = W._HIDDEN_MESSAGE_FLAGS
for fl in W._HIDDEN_MESSAGE_FLAGS:
    setattr(fake, fl, True)
W._reset_hidden_messages(fake)
check(all(getattr(fake, fl) is False for fl in W._HIDDEN_MESSAGE_FLAGS),
      "§5 every session 'Don't show again' is cleared")
import inspect
src = inspect.getsource(mw)
used = set(__import__("re").findall(r"self\.(_\w+_suppressed)\s*=\s*True", src))
check(used <= set(W._HIDDEN_MESSAGE_FLAGS), f"§5 the reset knows every suppress flag ({sorted(used)})")
root.destroy()

print()
print("ALL PASS" if not fails else f"{fails} FAIL")
sys.exit(1 if fails else 0)
