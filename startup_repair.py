"""Startup repair: when the program cannot open, find the likely cause in
settings.json and offer to fix it.

Field report 2026-10-12: an operator's settings.json made the program crash
before its window appeared (a reverse pass with no projection, fixed in
path_generator). The operator cannot edit JSON, so the program now does it:

  1. The crash is caught in main_tk.py and handed to ``offer_repair``.
  2. The startup path calculation is re-run here on copies of the settings
     (``probe``). If it reproduces the crash, the switched-on operations are
     turned back on ONE BY ONE and every op that brings the crash back is left
     off. The operator is asked: "these ops are the likely cause - switch them
     off?" Nothing is deleted.
  3. If the operations are not the cause, or the program still does not start,
     the settings are reset to factory - but the operations are KEPT, switched
     off, together with the language and the license fields.
  4. If that still fails, the original settings.json is put back unchanged and
     the original error is shown.

Before ANY change the file is copied to settings_backup_<date>_<time>.json
beside it. Help > "Put my old settings back..." restores one of those.

The probe only covers the path calculation, which is where every startup crash
seen so far happened. A crash elsewhere skips step 2 and goes to step 3; the
real restart after each step is what decides whether the repair worked.
"""
import copy
import glob
import json
import os
import shutil
import time
import types

from logger_config import logger

BACKUP_PREFIX = "settings_backup_"

# Kept by the factory reset: the program itself (switched off), the
# operator's language and op presets, and every "_" field (license / customer).
_RESET_KEEP = ("operations", "language", "op_presets")

# Above this many switched-on ops the one-by-one search takes too long at a
# point where the operator is staring at nothing; go straight to "all off".
MAX_OPS_TO_SEARCH = 40


# ── File helpers ────────────────────────────────────────────────────────────
def settings_path(base):
    return os.path.join(base, "settings.json")


def read_settings(base):
    with open(settings_path(base), "r", encoding="utf-8") as f:
        return json.load(f)


def write_settings(base, data):
    with open(settings_path(base), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def make_backup(base):
    """Copy settings.json to settings_backup_<stamp>.json. Returns the path."""
    stamp = time.strftime("%Y-%m-%d_%H%M%S")
    dst = os.path.join(base, f"{BACKUP_PREFIX}{stamp}.json")
    n = 1
    while os.path.exists(dst):
        n += 1
        dst = os.path.join(base, f"{BACKUP_PREFIX}{stamp}_{n}.json")
    shutil.copy2(settings_path(base), dst)
    logger.info(f"[REPAIR] settings.json backed up to {dst}")
    return dst


def list_backups(base):
    """Backup files, newest first."""
    files = glob.glob(os.path.join(base, f"{BACKUP_PREFIX}*.json"))
    return sorted(files, key=os.path.getmtime, reverse=True)


def restore_backup(base, backup_file):
    shutil.copy2(backup_file, settings_path(base))
    logger.info(f"[REPAIR] settings.json restored from {backup_file}")


# ── What can be changed ─────────────────────────────────────────────────────
def enabled_ops(settings):
    return [i for i, op in enumerate(settings.get("operations") or [])
            if isinstance(op, dict) and op.get("enabled", True)]


def with_ops_off(settings, indices):
    out = copy.deepcopy(settings)
    for i in indices:
        out["operations"][i]["enabled"] = False
    return out


def reset_keep_ops(settings):
    """Factory settings, but the operations stay (all switched off)."""
    out = {k: copy.deepcopy(v) for k, v in settings.items()
           if k in _RESET_KEEP or k.startswith("_")}
    for op in out.get("operations") or []:
        if isinstance(op, dict):
            op["enabled"] = False
    return out


def op_name(settings, i):
    op = settings["operations"][i]
    return f"{i + 1}. {op.get('name') or op.get('type', 'roughing')}"


# ── Probe: re-run the startup calculation on a candidate ────────────────────
def probe(settings):
    """Run the startup path calculation on ``settings``.

    Returns None when it calculates, the exception when it does not. Mirrors
    SpinningApp.__init__: the same settings merge (load_settings, read from a
    temp folder) and calculate_paths against a fresh, empty mandrel - at
    startup the STEP is not loaded yet.
    """
    import tempfile
    from main import SpinningApp
    from mandrel_analyzer import MandrelManager
    from path_generator import PathGenerator
    with tempfile.TemporaryDirectory() as tmp:
        write_settings(tmp, settings)
        holder = types.SimpleNamespace(get_base_path=lambda: tmp)
        params = SpinningApp.load_settings(holder)
    params["calc_active"] = True
    try:
        PathGenerator().calculate_paths(params, {}, MandrelManager())
        return None
    except Exception as e:
        return e


def find_ops_to_switch_off(settings, probe_fn=None):
    """Which switched-on ops to turn off so the calculation works.

    Returns a list of op indices, or None when the ops are not the cause (the
    crash stays with every op off) or there are too many to search.

    Greedy, in program order: start with every op off, turn them back on one
    at a time, and leave off each one that brings the crash back. That keeps
    the most ops on - a reverse pass that only crashes in the company of the
    one before it is the one that goes, not both.
    """
    probe_fn = probe_fn or probe
    on = enabled_ops(settings)
    if not on:
        return None
    trial = with_ops_off(settings, on)
    if probe_fn(trial) is not None:
        return None
    if len(on) > MAX_OPS_TO_SEARCH:
        return list(on)
    off = []
    for i in on:
        trial["operations"][i]["enabled"] = True
        if probe_fn(trial) is not None:
            trial["operations"][i]["enabled"] = False
            off.append(i)
    return off


# ── The dialog flow, called from main_tk.py ─────────────────────────────────
_state = {"original": None, "steps": []}


def _ask(title, text, yes_no=True):
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    try:
        if yes_no:
            return messagebox.askyesno(title, text, parent=root)
        messagebox.showerror(title, text, parent=root)
        return False
    finally:
        root.destroy()


def _close_half_built_window():
    """The crashed SpinningCamWindow is a Tk root that never got destroyed."""
    try:
        import tkinter as tk
        root = getattr(tk, "_default_root", None)
        if root is not None:
            root.destroy()
    except Exception:
        pass


def offer_repair(base, error_text):
    """Called after the main window failed to build. Returns True when a fix was
    applied and the caller should try again, False to give up (re-raise)."""
    from i18n import t, set_language
    _close_half_built_window()
    try:
        current = read_settings(base)
    except Exception as e:
        logger.error(f"[REPAIR] settings.json unreadable: {e}")
        current = None
    if current is not None:
        set_language(current.get("language", "EN"))

    steps = _state["steps"]
    logger.error(f"[REPAIR] startup failed (attempt {len(steps) + 1}):\n{error_text}")

    if current is not None and _state["original"] is None:
        _state["original"] = make_backup(base)
    backup = _state["original"]

    # Step 1: the operations that cause it.
    if current is not None and not steps:
        try:
            off = find_ops_to_switch_off(current)
        except Exception as e:
            logger.error(f"[REPAIR] diagnosis failed: {e}")
            off = None
        if off:
            names = "\n".join("   " + op_name(current, i) for i in off)
            if _ask(t("repair_title"),
                    t("repair_ops").format(ops=names,
                                           backup=os.path.basename(backup))):
                write_settings(base, with_ops_off(current, off))
                steps.append("ops")
                logger.info(f"[REPAIR] switched off ops {[i + 1 for i in off]}")
                return True
            return False

    # Step 2: factory reset, the program kept (switched off).
    if current is not None and "reset" not in steps:
        if _ask(t("repair_title"),
                t("repair_reset").format(backup=os.path.basename(backup))):
            write_settings(base, reset_keep_ops(current))
            steps.append("reset")
            logger.info("[REPAIR] settings reset, operations kept (off)")
            return True
        if backup:
            restore_backup(base, backup)
        return False

    # Step 3: nothing helped - put the original back and say so.
    if backup:
        restore_backup(base, backup)
    _ask(t("repair_title"), t("repair_failed").format(err=error_text[-800:]),
         yes_no=False)
    return False
