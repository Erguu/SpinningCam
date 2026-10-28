# -*- coding: utf-8 -*-
"""Backup copies + crash recovery (autosave.py, 2026-10-28).

    §1  a backup is a normal .ssp + "backup_of"; same program as the screen
    §2  it never touches the program's own file; two in one second = two files
    §3  the newest 10 of each kind are kept; kinds do not push each other out
    §4  recovery: no marker = nothing; marker + copy from that session = the
        copy; marker but only older copies = nothing; normal close = nothing
    §5  10-minute timer: writes only with unsaved changes, once per state,
        not while a model loads; always schedules the next tick
    §6  recovery open: program gets its OWN name back and stays "unsaved";
        "No" opens nothing

Run:  run_tests.bat -k autosave
"""
import json
import os
import sys
import tempfile
import time
import types

import autosave as a
import unsaved_changes as u

fails = 0


def check(cond, msg):
    global fails
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        fails += 1


base = tempfile.mkdtemp()
params = {"operations": [{"type": "roughing", "reach": 95.3}], "blank_radius": 150.0}

# §1 ──────────────────────────────────────────────────────────────────────
own = os.path.join(base, "part 18.ssp")
with open(own, "w") as f:
    f.write("OWN FILE")
D = a.default_dir(base)
p1 = a.write_backup(D, "auto", params, {0: {"x": 1}}, "C:/m.step", own)
with open(p1) as f:
    d = json.load(f)
check(d["backup_of"] == own and a.backup_of(p1) == own, "§1 backup_of names the program's file")
ov = {int(k): v for k, v in d["overrides"].items()}
check(u.fingerprint(d["params"], ov, d["step"]) == u.fingerprint(params, {0: {"x": 1}}, "C:/m.step"),
      "§1 the copy is the same program as the screen")
check(os.path.basename(p1).startswith("auto_") and p1.endswith("_part 18.ssp"),
      "§1 file name: kind, time, program name")
check(not [n for n in os.listdir(D) if n.endswith(".tmp")], "§1 no half-written .tmp left")

# §2 ──────────────────────────────────────────────────────────────────────
with open(own) as f:
    check(f.read() == "OWN FILE", "§2 the program's own file is untouched")
now = time.time()
q1 = a.write_backup(D, "model", params, {}, "", "", now=now)
q2 = a.write_backup(D, "model", params, {}, "", "", now=now)
check(q1 != q2 and os.path.isfile(q1) and os.path.isfile(q2), "§2 two in the same second = two files")
check(a.backup_of(q1) == "" and q1.endswith("_program.ssp"), "§2 no file yet: backup_of empty, name 'program'")

# §3 ──────────────────────────────────────────────────────────────────────
b3 = tempfile.mkdtemp()
for i in range(14):
    a.write_backup(b3, "auto", params, {}, "", "x.ssp", now=now + i)
a.write_backup(b3, "model", params, {}, "", "x.ssp", now=now - 100)
autos = a.list_backups(b3, "auto")
check(len(autos) == a.KEEP, f"§3 {a.KEEP} auto copies kept (of 14)")
check(len(a.list_backups(b3, "model")) == 1, "§3 the model copy is not pushed out by auto copies")
check(autos[0][1] >= autos[-1][1], "§3 newest first")

# §4 ──────────────────────────────────────────────────────────────────────
b4 = tempfile.mkdtemp()
F4 = os.path.join(b4, "my backups")
check(a.find_recovery(b4) is None, "§4 first start ever: nothing to offer")
a.write_backup(F4, "auto", params, {}, "", "old.ssp", now=now - 3600)
os.utime(a.list_backups(F4)[0][0], (now - 3600, now - 3600))
started = a.start_session(b4, F4, now=now)
check(a.find_recovery(b4) is None, "§4 crashed before its first copy: older copies are not offered")
newer = a.write_backup(F4, "auto", params, {}, "", "new.ssp")
check(a.find_recovery(b4) == newer, "§4 crashed after a copy: that copy is offered (folder from the marker)")
F4b = os.path.join(b4, "moved")
a.start_session(b4, F4b, now=started)
newer2 = a.write_backup(F4b, "auto", params, {}, "", "new.ssp")
check(a.find_recovery(b4) == newer2, "§4 folder changed in Settings: the marker follows it")
a.end_session(b4)
check(a.find_recovery(b4) is None, "§4 closed normally: nothing offered")

# §4b settings ────────────────────────────────────────────────────────────
on, folder, mins, keep = a.settings({}, b4)
check((on, folder, mins, keep) == (True, a.default_dir(b4), 10, 10), "§4b defaults: on, program folder + autosave, 10 min, 10 copies")
on, folder, mins, keep = a.settings({"pref_backup_on": False, "pref_backup_dir": "  D:/x  ",
                                     "pref_backup_minutes": 0, "pref_backup_keep": "abc"}, b4)
check((on, folder, mins, keep) == (False, "D:/x", 1, 10), "§4b off / own folder / bad numbers clamped or defaulted")
check(a.check_folder(os.path.join(b4, "new", "deep")) == "", "§4b a new folder is created and writable")
blocker = os.path.join(b4, "afile")
open(blocker, "w").close()
check(a.check_folder(os.path.join(blocker, "sub")) != "", "§4b a folder under a FILE: says why")

# §5 + §6 ─────────────────────────────────────────────────────────────────
import tkinter as tk
from ui import main_window as mw
W = mw.SpinningCamWindow


class FakeWin:
    def __init__(self, base, dirty=True):
        self.dirty = dirty
        self.fp = "A"
        self.app = types.SimpleNamespace(
            params=params, gui_pass_overrides={}, step_file_path_global="",
            project_path="C:/p.ssp", _saved_fingerprint="x",
            get_base_path=lambda: base,
            has_unsaved_changes=lambda: self.dirty or self.app._saved_fingerprint == "recovered",
            program_fingerprint=lambda: self.fp)
        self.lbl_info = types.SimpleNamespace(config=lambda **k: None)
        self._last_backup_fp = None
        self._loading_model = False
        self._backup_after_id = None
        self.scheduled = 0
        self.opened = []

    def after(self, ms, fn):
        self.scheduled += 1
        self.last_ms = ms
        return "id%d" % self.scheduled

    def _refresh_title(self):
        pass

    def _open_project_path(self, path, announce=True):
        self.opened.append(path)
        return True


for name in ("_backup_tick", "_backup_busy", "_write_backup", "_offer_recovery"):
    setattr(FakeWin, name, getattr(W, name))

b5 = tempfile.mkdtemp()
w = FakeWin(b5, dirty=False)
w._backup_tick()
check(not a.list_backups(a.default_dir(b5)) and w.scheduled == 1, "§5 nothing unsaved: no copy, next tick scheduled")
w.dirty = True
w._backup_tick()
check(len(a.list_backups(a.default_dir(b5))) == 1, "§5 unsaved: one copy")
w._backup_tick()
check(len(a.list_backups(a.default_dir(b5))) == 1, "§5 same state again: no second copy")
w.fp = "B"
w._loading_model = True
w._backup_tick()
check(len(a.list_backups(a.default_dir(b5))) == 1, "§5 not while a model is loading")
w._loading_model = False
w._backup_tick()
check(len(a.list_backups(a.default_dir(b5))) == 2 and w.scheduled == 5, "§5 changed again: a new copy; every tick rescheduled")
check(w.last_ms == 10 * 60 * 1000, "§5 next tick in 10 minutes (default)")
w.app.params = dict(params, pref_backup_minutes=3, pref_backup_keep=2)
w.fp = "C"; w._backup_tick()
check(w.last_ms == 3 * 60 * 1000, "§5 Settings minutes are used")
w.fp = "D"; w._backup_tick()
check(len(a.list_backups(a.default_dir(b5), "auto")) == 2, "§5 Settings 'keep' is used")
w.app.params = dict(params, pref_backup_on=False)
n0, s0 = len(a.list_backups(a.default_dir(b5))), w.scheduled
w.fp = "E"; w._backup_tick()
check(len(a.list_backups(a.default_dir(b5))) == n0 and w.scheduled == s0,
      "§5 backups off: no copy, timer stops")
w.app.params = params

_real_yes, _real_info = mw.messagebox.askyesno, mw.messagebox.showinfo
try:
    mw.messagebox.showinfo = lambda *x, **k: None
    rec = a.write_backup(a.default_dir(b5), "auto", params, {}, "", "C:/shop/part 18.ssp")
    mw.messagebox.askyesno = lambda *x, **k: False
    w = FakeWin(b5, dirty=False)
    w._offer_recovery(rec)
    check(not w.opened, "§6 'No': nothing opened")
    mw.messagebox.askyesno = lambda *x, **k: True
    w._offer_recovery(rec)
    check(w.opened == [rec], "§6 'Yes': the copy is opened")
    check(w.app.project_path == "C:/shop/part 18.ssp", "§6 it gets the program's own name, not the backup's")
    check(w.app.has_unsaved_changes(), "§6 and stays 'unsaved' until saved")
finally:
    mw.messagebox.askyesno, mw.messagebox.showinfo = _real_yes, _real_info

print()
print("ALL PASS" if not fails else f"{fails} FAIL")
sys.exit(1 if fails else 0)
