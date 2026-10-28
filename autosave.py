# -*- coding: utf-8 -*-
"""Backup copies of the program (2026-10-28).

Three things:

* every N minutes (Settings, default 10), a copy of the program when it has
  unsaved changes (kind "auto");
* a copy just before a different model is loaded (kind "model");
* a "SoftSpinner is running" marker in the program folder. It is removed on
  a normal close, so a marker found at start-up means the last session
  ended without closing (crash, power cut, killed) - then the newest copy
  from that session is offered back. The marker names the backup folder of
  that session, so changing the folder in Settings does not lose it.

A backup NEVER overwrites the operator's own .ssp. It is a normal .ssp with
one extra key, ``backup_of`` (the program's own file, "" when it had none);
load_project ignores unknown keys, so a backup also opens by hand.
The newest ``keep`` copies of each kind are kept, older ones are deleted.

Settings keys (app preferences, never part of a program - see the "pref_"
prefix in unsaved_changes.py and main.load_project): ``pref_backup_on``,
``pref_backup_dir`` ("" = the default folder), ``pref_backup_minutes``,
``pref_backup_keep``.
"""
import json
import os
import re
import time

FOLDER = "autosave"
MARKER = "session_running.json"
MINUTES = 10                       # user, 2026-10-28: ten minutes
KEEP = 10
MINUTES_RANGE = (1, 240)
KEEP_RANGE = (1, 200)
KINDS = ("auto", "model")


def default_dir(base):
    return os.path.join(base, FOLDER)


def settings(params, base):
    """(on, folder, minutes, keep) from the settings, clamped to sane values."""
    def _int(key, dflt, lo, hi):
        try:
            return max(lo, min(hi, int(params.get(key, dflt))))
        except (TypeError, ValueError):
            return dflt
    folder = (params.get("pref_backup_dir") or "").strip() or default_dir(base)
    return (bool(params.get("pref_backup_on", True)), folder,
            _int("pref_backup_minutes", MINUTES, *MINUTES_RANGE),
            _int("pref_backup_keep", KEEP, *KEEP_RANGE))


def check_folder(folder):
    """"" when copies can be written there, else the reason."""
    try:
        os.makedirs(folder, exist_ok=True)
        probe = os.path.join(folder, ".write_test")
        with open(probe, "w") as f:
            f.write("x")
        os.remove(probe)
        return ""
    except OSError as e:
        return str(e)


def _stem(project_path):
    stem = os.path.splitext(os.path.basename(project_path or ""))[0] or "program"
    return re.sub(r'[<>:"/\\|?*]', "_", stem)


def write_backup(folder, kind, params, overrides, step, project_path, now=None, keep=KEEP):
    """Write one backup copy into ``folder``; returns its path (raises on a
    write error)."""
    assert kind in KINDS
    d = folder
    os.makedirs(d, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S", time.localtime(now or time.time()))
    path = os.path.join(d, f"{kind}_{stamp}_{_stem(project_path)}.ssp")
    n = 2
    while os.path.exists(path):            # two in the same second
        path = os.path.join(d, f"{kind}_{stamp}-{n}_{_stem(project_path)}.ssp")
        n += 1
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"params": params, "overrides": overrides, "step": step,
                   "backup_of": project_path or ""}, f)
    os.replace(tmp, path)                  # never a half-written copy
    prune(folder, kind, keep)
    return path


def list_backups(folder, kind=None):
    """Backups in ``folder``, newest first: [(path, mtime, kind)]."""
    d = folder
    try:
        names = os.listdir(d)
    except OSError:
        return []
    out = []
    for n in names:
        k = n.split("_", 1)[0]
        if not n.endswith(".ssp") or k not in KINDS or (kind and k != kind):
            continue
        p = os.path.join(d, n)
        try:
            out.append((p, os.path.getmtime(p), k))
        except OSError:
            pass
    out.sort(key=lambda r: r[1], reverse=True)
    return out


def prune(folder, kind, keep=KEEP):
    for p, _m, _k in list_backups(folder, kind)[keep:]:
        try:
            os.remove(p)
        except OSError:
            pass


def backup_of(path):
    """The program file a backup was made from ("" = it had none)."""
    try:
        with open(path) as f:
            return json.load(f).get("backup_of", "") or ""
    except Exception:
        return ""


# ── was the last session closed normally? ─────────────────────────────────

def start_session(base, folder, now=None):
    """Called at start-up AFTER find_recovery, and again when the backup
    folder changes (``now`` = the session's own start time then).
    Returns the start time."""
    now = now or time.time()
    with open(os.path.join(base, MARKER), "w") as f:
        json.dump({"started": now, "pid": os.getpid(), "dir": folder}, f)
    return now


def end_session(base):
    """Called on a normal close."""
    try:
        os.remove(os.path.join(base, MARKER))
    except OSError:
        pass


def find_recovery(base):
    """The newest backup made during a session that did not close normally,
    or None. A session that crashed before its first backup leaves nothing
    to offer (the older copies belong to sessions that closed normally)."""
    try:
        with open(os.path.join(base, MARKER)) as f:
            m = json.load(f)
        started = float(m.get("started", 0))
        folder = m.get("dir") or default_dir(base)
    except Exception:
        return None
    for p, mtime, _k in list_backups(folder):
        if mtime >= started:
            return p
        break
    return None
