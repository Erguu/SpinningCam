# -*- coding: utf-8 -*-
"""Has the program changed since it was last saved or opened? (2026-10-28)

The answer is a fingerprint of what ``SpinningApp.save_project`` writes,
minus everything that is not the PROGRAM:

* machine-profile keys - load_project does not take them from a .ssp, and the
  Machine tab saves them to the machine profile on its own;
* how this operator looks at the screen - camera, view switches, rulers,
  colours, language, panel widths, session/licence bookkeeping.

No edit has to report itself: a change is found by comparing fingerprints, so
a new field or a new tab is covered without touching this file. The exclusion
list errs on the safe side - a key missing from it gives an extra "*" (one
question too many), never a lost change.
"""
import hashlib
import json

# Exact keys that are not part of the program.
NOT_PROGRAM_KEYS = frozenset({
    "camera", "camera_presets", "saved_camera_pos", "last_scroll_val",
    "language", "app_version", "changelog_seen_version",
    "sidebar_width", "op_view_show_advanced", "pass_colors",
    "pdf_param_selection", "calibration_last_session", "velocity_color_mode",
    "show_advanced_sliders", "show_visual_sliders", "calc_active",
    "last_step_path",              # the program's model is the "step" entry
    "op_presets",                  # the operation library, shared by all programs
})
# Key prefixes that are not part of the program: camera, 3D/2D view switches,
# rulers, "_" session/licence entries (_admin, _customer_name, ...) and
# "pref_" = the Settings menu (backup copies, start folders).
NOT_PROGRAM_PREFIXES = ("cam_", "show_", "ruler_", "_", "pref_")


def _is_program_key(key, machine_keys):
    if key in machine_keys or key in NOT_PROGRAM_KEYS:
        return False
    return not any(key.startswith(p) for p in NOT_PROGRAM_PREFIXES)


def program_content(params, overrides, step_path):
    """The part of the app state that makes up the program."""
    from machine_loader import MACHINE_PROFILE_KEYS
    mk = set(MACHINE_PROFILE_KEYS)
    return {
        "params": {k: v for k, v in (params or {}).items() if _is_program_key(k, mk)},
        "overrides": {str(k): v for k, v in (overrides or {}).items()},
        "step": step_path or "",
    }


def fingerprint(params, overrides, step_path):
    """A short text that changes whenever the program changes."""
    blob = json.dumps(program_content(params, overrides, step_path),
                      sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()
