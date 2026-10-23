# -*- coding: utf-8 -*-
"""Pass lock: freeze what an operation sends to the PLC.

WHY THIS EXISTS (user, 2026-10-16)

PLC mode thins every pass with ONE shared tolerance, and auto-tune picks that
tolerance from the line budget of the WHOLE program. Turning half the passes
off frees lines, the tolerance drops, and the passes that are still on get
more points — their curves change although nobody touched them. An operator
who tested passes 1-10 could not trust them to stay the same while working on
11-20. A CAM program has to be deterministic.

WHAT A LOCK IS

`op["lock"]` holds a snapshot taken when the operator locks the row:

    op     the operation's own settings at lock time (feeds, tool, ...)
    paths  the EXACT points that went to the recipe for each of its passes —
           after thinning, in the machine X frame, BEFORE the post-processor
           transform (so a new machine origin still applies; it moves the
           coordinates, not the part)
    point  for a Point op: the resolved target (it has no toolpath)
    inputs the global settings the pass depended on, kept only to NAME a
           cause when the lock goes out of date

On the recipe path (`generate_gcode(for_recipe=True)`) the emitter uses the
snapshot instead of the freshly calculated pass. Nothing else in the program —
another pass, the tolerance, auto-tune, on/off — can change it. The moves
BETWEEN passes (retract, approach, tool change) are still calculated, so they
keep connecting to whatever comes before and after.

The .nc export is NOT locked. It is the full-resolution reference and never
goes to the PLC (`main.py save_gcode` forces plc_mode off for it).

OUT OF DATE ("stale")

A lock is out of date when the pass, unlocked, would now come out different:
the current full-resolution path no longer runs through the frozen points, the
pass count changed, or the row's own settings were changed by something. This
is MEASURED, not guessed from a list of inputs: every thinned point lies on the
full path it was thinned from (measured on all 7 golden programs: max distance
0.0 mm), so "frozen points still on today's path" is an exact test.
User decision 2026-10-16: an out-of-date lock WARNS but export is allowed.

Pure module: no Tk, no app object.
"""
import copy
import datetime

import numpy as np

LOCK_KEY = "lock"
LOCK_VERSION = 1

# A frozen point further than this from today's path means the pass moved.
# Far above float noise (the measured deviation is 0.0) and far below anything
# a machine could notice.
SHAPE_TOL_MM = 0.01

# Op keys that are not "settings of the pass": changing them never changes
# what the pass does, so they must not make a lock go out of date.
_NOT_SETTINGS = ("lock", "enabled", "name")

# Global settings recorded at lock time. Used ONLY to name a likely cause in
# the out-of-date message; whether the lock is out of date is decided by the
# geometry. Keys absent from params are simply not recorded.
INPUT_KEYS = (
    "last_step_path",
    "final_part_thickness_on_mandrel",
    "blank_radius",
    "blank_z_shift",
    "shell_thickness",
    "safety_clearance_roller_to_part",
    "mandrel_pos_x_offset",
    "mandrel_pos_z_offset",
    "mandrel_rot_x",
    "mandrel_rot_y",
    "mandrel_rot_z",
    "roller_positive_x_side",
)


def is_locked(op):
    return isinstance(op, dict) and isinstance(op.get(LOCK_KEY), dict)


def settings_of(op):
    """The op's own settings, without the keys that never change the pass."""
    return {k: copy.deepcopy(v) for k, v in op.items() if k not in _NOT_SETTINGS}


def without_lock(op):
    """A deep copy of `op` with no lock — for copies, presets and the library.

    A lock describes ONE row at ONE place in ONE program. A copy of it is a new
    row the operator has not tested, so it must start unlocked.
    """
    out = copy.deepcopy(op)
    out.pop(LOCK_KEY, None)
    return out


def path_owners(path_gen):
    """Toolpath index → op ROW index, as recorded by calculate_paths.

    NOT `_path_op_map` matched by identity: the window's calculation runs on a
    DEEPCOPY of params (main.py calculate_async), so its op dicts are never the
    rows on screen. That mistake made every pass row "skipped" in the real app
    while all headless tests (which calculate on the live params) passed.
    Falls back to the dicts only for an engine that predates `_path_op_idx`.
    """
    idx = getattr(path_gen, "_path_op_idx", None)
    m = getattr(path_gen, "_path_op_map", None) or []
    if idx is not None and len(idx) == len(m):
        return list(idx)
    return m


def op_path_indices(owners, ops):
    """{op index: [toolpath indices]}.

    `owners` is path_owners(path_gen): row indices (ints). A list of op dicts
    is still accepted (matched by identity) for old callers and tests.
    """
    pos = {id(o): i for i, o in enumerate(ops or [])}
    n = len(ops or [])
    out = {}
    for j, o in enumerate(owners or []):
        i = o if isinstance(o, int) else pos.get(id(o))
        if i is not None and 0 <= i < n:
            out.setdefault(i, []).append(j)
    return out


def _inputs(params):
    out = {}
    for k in INPUT_KEYS:
        if k in params:
            v = params.get(k)
            if k == "last_step_path":
                import os
                v = os.path.basename(str(v or ""))
            out[k] = v
    return out


def _as_rows(path):
    return [[float(c) for c in pt] for pt in np.asarray(path, dtype=float)]


def make_lock(op, params, paths=None, point=None, tolerance=None):
    """The snapshot dict to store in op[LOCK_KEY].

    `paths` are this op's recipe paths (decimated if PLC mode), `point` the
    resolved target of a Point op. JSON-safe: it is saved inside the .ssp.
    """
    return {
        "v": LOCK_VERSION,
        "when": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "op": settings_of(op),
        "paths": [_as_rows(p) for p in (paths or [])],
        "point": ([float(c) for c in point] if point is not None else None),
        "tol": (float(tolerance) if tolerance is not None else None),
        "inputs": _inputs(params),
    }


def emit_op(op):
    """The op the emitter should use: the frozen settings when locked.

    `enabled` comes from the live row — switching a locked row off is exactly
    what the lock is for. The lock itself rides along so the emitter can reach
    the frozen point/paths through the same dict.
    """
    if not is_locked(op):
        return op
    out = dict(op[LOCK_KEY].get("op") or {})
    out["enabled"] = op.get("enabled", True)
    if op.get("name"):
        out["name"] = op["name"]
    out[LOCK_KEY] = op[LOCK_KEY]
    return out


def apply_to_paths(paths, path_op_map, ops):
    """Swap each locked op's passes for its frozen points.

    Returns (new path list, {op index: applied?}). A lock whose pass count no
    longer matches is NOT applied — splicing a different number of passes would
    shift every later pass onto the wrong operation. `check()` reports it.
    """
    out = list(paths)
    applied = {}
    for i, idxs in op_path_indices(path_op_map, ops).items():
        op = ops[i]
        if not is_locked(op):
            continue
        frozen = op[LOCK_KEY].get("paths") or []
        if len(frozen) != len(idxs):
            applied[i] = False
            continue
        for j, fp in zip(idxs, frozen):
            out[j] = np.asarray(fp, dtype=float)
        applied[i] = True
    return out, applied


def lock_applies(op, path_op_map, ops):
    """True when the emitter will really use this op's frozen settings.

    Mirrors apply_to_paths: a path op whose pass count changed falls back to the
    live op AND its live paths together, never one without the other.
    """
    if not is_locked(op):
        return False
    try:
        i = next(k for k, o in enumerate(ops) if o is op)
    except StopIteration:
        return False
    if op.get("type") == "point":
        return op[LOCK_KEY].get("point") is not None
    idxs = op_path_indices(path_op_map, ops).get(i, [])
    return len(idxs) == len(op[LOCK_KEY].get("paths") or [])


# ── taking a lock ───────────────────────────────────────────────────────────

def recipe_params(path_gen, params):
    """The params an SCL export would build the recipe with RIGHT NOW.

    With auto-tune on, the export fits the tolerance to the line budget first;
    a lock must freeze the passes as THAT file would carry them, or the operator
    locks something other than what they just ran. Mirrors the fit in
    `export_scl_action` (same target, floor and marker counting). An
    out-of-budget or clearance-limited fit is used as is: the export would ask,
    but it would ship this same tolerance if the operator says yes.
    """
    p = dict(params)
    if not (p.get("plc_mode") and p.get("plc_auto_tune")):
        return p
    from export_manager import ExportManager
    target = int(p.get("plc_target_lines", 1000) or 1000)
    floor = path_gen.measure_min_clearance(path_gen.last_calculated_paths, p)
    markers = bool(p.get("plc_pass_markers", False))
    res = ExportManager.auto_fit_plc_tolerance(path_gen, p, target, floor,
                                               emit_pass_markers=markers)
    tol = res.get("tolerance")
    if tol is not None:
        p["plc_tolerance"] = tol
        p["plc_exit_tolerance"] = tol
    return p


def recipe_paths(path_gen, p):
    """The point lists generate_gcode(params=p, for_recipe=True) would emit.

    Computed directly — the same two steps generate_gcode takes (decimate in
    PLC mode, then swap in existing locks) — instead of reading
    `path_gen.last_plc_paths` after an emission. Nothing shared is read back,
    so the window may run its own generate_gcode (SCL inspector) while a lock
    is computed in the background. `_test_pass_lock.py` §2 compares the frozen
    passes against real emitted lines, so a drift between the two is caught.
    """
    if p.get("plc_mode"):
        tol = float(p.get("plc_tolerance", 0.5))
        paths = path_gen.decimate_all_paths(
            tol, float(p.get("plc_exit_tolerance", tol)),
            float(p.get("mandrel_pos_x_offset", 0.0)), params=p)
    else:
        paths = list(path_gen.last_calculated_paths or [])
    ops = p.get("operations") or []
    if any(is_locked(o) for o in ops):
        paths, _ = apply_to_paths(paths, path_owners(path_gen), ops)
    return list(paths)


def compute_locks(path_gen, params, indices):
    """The lock snapshots for `indices`, WITHOUT writing them. -> (locks, skipped)

    locks = {op index: lock dict}. Slow with auto-tune (a full tolerance fit,
    ~4 s on an 80-row program) — the window runs it in a background thread and
    applies the result on the UI thread. The toolpaths must be current and no
    calculation may run meanwhile (the caller holds the calc flag).
    """
    ops = params.get("operations") or []
    todo = [i for i in indices
            if 0 <= i < len(ops) and ops[i].get("enabled", True) and not is_locked(ops[i])]
    skipped = [i for i in indices if i not in todo]
    if not todo:
        return {}, skipped
    p = recipe_params(path_gen, params)
    paths = recipe_paths(path_gen, p)
    by_op = op_path_indices(path_owners(path_gen), ops)
    targets = path_gen.current_point_targets(params)
    tol = float(p.get("plc_tolerance", 0.5)) if p.get("plc_mode") else None
    locks = {}
    for i in todo:
        op = ops[i]
        if op.get("type") == "point":
            tgt = targets.get(i)
            if tgt is None:
                skipped.append(i)
                continue
            locks[i] = make_lock(op, params, point=tgt)
        else:
            idxs = by_op.get(i, [])
            if not idxs or max(idxs) >= len(paths):
                skipped.append(i)
                continue
            locks[i] = make_lock(op, params, paths=[paths[j] for j in idxs], tolerance=tol)
    return locks, sorted(skipped)


def lock_ops(path_gen, params, indices):
    """Lock the operations at `indices`. Returns (locked, skipped) index lists.

    compute_locks + write, in one call (tests, headless use). A row that is
    switched off, already locked, or has nothing to freeze is skipped.
    """
    locks, skipped = compute_locks(path_gen, params, indices)
    ops = params.get("operations") or []
    for i, lk in locks.items():
        ops[i][LOCK_KEY] = lk
    return sorted(locks), skipped


def relock_for_new_model(path_gen, params, indices):
    """Re-take the locks at `indices` from the CURRENT calculation, which must
    already be on the new mandrel. -> (relocked, unlocked) index lists.

    User decision 2026-10-24: on a new STEP the operator may let a locked row's
    passes follow the new mandrel surface (its clearance) while everything the
    row was tested with stays: its settings (they are locked, so unchanged) and
    its PLC tolerance. Without this a locked row sends the OLD model's points.

    The tested tolerance is reused when the lock has one and PLC mode is on, so
    auto-tune does not refit it from the new program's line budget. A row that
    cannot be recalculated now — switched off, or nothing to freeze — is
    UNLOCKED rather than left sending the old model's points.
    """
    ops = params.get("operations") or []
    todo = [i for i in indices if 0 <= i < len(ops) and is_locked(ops[i])]
    on = [i for i in todo if ops[i].get("enabled", True)]
    # The rows to re-take must not swap their own OLD points back in
    # (recipe_paths applies every existing lock).
    view_ops = list(ops)
    for i in on:
        view_ops[i] = without_lock(ops[i])
    view = dict(params)
    view["operations"] = view_ops

    groups = {}
    for i in on:
        tol = ops[i][LOCK_KEY].get("tol") if view.get("plc_mode") else None
        groups.setdefault(tol, []).append(i)
    locks = {}
    for tol, idxs in groups.items():
        v = view
        if tol is not None:
            v = dict(view)
            v["plc_tolerance"] = float(tol)
            if v.get("plc_auto_tune"):
                v["plc_exit_tolerance"] = float(tol)   # what the fit had set
            v["plc_auto_tune"] = False                 # keep the tested value
        got, _ = compute_locks(path_gen, v, idxs)
        locks.update(got)

    unlocked = []
    for i in todo:
        if i in locks:
            ops[i][LOCK_KEY] = locks[i]
        else:
            ops[i].pop(LOCK_KEY, None)
            unlocked.append(i)
    return sorted(locks), unlocked


def unlock_ops(ops, indices):
    """Remove the lock from the operations at `indices`. Returns those changed."""
    out = []
    for i in indices:
        if 0 <= i < len(ops) and is_locked(ops[i]):
            ops[i].pop(LOCK_KEY, None)
            out.append(i)
    return out


def check_program(path_gen, params):
    """check() fed from a PathGenerator that has just calculated `params`."""
    ops = params.get("operations") or []
    if not any(is_locked(o) for o in ops):
        return {}
    try:
        targets = path_gen.current_point_targets(params)
    except Exception:
        targets = {}
    return check(ops, params, path_gen.last_calculated_paths or [],
                 path_owners(path_gen), targets)


# ── out of date ─────────────────────────────────────────────────────────────

def _dist_to_polyline(pts, poly):
    """Distance of each point in `pts` to the polyline `poly` (both N×3)."""
    pts = np.asarray(pts, dtype=float)[:, :3]
    poly = np.asarray(poly, dtype=float)[:, :3]
    if len(poly) == 1:
        return np.linalg.norm(pts - poly[0], axis=1)
    out = np.empty(len(pts))
    a = poly[:-1]
    ab = poly[1:] - a
    ll = (ab ** 2).sum(1)
    ll[ll == 0] = 1e-12
    # Chunked so a long full-resolution path cannot allocate a huge matrix.
    for s in range(0, len(pts), 256):
        p = pts[s:s + 256, None, :]
        t = np.clip(((p - a) * ab).sum(-1) / ll, 0.0, 1.0)
        d = np.linalg.norm(p - (a + t[..., None] * ab), axis=-1)
        out[s:s + 256] = d.min(1)
    return out


def _shape_shift(frozen, current):
    """How far the frozen pass is from today's pass (mm).

    Both ends must match as well: a pass that only got LONGER still has every
    frozen point on it.
    """
    f = np.asarray(frozen, dtype=float)
    c = np.asarray(current, dtype=float)
    if len(f) == 0 or len(c) == 0:
        return float("inf")
    d = float(_dist_to_polyline(f, c).max())
    d = max(d, float(np.linalg.norm(f[0, :3] - c[0, :3])),
            float(np.linalg.norm(f[-1, :3] - c[-1, :3])))
    return d


def changed_settings(op):
    """Op keys whose value differs from the frozen settings ([] when unlocked)."""
    if not is_locked(op):
        return []
    frozen = op[LOCK_KEY].get("op") or {}
    now = settings_of(op)
    keys = sorted(set(frozen) | set(now))
    return [k for k in keys if frozen.get(k, None) != now.get(k, None)]


def _changed_inputs(op, params):
    then = op[LOCK_KEY].get("inputs") or {}
    now = _inputs(params)
    return [k for k in then if k in now and then[k] != now[k]]


def check(ops, params, calculated_paths, path_op_map, point_targets=None):
    """{op index: report} for every ENABLED locked op.

    report = {
      "stale":    bool — the lock no longer matches what the row would make now
      "applied":  bool — the frozen data will really be used on export
      "shift":    float mm or None — how far the pass moved
      "count":    (frozen, now) when the pass count changed, else None
      "settings": [op keys changed since locking]
      "inputs":   [global keys changed since locking] (a likely cause)
    }

    `calculated_paths` are the FULL-resolution paths from calculate_paths,
    `point_targets` {op index: (x, y, z)} the current Point targets (the
    emitter records them in `last_point_targets`). A disabled locked op is not
    checked: it has no current toolpath to compare with.
    """
    reports = {}
    by_op = op_path_indices(path_op_map, ops)
    point_targets = point_targets or {}
    for i, op in enumerate(ops or []):
        if not is_locked(op) or not op.get("enabled", True):
            continue
        lk = op[LOCK_KEY]
        rep = {"stale": False, "applied": True, "shift": None, "count": None,
               "settings": changed_settings(op),
               "inputs": _changed_inputs(op, params)}
        if op.get("type") == "point":
            frozen = lk.get("point")
            now = point_targets.get(i)
            if frozen is None:
                rep["applied"] = False
            elif now is not None:
                rep["shift"] = float(np.linalg.norm(
                    np.asarray(frozen, dtype=float)[:3] - np.asarray(now, dtype=float)[:3]))
        else:
            frozen = lk.get("paths") or []
            idxs = by_op.get(i, [])
            if len(frozen) != len(idxs):
                rep["count"] = (len(frozen), len(idxs))
                rep["applied"] = False
            else:
                shifts = [_shape_shift(fp, calculated_paths[j])
                          for fp, j in zip(frozen, idxs) if j < len(calculated_paths)]
                rep["shift"] = max(shifts) if shifts else None
        rep["stale"] = bool(
            rep["settings"] or rep["count"] is not None or not rep["applied"]
            or (rep["shift"] is not None and rep["shift"] > SHAPE_TOL_MM))
        reports[i] = rep
    return reports
