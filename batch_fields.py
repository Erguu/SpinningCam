# -*- coding: utf-8 -*-
"""Which operation fields can be changed on many rows at once, and how.

Shared by the Batch window and quick batch ("change all selected", program
tab). Pure: no Tk, no app object.

User request 2026-10-16: Batch offered only 42 NUMBER fields; on/off boxes and
choice lists (direction, pass shape, tool, retract order...) were missing, and
Point rows were never offered at all. Now every field is offered, by kind:

    number   +=  /  =  /  ×=      (the original #67 modes)
    bool     = on / off
    choice   = one of a fixed list

NOT offered, on purpose:
    name          every row would get the same name
    pass_edits    per-PASS pins, hand-drawn exits, break points — they belong
                  to one pass of one row, not to a row
    anything not in the row type's field list (OP_PARAM_UNIVERSE) — a row only
    receives a field it actually has, the same rule the editor follows
    plunge_ref /  switching to or from Machine zero changes what the SAME
    machine_zero  numbers mean (hundreds of mm on a real machine). The editor
    (point_mode)  converts the numbers when you switch; a batch write would
                  not, so every selected row would jump. Editor only.

A locked row (pass_lock.py) is never written.
"""

NUMBER, BOOL, CHOICE = "number", "bool", "choice"

EXCLUDED = {"name", "plunge_ref"}

# On/off fields and the value a row has when the key is missing (what the
# editor shows). single_pass_sync and the conformal flag resolve through their
# own modules in the editor; their missing-key value is the plain default here.
BOOL_DEFAULTS = {
    "tool_change_simultaneous": False,
    "single_pass_sync": True,
    "no_retract_mandrel_end": False,
    "exit_bow_trim": True,
    "exit_mid_trim": True,
    "conformal_clearance_operation_specific": False,
    "approach_follow_surface": False,
    "reach_follow_blank": False,
    "progressive_angle_enabled": False,
    "progressive_reach_enabled": False,
    "back_pass_enabled": False,
    "back_pass_swapped": False,
    "start_from_last": False,
    "straight_line_mode": False,
    "point_rapid": True,
}

# Choice fields: stored values (NEVER the translated label — a program saved
# in one language must run in another) and the i18n key of each label (None =
# show the stored value). The lists mirror the editor's combo boxes in
# ui/tabs/program_tab.py; tool_id and speed_mode are filled at run time.
CHOICES = {
    "direction": [("forward", "opt_forward"), ("reverse", "opt_reverse")],
    "pass_shape": [("spline", None), ("linear_approach", None), ("linear_full", None)],
    "retract_motion": [("synchronized", "opt_point_sync"), ("x_first", "opt_point_x_first"),
                       ("z_first", "opt_point_z_first")],
    "point_motion": [("synchronized", "opt_point_sync"), ("x_first", "opt_point_x_first"),
                     ("z_first", "opt_point_z_first")],
    "tool_change_mode": [("global", "opt_tc_global"), ("absolute", "opt_tc_absolute"),
                         ("relative", "opt_tc_relative")],
    "tilt_mode": [("normal", "opt_tilt_normal"), ("interp", "opt_tilt_interp")],
    "point_mode": [("absolute", "opt_point_absolute"), ("surface", "opt_point_surface"),
                   ("relative", "opt_point_relative"), ("home", "opt_point_home")],
    "feed_mode": [("mm_min", None), ("mm_rev", None)],
    "speed_mode": None,      # path_generator.speed_mode_choices()
    "tool_id": None,         # the tool library on this computer
}
CHOICE_DEFAULTS = {
    "direction": "forward", "pass_shape": "spline", "retract_motion": "synchronized",
    "point_motion": "synchronized", "tool_change_mode": "global", "tilt_mode": "normal",
    "point_mode": "absolute", "feed_mode": "mm_min",
}


def kind(key):
    """NUMBER / BOOL / CHOICE, or None when the field is not batchable."""
    if key in EXCLUDED:
        return None
    if key in BOOL_DEFAULTS:
        return BOOL
    if key in CHOICES:
        return CHOICE
    return NUMBER


def choice_values(key, tool_ids=None):
    """[(stored value, i18n label key or None)] for a CHOICE field."""
    if key == "tool_id":
        return [(tid, None) for tid in (tool_ids or [])]
    if key == "speed_mode":
        try:
            from path_generator import speed_mode_choices
            return [(v, None) for v in speed_mode_choices()]
        except Exception:
            return [("RPM", None)]
    return list(CHOICES.get(key) or [])


def current_value(op, key, params=None):
    """What the editor shows for `key` on this row (missing key = default).

    The conformal flag is the one field whose missing-key value is NOT a
    constant: an untouched row follows the program-wide setting
    (path_generator.resolve_conformal). Reading it as plain False made Batch
    show "Off" on rows that run conformal, and skip them when set to Off —
    a silent no-op (check-up 2026-10-16).
    """
    if key == "conformal_clearance_operation_specific" and params is not None:
        from path_generator import resolve_conformal
        return bool(resolve_conformal(op, params))
    if key in op:
        return op[key]
    if key in BOOL_DEFAULTS:
        return BOOL_DEFAULTS[key]
    return CHOICE_DEFAULTS.get(key)


def options(op_types, universe_for, favourites=()):
    """Ordered batchable keys for rows of `op_types`.

    `favourites` (the fields ticked "Batch" in Customize View) come first, in
    their own order; the rest follow in field-list order. Every key appears
    once.
    """
    keys = []
    for ot in op_types:
        for k in universe_for(ot):
            if k not in keys and kind(k) is not None:
                keys.append(k)
    fav = [k for k in favourites if k in keys]
    return fav + [k for k in keys if k not in fav]


def compute_set(ops, indices, key, value, universe, is_locked=None, can_apply=None,
                params=None):
    """'Set to value' for any kind. -> (changes, skipped)

    changes[i] = (old, new); skipped[i] = 'na' (row has no such field) /
    'locked' / 'blocked' (can_apply refused, e.g. follow-blank with no blank) /
    A row that already has the value is not a skip — it is simply left out
    of `changes`.
    """
    changes, skipped = {}, {}
    for i in indices:
        op = ops[i]
        if key not in universe.get(op.get("type", "roughing"), ()):
            skipped[i] = "na"
            continue
        if is_locked is not None and is_locked(op):
            skipped[i] = "locked"
            continue
        if can_apply is not None and not can_apply(op, key, value):
            skipped[i] = "blocked"
            continue
        old = current_value(op, key, params)
        if old == value:
            continue
        changes[i] = (old, value)
    return changes, skipped


# ── quick batch: copy the fields that really changed ────────────────────────

_MISSING = object()


def snapshot(op, keys):
    """The row's values for `keys` (missing keys recorded as missing)."""
    import copy
    # The sentinel must NOT go through deepcopy: a copied object() is a new
    # object, so every empty field would read as "changed" forever.
    return {k: (copy.deepcopy(op[k]) if k in op else _MISSING) for k in keys}


def diff(before, op):
    """{key: new value or MISSING} for every key whose value changed.

    THIS is the guard against "the selected rows became clones": clicking away
    from a row re-saves EVERY field of the editor with its existing value, and
    only a real change shows up here.
    """
    out = {}
    for k, old in before.items():
        new = op.get(k, _MISSING)
        if new != old:
            out[k] = new
    return out


def is_missing(v):
    return v is _MISSING


def apply_changes(ops, targets, changes, universe, is_locked=None, can_apply=None):
    """Write `changes` ({key: value or MISSING}) to the rows at `targets`.

    -> (applied {row: [keys]}, skipped {row: [(key, reason)]}). A row only gets
    a field it has; locked rows get nothing. MISSING removes the key (the field
    was cleared — the row falls back to its default, like the editor does).
    """
    import copy
    applied, skipped = {}, {}
    for i in targets:
        if not (0 <= i < len(ops)):
            continue
        op = ops[i]
        uni = universe.get(op.get("type", "roughing"), ())
        if is_locked is not None and is_locked(op):
            skipped[i] = [(k, "locked") for k in changes]
            continue
        for k, v in changes.items():
            if kind(k) is None or k not in uni:
                skipped.setdefault(i, []).append((k, "na"))
                continue
            if v is not _MISSING and can_apply is not None and not can_apply(op, k, v):
                skipped.setdefault(i, []).append((k, "blocked"))
                continue
            if v is _MISSING:
                if k in op:
                    op.pop(k)
                    applied.setdefault(i, []).append(k)
            elif op.get(k, _MISSING) != v:
                op[k] = copy.deepcopy(v)
                applied.setdefault(i, []).append(k)
    return applied, skipped
