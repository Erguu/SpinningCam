# -*- coding: utf-8 -*-
"""SCL Inspector — see what PLC decimation actually does to the toolpath.

The .nc file is always full resolution (2026-07-26c), so a G-code viewer shows
the INTENDED path. The PLC is fed by the SCL export, which is decimated to fit
the recipe line limit — and a curve whose bulge is smaller than the tolerance is
dropped entirely. That difference was previously invisible until the part came
off the machine.

This window shows both paths on top of each other, at the tolerance the SCL
export would REALLY use (auto-fitted when auto-tune is on, the manual
plc_tolerance otherwise), plus a per-pass table that says which features survive.

Read-only: nothing here writes params or touches a toolpath.
"""
import re
import tkinter as tk
from tkinter import ttk

import numpy as np

from i18n import t
from ui import preview_orient
from ui import dialog_sizing


# ── analysis (pure — no Tk, so it can be tested headless) ────────────────────

def _poly_dev(points, poly):
    """Worst distance (mm) from `points` to the polyline `poly` (XZ plane)."""
    pts = np.asarray(points, dtype=float)
    pol = np.asarray(poly, dtype=float)
    if len(pts) == 0 or len(pol) < 2:
        return 0.0
    seg = pol[1:] - pol[:-1]
    L2 = np.einsum("ij,ij->i", seg, seg)
    L2[L2 < 1e-12] = 1e-12
    worst = 0.0
    for q in pts:
        u = np.clip(np.einsum("ij,ij->i", q - pol[:-1], seg) / L2, 0.0, 1.0)
        proj = pol[:-1] + u[:, None] * seg
        d = float(np.min(np.linalg.norm(proj - q, axis=1)))
        if d > worst:
            worst = d
    return worst


def _chord_bulge(points):
    """How far a run of points bulges off its own straight chord (mm).
    This is exactly the quantity RDP compares against the tolerance, so it is
    what decides whether a curve survives decimation at all."""
    pts = np.asarray(points, dtype=float)
    if len(pts) < 3:
        return 0.0
    return _poly_dev(pts[1:-1], np.vstack([pts[0], pts[-1]]))


def _curved_part(points, tol=0.02):
    """The CURVED tail of a run that starts straight.

    An exit leg is `straight T2→M` + `curve M→end`, and measuring the bulge of
    the whole thing would mostly measure the straight part's offset from the
    overall chord — which says nothing about whether the CURVE survives. So walk
    forward from the start along the initial direction and cut where the path
    first departs from it. Returns None when the run never curves.
    """
    pts = np.asarray(points, dtype=float)
    if len(pts) < 4:
        return None
    d0 = pts[1] - pts[0]
    n0 = np.linalg.norm(d0)
    if n0 < 1e-9:
        return None
    d0 = d0 / n0
    dev = np.linalg.norm(np.cross(pts - pts[0], d0), axis=1)
    idx = np.nonzero(dev > tol)[0]
    if len(idx) == 0:
        return None
    m = int(idx[0])
    return pts[m:] if len(pts) - m >= 3 else None


def machine_transform(params):
    """(to_machine, to_cam) for the post-processor step in generate_gcode.

    generate_gcode writes every point as
        X = ((x - origin_x) * dir_x + off_x) * (2 if diameter mode)
        Z =  (z - origin_z) * dir_z + off_z
    with the SAME keys read here. `to_cam` undoes it so moves read back out of
    the recipe land on the drawing's coordinates. `_test_scl_inspector.py`
    round-trips the recipe's cut points against the thinned paths, so a change
    to that formula that is not copied here fails a test instead of drawing
    the connecting moves in the wrong place.
    """
    origin_x = float(params.get("machine_origin_x", 0.0) or 0.0)
    origin_z = float(params.get("machine_origin_z", 0.0) or 0.0)
    if params.get("origin_use_home", False):
        origin_x = float(params.get("home_x", 0.0) or 0.0)
        origin_z = float(params.get("home_z", 0.0) or 0.0)
    off_x = float(params.get("machine_gcode_offset_x", 0.0) or 0.0)
    off_z = float(params.get("machine_gcode_offset_z", 0.0) or 0.0)
    dir_x = -1.0 if params.get("machine_invert_x", False) else 1.0
    dir_z = -1.0 if params.get("machine_invert_z", False) else 1.0
    dia = 2.0 if params.get("machine_output_diameter_mode", False) else 1.0

    def to_machine(x, z):
        return ((x - origin_x) * dir_x + off_x) * dia, (z - origin_z) * dir_z + off_z

    def to_cam(xm, zm):
        return (xm / dia - off_x) * dir_x + origin_x, (zm - off_z) * dir_z + origin_z

    return to_machine, to_cam

# ── the recipe itself: one list of lines, from this program or from a file ──
#
# Everything the window draws comes from a RECIPE LINE LIST — the exact lines
# the PLC gets, with their numbers, CMD and planned F. For this program the list
# is what GCodeToSCLConverter produces (the export's own converter, markers and
# continuous planning included); for an .scl file it is read back from the file.
# One list, one drawing code, so "what the program would ship" and "what went
# to the machine" are shown the same way and can be laid on top of each other.

MOTION_KINDS = ("approach", "cut", "retract", "link", "toolchange", "point")
FEED_KINDS = ("cut", "link", "point")
CMD_NAMES = {0: "G0 rapid", 1: "CMD=1 exact stop", 2: "CMD=2 blend"}

# The G-code tags generate_gcode writes. Order matters: "Retract Op" must win
# over the bare "(OpN Pk)" pass tag it contains.
_RE_PASS = re.compile(r"\(Op(\d+) (B?P)(\d+)\)")
_RE_RETRACT = re.compile(r"\(Retract Op(\d+) (B?P)(\d+)\)")
_RE_LINK = re.compile(r"\(Link Op(\d+) (B?P)(\d+)\)")
# parse_gcode's own tests for "this line becomes a motion line" — mirrored so the
# i-th G-code motion line is the i-th recipe motion line.
_CV_M = re.compile(r"M(\d+)", re.IGNORECASE)
_CV_G = re.compile(r"G(\d+)", re.IGNORECASE)
_CV_X = re.compile(r"X([+-]?\d*\.?\d+)", re.IGNORECASE)
_CV_Z = re.compile(r"Z([+-]?\d*\.?\d+)", re.IGNORECASE)
_RE_LABEL_KEY = re.compile(r"^Op(\d+) (B?P)(\d+)$")


def gcode_motion_kinds(gcode):
    """[(kind, path)] for every line parse_gcode turns into a motion line, in order.

    Read from the tags generate_gcode puts on each move, so it is exact: a
    retract is a retract because the line says so. `path` is the pass index
    (counted like generate_gcode emits paths: a new pass tag on an approach,
    link or first cut starts the next one) or None for tool change / program
    end / Point op moves.
    """
    out = []
    cur_key, cur_path = None, -1
    for raw in gcode.split("\n"):
        line = raw.strip()
        if not line or line[0] in "(;%":
            continue
        if _CV_M.search(line):
            continue                          # an M-code line is never a move
        g = _CV_G.search(line)
        if g and int(g.group(1)) == 4:
            continue                          # dwell
        if not (_CV_X.search(line) or _CV_Z.search(line)):
            continue
        rapid = bool(g) and int(g.group(1)) == 0
        path = None
        m = _RE_RETRACT.search(line)
        if m:
            kind = "retract"
            path = cur_path if m.groups() == cur_key else None
        elif _RE_LINK.search(line) or _RE_PASS.search(line):
            m = _RE_LINK.search(line) or _RE_PASS.search(line)
            if m.groups() != cur_key:
                cur_key, cur_path = m.groups(), cur_path + 1
            path = cur_path
            kind = ("link" if "(Link Op" in line
                    else "approach" if rapid else "cut")
        elif "(Point Op" in line:
            kind = "point"
        else:
            kind = "toolchange"               # tool change, home, program end
        out.append((kind, path))
    return out


def heuristic_kinds(lines):
    """[(kind, path)] for the motion lines of a recipe that has no G-code tags —
    an .scl file. Built from the `[OpN Pk]` label every line carries:

    * a new label starts a pass; its G0s before the first feed are the approach,
      its feeds are the cut, a G0 after the cut is a retract (tool-change moves
      still carry the old label, so they show as that pass's retract);
    * a pass that opens with a feed and no rapid is a mandrel-end link (a back
      pass that flows straight on from its forward pass is a cut);
    * a feed after the retract is a Point op; an unlabelled move is tool change.
    """
    out = []
    cur_key, path, phase = None, -1, None
    pos, last_dir, n_feed, approached = None, None, 0, False
    # On a continuous recipe a mandrel-end link is an exact landing (CMD=1,
    # recipe_to_scl "(Link Op" → exact), so a pass opening with CMD=2 is a cut.
    continuous = any(ln["cmd"] == 2 for ln in lines)
    for ln in lines:
        if ln["cmd"] not in (0, 1, 2):
            continue
        feed = ln["cmd"] in (1, 2)
        here = (ln["x"], ln["z"])
        step = None if pos is None else (here[0] - pos[0], here[1] - pos[1])
        n = (step[0] ** 2 + step[1] ** 2) ** 0.5 if step else 0.0
        d = (step[0] / n, step[1] / n) if n > 1e-6 else None
        pos = here
        m = _RE_LABEL_KEY.match(ln.get("label") or "")
        if not m:
            out.append(("toolchange", None))
            last_dir = None
            continue
        key = m.groups()
        if key != cur_key:
            cur_key, path, phase, n_feed, approached = key, path + 1, "pre", 0, False
            if feed:
                phase = "cut"
                last_dir, n_feed = d, 1
                is_link = key[1] != "BP" and not (continuous and ln["cmd"] == 2)
                out.append(("link" if is_link else "cut", path))
                continue
        if phase == "pre":
            if feed:
                phase = "cut"
                out.append(("cut", path))
            else:
                approached = True
                out.append(("approach", path))
        elif phase == "cut":
            if feed:
                # A back pass carries its forward pass's label in the file. When
                # it flows straight on (no rapid between), the only sign is that
                # the tool turns back on itself. Not on the second line of a pass
                # that had its own approach: a two-line pass that zigzags would
                # otherwise split one line early. (One that flowed in with no
                # rapid can be a single line long — start-from-last.)
                if ((n_feed >= 2 or not approached) and d is not None and last_dir is not None
                        and d[0] * last_dir[0] + d[1] * last_dir[1] < -0.85):
                    path += 1
                    n_feed, approached = 0, False
                out.append(("cut", path))
            else:
                phase = "post"
                out.append(("retract", path))
        else:
            if feed:
                # Feeding again after the rapid that followed a cut: a back pass
                # with its own approach (the forward retract is skipped when one
                # follows), so that rapid was its approach.
                path += 1
                phase, n_feed, approached = "cut", 0, False
                if out and out[-1] == ("retract", path - 1):
                    out[-1] = ("approach", path)
                    approached = True
                out.append(("cut", path))
            else:
                out.append(("retract", path))
        if feed:
            n_feed += 1
            if d is not None:
                last_dir = d
    return out


def recipe_from_converter(conv_lines):
    """GCodeToSCLConverter lines → recipe line dicts (the numbering the file gets)."""
    return [{"g": i, "x": float(ln.x), "z": float(ln.z), "f": int(ln.f),
             "cmd": int(ln.cmd), "param": int(ln.param),
             "label": ln.pass_label or ""}
            for i, ln in enumerate(conv_lines)]


_SCL_LINE = re.compile(
    r"\bLines(\d*)\[\s*(\d+)\s*\]\.X\s*:=\s*(-?\d*\.?\d+)\s*;\s*\S+?\.Z\s*:=\s*(-?\d*\.?\d+)\s*;"
    r"\s*\S+?\.F\s*:=\s*(-?\d+)\s*;\s*\S+?\.CMD\s*:=\s*(\d+)\s*;\s*\S+?\.Param\s*:=\s*(\d+)\s*;"
    r"(?:\s*//\s*(.*))?", re.IGNORECASE)
_SCL_LABEL = re.compile(r"\[([^\]]+)\]\s*$")
_SCL_CHUNKS = re.compile(r"^//\s*CHUNKS:\s*(\d+)\s*x\s*(\d+)\s*$", re.MULTILINE)
_SCL_DB = re.compile(r'DATA_BLOCK\s+"?([\w.]+)"?', re.IGNORECASE)


def read_scl(text):
    """Recipe lines of an exported .scl file, in global line order.

    Returns {"lines", "chunk", "db"}; "lines" is empty when the text holds no
    recipe lines. The chunk size comes from the `// CHUNKS: n x m` header, or —
    for a file without one — from the size of the first array.
    """
    rows = []
    arrays = {}
    for m in _SCL_LINE.finditer(text):
        arr, idx, x, z, f, cmd, prm, com = m.groups()
        a = int(arr) if arr else 0
        arrays[a] = max(arrays.get(a, 0), int(idx) + 1)
        lab = _SCL_LABEL.search(com or "")
        rows.append((a, int(idx), {"x": float(x), "z": float(z), "f": int(f),
                                   "cmd": int(cmd), "param": int(prm),
                                   "label": lab.group(1) if lab else ""}))
    hdr = _SCL_CHUNKS.search(text)
    chunk = int(hdr.group(2)) if hdr else (arrays.get(1) if 1 in arrays else None)
    lines = []
    for a, idx, d in rows:
        d["g"] = (a - 1) * chunk + idx if (a and chunk) else idx
        lines.append(d)
    lines.sort(key=lambda d: d["g"])
    db = _SCL_DB.search(text)
    return {"lines": lines, "chunk": chunk, "db": db.group(1) if db else None}


def line_ref(g, chunk):
    """How the SCL file itself names global line `g`: Lines2[47], or Lines[147]."""
    return f"Lines{g // chunk + 1}[{g % chunk}]" if chunk else f"Lines[{g}]"


def stops_after(lines, i):
    """True when the machine is at standstill at the end of feed line i.

    The continuous-motion PLC blends line i into i+1 only when i is CMD=2 with
    F > 0 AND i+1 is CMD=1 or CMD=2 with F > 0 (plan_continuous_motion). Every
    other feed line ends exactly — so on a CMD=1 recipe that is every point.
    """
    ln = lines[i]
    if ln["cmd"] not in (1, 2):
        return False
    nxt = lines[i + 1] if i + 1 < len(lines) else None
    blends = (ln["cmd"] == 2 and ln["f"] > 0 and nxt is not None
              and nxt["cmd"] in (1, 2) and nxt["f"] > 0)
    return not blends


def build_moves(lines, kinds, to_cam):
    """One move per recipe motion line, in order.

    Each move: g (line number), kind, path, rapid, cmd, f, stop, a/b (start and
    end in the drawing's CAM frame; `a` is None for the very first move — the
    PLC homes before a run, so where it comes from is not in the recipe),
    xm/zm (the end point in machine numbers, as the file says it), label.
    `kinds` from gcode_motion_kinds when it lines up with the recipe, else the
    label heuristic.
    """
    idx = [i for i, ln in enumerate(lines) if ln["cmd"] in (0, 1, 2)]
    if kinds is None or len(kinds) != len(idx):
        kinds = heuristic_kinds(lines)
    moves = []
    pos = None
    for k, i in enumerate(idx):
        ln = lines[i]
        b = to_cam(ln["x"], ln["z"])
        kind, path = kinds[k]
        feed = ln["cmd"] in (1, 2)
        moves.append({"g": ln["g"], "kind": kind, "path": path, "rapid": not feed,
                      "cmd": ln["cmd"], "f": ln["f"],
                      "stop": feed and stops_after(lines, i),
                      "a": pos, "b": b, "xm": ln["x"], "zm": ln["z"],
                      "label": ln.get("label") or ""})
        pos = b
    return moves


def pass_summary(moves):
    """{path: {"pts", "fmin", "fmax", "stops", "label"}} over each pass's feed lines."""
    out = {}
    for mv in moves:
        if mv["path"] is None or mv["kind"] not in ("cut", "link"):
            continue
        s = out.setdefault(mv["path"], {"pts": [], "fmin": None, "fmax": None,
                                        "stops": 0, "label": mv["label"]})
        if not s["pts"] and mv["a"] is not None:
            s["pts"].append(mv["a"])
        s["pts"].append(mv["b"])
        s["fmin"] = mv["f"] if s["fmin"] is None else min(s["fmin"], mv["f"])
        s["fmax"] = mv["f"] if s["fmax"] is None else max(s["fmax"], mv["f"])
        s["stops"] += 1 if mv["stop"] else 0
    return out


def load_scl_file(path, to_cam):
    """An .scl file ready to draw: {"name", "lines", "chunk", "moves", "summary"}.
    Raises ValueError when the file holds no recipe lines."""
    import os
    with open(path, encoding="utf-8", errors="replace") as f:
        parsed = read_scl(f.read())
    if not parsed["lines"]:
        raise ValueError("no recipe lines")
    moves = build_moves(parsed["lines"], None, to_cam)
    return {"name": os.path.basename(path), "path": path,
            "lines": parsed["lines"], "chunk": parsed["chunk"],
            "moves": moves, "summary": pass_summary(moves)}


def analyze_plc_output(path_gen, params):
    """Compare the full-resolution paths against what the SCL export would ship.

    Returns a dict; `ok=False` with `reason` when there is nothing to inspect.
    Never mutates `params` or any persistent state.

    Built with the export's own steps (export_scl_action): the auto-tune budget
    counts the pass markers, and the recipe goes through the same converter
    with markers and continuous-motion planning — so the tolerance, the line
    count, every line number and every planned feed here are the file's.
    """
    # PLC mode off: the SCL export ships every point (generate_gcode thins only
    # in PLC mode), so a thinned route here would be a route the file never has.
    if not bool(params.get("plc_mode", False)):
        return {"ok": False, "reason": "plc_off"}
    full_paths = list(getattr(path_gen, "last_calculated_paths", None) or [])
    if not full_paths:
        return {"ok": False, "reason": "no_paths"}

    center_x = float(params.get("mandrel_pos_x_offset", 0.0) or 0.0)
    budget = int(params.get("plc_target_lines", 0) or 0) or None
    auto = bool(params.get("plc_auto_tune", False)) and bool(params.get("plc_mode", False))
    # Markers use recipe lines, so the auto-tune budget must reserve them exactly
    # as the export does — without this the fit came out finer than the file
    # (280926.ssp: 0.63 mm shown, 1.50 mm shipped).
    markers = bool(params.get("plc_pass_markers", False))

    tol = float(params.get("plc_tolerance", 0.5) or 0.5)
    exit_tol = float(params.get("plc_exit_tolerance", tol) or tol)
    source = "manual"
    status = None

    if auto and budget:
        try:
            from export_manager import ExportManager
            floor = path_gen.measure_min_clearance(full_paths, params)
            res = ExportManager.auto_fit_plc_tolerance(path_gen, params, budget, floor,
                                                       emit_pass_markers=markers)
            tol = float(res.get("tolerance", tol))
            exit_tol = tol            # auto-tune ties the exit tolerance to the main one
            source = "auto"
            status = res.get("status")
        except Exception:             # fall back to the manual value, still useful
            source = "manual"

    dec_paths = path_gen.decimate_all_paths(tol, exit_tol, center_x, params=params)

    # The recipe, through the export's converter. Every line number, CMD and
    # planned F shown in the window comes from here.
    lines = None
    recipe, moves = [], []
    recipe_error = None
    from recipe_to_scl import (GCodeToSCLConverter, continuous_settings,
                               DEFAULT_CHUNK_SIZE)
    p = dict(params)
    p["plc_mode"] = True
    p["plc_tolerance"] = tol
    p["plc_exit_tolerance"] = exit_tol
    cont = continuous_settings(p)
    try:
        gcode = path_gen.generate_gcode(params=p, for_recipe=True)
        try:
            conv = GCodeToSCLConverter(emit_pass_markers=markers, continuous_motion=cont)
            conv.parse_gcode(gcode)
        except ValueError as e:
            # The export would refuse this recipe (e.g. a zero feed on the
            # continuous PLC). Still draw the route, planned without the feature
            # that refused, and say why.
            recipe_error = str(e)
            conv = GCodeToSCLConverter()
            conv.parse_gcode(gcode)
        lines = len(conv.lines)
        recipe = recipe_from_converter(conv.lines)
        moves = build_moves(recipe, gcode_motion_kinds(gcode), machine_transform(params)[1])
    except Exception as e:
        recipe_error = recipe_error or str(e)
        lines = None

    op_map = getattr(path_gen, "_path_op_map", []) or []
    splits = getattr(path_gen, "last_render_split_idx", {}) or {}
    summary = pass_summary(moves)

    rows = []
    for i, full in enumerate(full_paths):
        full = np.asarray(full, dtype=float)
        dec = np.asarray(dec_paths[i], dtype=float) if i < len(dec_paths) else full
        op = op_map[i] if i < len(op_map) else None
        name = (op or {}).get("name") or (op or {}).get("type") or "?"

        # Exit section = everything after the P2 fillet (T2). That is where the
        # curl / bow lives and where plc_exit_tolerance applies.
        sp = splits.get(i)
        arc_end = int(sp[1]) if sp else None
        exit_full = full[arc_end:] if (arc_end is not None and arc_end < len(full) - 2) else None

        # Only the CURVED tail of the exit matters for "will my curve survive".
        curve = _curved_part(exit_full) if exit_full is not None else None
        bulge = _chord_bulge(curve) if curve is not None else 0.0

        # Points of the decimated path that fall inside the curved tail.
        kept_curve = 0
        if curve is not None and len(dec):
            d0 = np.linalg.norm(dec - curve[0], axis=1)
            kept_curve = max(len(dec) - int(np.argmin(d0)), 0)

        # RDP's error is ALWAYS <= tolerance, so a big error is never the signal.
        # The signal is whether the feature can survive at all:
        #   flat   — the whole curve bulges less than the tolerance, so RDP is
        #            free to delete it and run a straight line instead.
        #   coarse — it survives, but as 1–2 chords: recognisable, not accurate.
        state = "ok"
        if curve is not None and bulge > 0.02:
            if bulge <= exit_tol:
                state = "flat"
            elif kept_curve <= 3:
                state = "coarse"
        s = summary.get(i, {})
        rows.append({
            "i": i, "name": name,
            "kept": len(dec), "full": len(full),
            "kept_exit": kept_curve,
            "worst_dev": _poly_dev(full, dec),
            "bulge": bulge,
            "state": state,
            "flattened": state == "flat",
            "fmin": s.get("fmin"), "fmax": s.get("fmax"), "stops": s.get("stops"),
        })

    return {
        "ok": True, "reason": None,
        "tolerance": tol, "exit_tolerance": exit_tol,
        "source": source, "autotune_status": status,
        "lines": lines, "budget": budget,
        "markers": markers, "continuous": cont is not None,
        "recipe_error": recipe_error,
        "full_points": int(sum(len(p) for p in full_paths)),
        "dec_points": int(sum(len(p) for p in dec_paths)),
        "passes": rows,
        "full_paths": full_paths, "dec_paths": dec_paths,
        "recipe": recipe, "moves": moves,
        "chunk": int(params.get("scl_chunk_size", DEFAULT_CHUNK_SIZE) or 0) or None,
        # #99: fillet caps that had to be dropped to keep clearance. Populated by
        # decimate_all_paths above, so it reflects THIS preview's numbers.
        "cap_warnings": list(getattr(path_gen, "last_point_cap_warnings", None) or []),
    }



# ── window ──────────────────────────────────────────────────────────────────

# Layer colours and styles. Rapids (G0) are dashed, feeds (G1) solid — the same
# reading as every CNC simulator.
_LAYERS = (
    # key,          colour,    i18n label
    ("full",       "#4a5766", "leg_full"),
    ("plc",        "#5cc8ff", "leg_plc"),
    ("points",     "#5cc8ff", "scl_layer_points"),
    ("approach",   "#e3b341", "scl_layer_approach"),
    ("retract",    "#f0883e", "scl_layer_retract"),
    ("link",       "#3fb950", "scl_layer_link"),
    ("toolchange", "#bc8cff", "scl_layer_toolchange"),
    ("point",      "#ff79c6", "scl_layer_point_op"),
)
# Item 2 of the 2026-09-29 list: what the machine FEELS — speed and standstill.
# Off by default so the plain drawing stays what it was; each has its own box.
_EXTRA_LAYERS = (
    ("feed",    "scl_layer_feed",    False),
    ("stops",   "scl_layer_stops",   False),
    ("compare", "scl_layer_compare", True),
)
_COLOUR = {k: c for k, c, _ in _LAYERS}
_FLAT = "#ff7b72"
_STOP = "#f0f6fc"
_COMPARE = "#c9d1d9"
_MARK = "#ffa657"
_ON, _OFF = "☑", "☐"


def feed_colour(f, lo, hi):
    """Slow = red, fast = cyan, through orange/yellow/green."""
    import colorsys
    t_ = 0.5 if hi <= lo else max(0.0, min(1.0, (f - lo) / float(hi - lo)))
    r, g, b = colorsys.hsv_to_rgb((t_ * 190.0) / 360.0, 0.75, 1.0)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))


class SclInspectorDialog(tk.Toplevel):
    """Read-only view of a PLC recipe — this program's, or an .scl file's —
    over the intended path: every move, planned feeds, full stops, line
    numbers, zoom/pan, per-pass hiding, and a second file to compare against."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.title(t("dlg_scl_inspector"))
        dialog_sizing.fit(self, 1150, 800)
        self.minsize(780, 540)
        self._data = None             # analysis of this program
        self._file = None             # a loaded .scl shown INSTEAD of the program
        self._cmp = None              # a second .scl laid over the drawing
        self._hidden = set()          # pass indices the operator switched off
        self._view = None             # (scale, ox, oy); None = fit everything
        self._drag = None
        self._mark = None             # (source, move) picked by click / go-to
        self._hits = None             # hover index, rebuilt on every draw
        self._build()
        self.refresh()
        self.transient(parent)
        # Follow the program: a window left open used to keep showing the route
        # it was opened with, while the export shipped the edited one.
        self._watch_id = self.after(self.WATCH_MS, self._watch)

    # What the analysis depends on. The paths list is REPLACED (not edited) by
    # every calculation, so its identity says "recalculated" for free.
    WATCH_MS = 1000
    _WATCH_KEYS = ("plc_mode", "plc_tolerance", "plc_exit_tolerance", "plc_auto_tune",
                   "plc_target_lines", "plc_pass_markers", "plc_continuous",
                   "plc_scan_time_s", "plc_corner_tol_mm", "plc_feed_min",
                   "plc_reversal_deg", "plc_stop_slowdown", "scl_chunk_size",
                   "mandrel_pos_x_offset")

    def _signature(self):
        paths = getattr(self.app.path_gen, "last_calculated_paths", None)
        p = self.app.params
        return (id(paths), len(paths or ()),
                tuple(repr(p.get(k)) for k in self._WATCH_KEYS))

    def _watch(self):
        """Refresh once the program has stopped changing for one tick, so a burst
        of edits costs one analysis (auto-tune can take seconds), not one each."""
        try:
            if not self.winfo_exists():
                return
            sig = self._signature()
            if sig != self._seen:
                if sig == self._pending:
                    self.refresh()
                else:
                    self._pending = sig
        except Exception:
            pass          # a watcher must never take the window down
        self._watch_id = self.after(self.WATCH_MS, self._watch)

    def destroy(self):
        try:
            self.after_cancel(getattr(self, "_watch_id", None))
        except Exception:
            pass
        super().destroy()

    # -- ui -------------------------------------------------------------
    def _build(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=(10, 4))
        self.lbl_head = ttk.Label(top, text="", font=("Arial", 10, "bold"))
        self.lbl_head.pack(side="left")
        ttk.Button(top, text=t("btn_refresh"), command=self.refresh).pack(side="right")
        ttk.Button(top, text=t("btn_scl_uncompare"),
                   command=self._clear_compare).pack(side="right", padx=(4, 12))
        ttk.Button(top, text=t("btn_scl_compare"),
                   command=self._open_compare).pack(side="right")
        ttk.Button(top, text=t("btn_scl_program"),
                   command=self._use_program).pack(side="right", padx=(4, 12))
        ttk.Button(top, text=t("btn_scl_open"),
                   command=self._open_file).pack(side="right")

        self.lbl_sub = tk.Label(self, text="", font=("Arial", 8), fg="gray",
                                anchor="w", justify="left", wraplength=1080)
        self.lbl_sub.pack(fill="x", padx=10)

        # Layers: one checkbox per kind of move, each with its own colour swatch.
        layers = ttk.Frame(self)
        layers.pack(fill="x", padx=10, pady=(4, 0))
        self._layer_vars = {}
        for key, colour, label in _LAYERS:
            v = tk.BooleanVar(value=True)
            self._layer_vars[key] = v
            box = tk.Canvas(layers, width=13, height=13, highlightthickness=0)
            if key == "points":
                box.create_oval(3, 3, 10, 10, fill=colour, outline=colour)
            else:
                box.create_line(1, 7, 12, 7, fill=colour, width=3,
                                dash=(3, 2) if key in ("approach", "retract", "toolchange")
                                else None)
            box.pack(side="left", padx=(8, 1))
            ttk.Checkbutton(layers, text=t(label), variable=v,
                            command=self._draw).pack(side="left")
        # The flattened-curve colour is a state of a pass, not a layer to hide.
        sw = tk.Canvas(layers, width=13, height=13, highlightthickness=0)
        sw.create_line(1, 7, 12, 7, fill=_FLAT, width=3)
        sw.pack(side="left", padx=(12, 1))
        ttk.Label(layers, text=t("leg_flat")).pack(side="left")

        extra = ttk.Frame(self)
        extra.pack(fill="x", padx=10, pady=(2, 0))
        for key, label, default in _EXTRA_LAYERS:
            v = tk.BooleanVar(value=default)
            self._layer_vars[key] = v
            # Dark like the drawing: the stop mark and the comparison colour are
            # near-white and vanish on the window's light background.
            box = tk.Canvas(extra, width=13, height=13, highlightthickness=0,
                            bg="#0e141b")
            if key == "feed":
                for k in range(4):
                    box.create_line(1 + 3 * k, 7, 4 + 3 * k, 7, width=3,
                                    fill=feed_colour(k, 0, 3))
            elif key == "stops":
                box.create_rectangle(3, 3, 10, 10, fill=_STOP, outline=_STOP)
            else:
                box.create_line(1, 7, 12, 7, fill=_COMPARE, width=2)
            box.pack(side="left", padx=(8, 1))
            ttk.Checkbutton(extra, text=t(label), variable=v,
                            command=self._draw).pack(side="left")

        # Navigation.
        nav = ttk.Frame(self)
        nav.pack(fill="x", padx=10, pady=(4, 0))
        ttk.Button(nav, text=t("btn_scl_fit"), command=self._fit).pack(side="left")
        ttk.Button(nav, text=t("btn_scl_zoom_sel"),
                   command=self._zoom_selected).pack(side="left", padx=(4, 12))
        ttk.Button(nav, text=t("btn_scl_show_all"),
                   command=self._show_all).pack(side="left")
        ttk.Button(nav, text=t("btn_scl_hide_all"),
                   command=self._hide_all).pack(side="left", padx=4)
        ttk.Button(nav, text=t("btn_scl_only_sel"),
                   command=self._only_selected).pack(side="left")
        ttk.Label(nav, text=t("scl_goto")).pack(side="left", padx=(16, 4))
        self.var_goto = tk.StringVar()
        e_goto = ttk.Entry(nav, textvariable=self.var_goto, width=7)
        e_goto.pack(side="left")
        e_goto.bind("<Return>", lambda e: self._goto_line())
        ttk.Button(nav, text=t("btn_scl_go"), command=self._goto_line).pack(side="left", padx=4)
        self.lbl_cursor = ttk.Label(nav, text="", width=28, anchor="e")
        self.lbl_cursor.pack(side="right")

        # Drawing and table share the height; the sash lets the operator trade one
        # for the other.
        pane = ttk.PanedWindow(self, orient="vertical")
        pane.pack(fill="both", expand=True, padx=10, pady=6)

        cf = ttk.Frame(pane)
        # #102: resolved once, when the window opens — see preview_orient. The
        # paths drawn here are MACHINE coordinates, hence frame=MACHINE.
        self._orient = preview_orient.resolve(self.app, frame=preview_orient.MACHINE)
        self.canvas = tk.Canvas(cf, height=380, bg="#0e141b", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.lbl_info = ttk.Label(cf, text="", font=("Consolas", 9))
        self.lbl_info.pack(anchor="w")
        self.lbl_hint = ttk.Label(cf, text=t("scl_nav_hint"), foreground="gray")
        self.lbl_hint.pack(anchor="w")
        pane.add(cf, weight=3)

        c = self.canvas
        c.bind("<Configure>", lambda e: self._draw())
        c.bind("<MouseWheel>", self._on_wheel)                     # Windows / macOS
        c.bind("<Button-4>", lambda e: self._zoom_at(e.x, e.y, 1.25))   # X11
        c.bind("<Button-5>", lambda e: self._zoom_at(e.x, e.y, 0.8))
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_motion_drag)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<Double-Button-1>", self._on_double)
        c.bind("<Motion>", self._on_hover)
        c.bind("<Leave>", lambda e: self.lbl_cursor.config(text=""))

        tf = ttk.Frame(pane)
        cols = ("show", "pass", "op", "kept", "exitpts", "dev", "bulge",
                "feed", "stops", "state")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=8)
        widths = {"show": 40, "pass": 50, "op": 170, "kept": 80, "exitpts": 70,
                  "dev": 90, "bulge": 90, "feed": 90, "stops": 55, "state": 180}
        for col in cols:
            self.tree.heading(col, text=t(f"col_scl_{col}"))
            self.tree.column(col, width=widths[col], stretch=(col == "op"),
                             anchor="w" if col in ("op", "state") else "center")
        sb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        pane.add(tf, weight=1)

        self.tree.bind("<<TreeviewSelect>>", lambda e: self._draw())
        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<Double-Button-1>", lambda e: self._zoom_selected())
        self.tree.tag_configure("flat", foreground="#c04a44")
        self.tree.tag_configure("coarse", foreground="#b8860b")
        self.tree.tag_configure("hidden", foreground="#9aa4ae")

        self._pane = pane

    # -- sources ---------------------------------------------------------
    def _to_cam(self):
        return machine_transform(self.app.params)[1]

    def _pick_scl(self):
        from tkinter import filedialog
        return filedialog.askopenfilename(
            parent=self, title=t("btn_scl_open"),
            filetypes=[("SCL", "*.scl"), ("*", "*.*")])

    def _load(self, path):
        from tkinter import messagebox
        import os
        try:
            return load_scl_file(path, self._to_cam())
        except Exception:
            messagebox.showerror(t("dlg_scl_inspector"),
                                 t("scl_read_error").format(name=os.path.basename(path)),
                                 parent=self)
            return None

    def open_file(self, path):
        """Show an .scl file instead of this program (also the test entry point)."""
        f = self._load(path)
        if f is not None:
            self._file, self._mark, self._view = f, None, None
            self._fill()

    def compare_file(self, path):
        f = self._load(path)
        if f is not None:
            self._cmp = f
            self._layer_vars["compare"].set(True)
            self._fill()

    def _open_file(self):
        p = self._pick_scl()
        if p:
            self.open_file(p)

    def _open_compare(self):
        p = self._pick_scl()
        if p:
            self.compare_file(p)

    def _use_program(self):
        self._file, self._mark, self._view = None, None, None
        self._fill()

    def _clear_compare(self):
        self._cmp = None
        self._fill()

    def _primary(self):
        """(moves, chunk, source tag) of what is shown: the file, or the program."""
        if self._file is not None:
            return self._file["moves"], self._file["chunk"], "file"
        d = self._data or {}
        return d.get("moves", []), d.get("chunk"), "program"

    def _full_paths(self):
        d = self._data or {}
        if d.get("ok"):
            return d["full_paths"]
        return list(getattr(self.app.path_gen, "last_calculated_paths", None) or [])

    # -- data -----------------------------------------------------------
    def refresh(self):
        self._seen = self._signature()      # what this analysis was made from
        self._pending = None
        self._data = analyze_plc_output(self.app.path_gen, self.app.params)
        self._fill()

    def _rows(self):
        """Table rows for whatever is shown (see _primary)."""
        if self._file is None:
            return (self._data or {}).get("passes", []) if (self._data or {}).get("ok") else []
        full = self._full_paths()
        rows = []
        for i, s in sorted(self._file["summary"].items()):
            dev = None
            if len(full) == len(self._file["summary"]) and i < len(full) and len(s["pts"]) >= 2:
                f_xz = np.asarray(full[i], float)[:, [0, 2]]
                dev = _poly_dev(f_xz, np.asarray(s["pts"], float))
            rows.append({"i": i, "name": s["label"], "kept": len(s["pts"]), "full": None,
                         "kept_exit": None, "worst_dev": dev, "bulge": 0.0,
                         "state": None, "flattened": False,
                         "fmin": s["fmin"], "fmax": s["fmax"], "stops": s["stops"]})
        return rows

    def _fill(self):
        """Header, sub-line and table for what is shown; then draw."""
        d = self._data or {}
        sel = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        if self._file is None and not d.get("ok"):
            self.lbl_head.config(text=t("scl_plc_off") if d.get("reason") == "plc_off"
                                 else t("scl_no_paths"))
            self.lbl_sub.config(text=self._compare_note())
            self.canvas.delete("all")
            return

        if self._file is not None:
            f = self._file
            self.lbl_head.config(text=t("scl_head_file").format(
                name=f["name"], lines=len(f["lines"])))
            sub = t("scl_file_note")
        else:
            src = t("scl_src_auto") if d["source"] == "auto" else t("scl_src_manual")
            head = t("scl_head").format(tol=f"{d['tolerance']:.3f}", src=src)
            if d["lines"] is not None:
                head += "    " + (t("scl_lines_budget").format(
                    lines=d["lines"], budget=d["budget"],
                    pct=(100.0 * d["lines"] / d["budget"]) if d["budget"] else 0)
                    if d["budget"] else t("scl_lines").format(lines=d["lines"]))
            self.lbl_head.config(text=head)

            flat_n = sum(1 for r in d["passes"] if r["state"] == "flat")
            coarse_n = sum(1 for r in d["passes"] if r["state"] == "coarse")
            sub = t("scl_points").format(full=d["full_points"], dec=d["dec_points"])
            if flat_n:
                sub += "   ⚠ " + t("scl_flat_warn").format(n=flat_n, tol=f"{d['exit_tolerance']:.3f}")
            if coarse_n:
                sub += "   " + t("scl_coarse_warn").format(n=coarse_n)
            # #99: say so here too — this window is where the cap's effect is visible
            # at all, so it is also where its absence needs explaining.
            _caps = d.get("cap_warnings") or []
            if _caps:
                sub += "   ⚠ " + t("scl_cap_warn").format(n=len(_caps))
            if d.get("recipe_error"):
                sub += "   ⚠ " + t("scl_recipe_error").format(err=d["recipe_error"])
        note = self._compare_note()
        self.lbl_sub.config(text=sub + (("   " + note) if note else ""))

        _lbl = {"flat": t("scl_state_flat"), "coarse": t("scl_state_coarse"),
                "ok": t("scl_state_ok"), None: "—"}
        for r in self._rows():
            hid = r["i"] in self._hidden
            feed = ("—" if r.get("fmin") is None else
                    f'{r["fmin"]}' if r["fmin"] == r["fmax"] else f'{r["fmin"]}–{r["fmax"]}')
            self.tree.insert(
                "", "end", iid=str(r["i"]),
                values=(_OFF if hid else _ON,
                        r["i"] + 1, r["name"],
                        f'{r["kept"]} / {r["full"]}' if r["full"] is not None else r["kept"],
                        r["kept_exit"] if r["bulge"] > 0.001 else "—",
                        f'{r["worst_dev"]:.3f} mm' if r["worst_dev"] is not None else "—",
                        f'{r["bulge"]:.3f} mm' if r["bulge"] > 0.001 else "—",
                        feed,
                        r["stops"] if r.get("stops") is not None else "—",
                        _lbl[r["state"]]),
                tags=(("hidden",) if hid else ((r["state"],) if r["state"] else ())))
        # Keep the operator's selection across an automatic refresh.
        keep = [s for s in sel if self.tree.exists(s)]
        if keep:
            self.tree.selection_set(keep)
        self._draw()

    def _compare_note(self):
        if self._cmp is None:
            return ""
        return t("scl_cmp_note").format(name=self._cmp["name"], lines=len(self._cmp["lines"]))

    def _shown(self):
        """True when there is something to draw."""
        return self._file is not None or bool((self._data or {}).get("ok"))

    # -- pass visibility --------------------------------------------------
    def _set_hidden(self, hidden):
        self._hidden = set(hidden)
        for r in self._rows():
            iid = str(r["i"])
            if not self.tree.exists(iid):
                continue
            hid = r["i"] in self._hidden
            self.tree.set(iid, "show", _OFF if hid else _ON)
            self.tree.item(iid, tags=(("hidden",) if hid else
                                      ((r["state"],) if r["state"] else ())))
        self._draw()

    def _all_passes(self):
        # The comparison file's passes too: it may have more than the one shown
        # (all ops vs the first ten), and Hide all / Show only selected must
        # reach them — the two recipes share one visibility.
        idx = {r["i"] for r in self._rows()}
        if self._cmp is not None:
            idx |= set(self._cmp["summary"])
        return sorted(idx)

    def _selected_passes(self):
        out = []
        for s in self.tree.selection():
            try:
                out.append(int(s))
            except (TypeError, ValueError):
                pass
        return out

    def _show_all(self):
        self._set_hidden(set())

    def _hide_all(self):
        self._set_hidden(self._all_passes())

    def _only_selected(self):
        sel = set(self._selected_passes())
        if sel:
            self._set_hidden(set(self._all_passes()) - sel)

    def _on_tree_click(self, e):
        """A click on the ☑ column toggles that pass, without changing selection."""
        if self.tree.identify_region(e.x, e.y) != "cell":
            return None
        if self.tree.identify_column(e.x) != "#1":
            return None
        iid = self.tree.identify_row(e.y)
        if not iid:
            return None
        hidden = set(self._hidden)
        hidden.symmetric_difference_update({int(iid)})
        self._set_hidden(hidden)
        return "break"

    # -- geometry of the view --------------------------------------------
    def _canvas_size(self):
        c = self.canvas
        # winfo_width() is 1 until the widget is actually mapped; fall back to the
        # requested size so a draw triggered before the first <Configure> (or from
        # a headless smoke test) still produces the overlay instead of nothing.
        W, H = c.winfo_width(), c.winfo_height()
        if W <= 1:
            W = c.winfo_reqwidth() or 960
        if H <= 1:
            H = c.winfo_reqheight() or 380
        return W, H

    def _plane(self, x, z):
        # #102: same shared orientation as the pass table and the waypoint
        # editor, so all three windows draw a pass the same way up.
        #
        # frame=MACHINE, and it matters: these points come out of
        # `last_calculated_paths`, which the engine already mirrored for a
        # negative-side machine. The other two previews are canonical. Asking
        # for the mirror here would apply it twice — invisible on a
        # positive-side machine, nonsense on a negative-side one.
        return preview_orient.to_plane(self._orient, x, z)

    def _plane_to_cam(self, h, v):
        o = self._orient
        if o.z_horizontal:
            z, x = h / o.h_sign, v / o.v_sign
        else:
            x, z = h / o.h_sign, v / o.v_sign
        if o.mirror_x:
            x = 2.0 * o.center_x - x
        return x, z

    def _fit_view(self, pts_xz):
        """(scale, ox, oy) that fits these CAM points, same scale on both axes —
        a corner must look like the corner it is, or a cut chord cannot be judged."""
        W, H = self._canvas_size()
        m = 24
        hv = np.array([self._plane(x, z) for x, z in pts_xz], dtype=float)
        h0, v0 = hv.min(axis=0)
        h1, v1 = hv.max(axis=0)
        hr, vr = max(h1 - h0, 1.0), max(v1 - v0, 1.0)
        s = min((W - 2 * m) / hr, (H - 2 * m) / vr)
        ox = W / 2 - (h0 + h1) / 2 * s
        oy = H / 2 + (v0 + v1) / 2 * s
        return (s, ox, oy)

    def _pass_points(self, idx):
        """CAM (x, z) of the given passes: the intended path, plus the recipe's
        own feed points (a file may not match this program)."""
        pts = []
        full = self._full_paths()
        for i in idx:
            if i < len(full):
                pts += [(q[0], q[2]) for q in np.asarray(full[i], float)]
        moves, _, _ = self._primary()
        idx = set(idx)
        pts += [mv["b"] for mv in moves if mv["path"] in idx and mv["kind"] in ("cut", "link")]
        return pts

    def _visible_extent(self, only=None):
        """CAM (x, z) points of everything a fit should frame."""
        idx = only if only is not None else [i for i in self._all_passes()
                                             if i not in self._hidden]
        # The pass alone, not its approach: a rapid can start at the tool-change
        # position, far away, and "zoom to this pass" would then zoom OUT.
        pts = self._pass_points(idx)
        if not pts:                                   # everything hidden: frame it all
            pts = self._pass_points(self._all_passes())
        if not pts:
            moves, _, _ = self._primary()
            pts = [mv["b"] for mv in moves] or [(0.0, 0.0), (1.0, 1.0)]
        return pts

    def _fit(self):
        self._view = None
        self._draw()

    def _zoom_selected(self):
        sel = self._selected_passes()
        if not sel or not self._shown():
            return
        # A pass the operator zooms to must be visible.
        if any(i in self._hidden for i in sel):
            self._set_hidden(self._hidden - set(sel))
        self._view = self._fit_view(self._visible_extent(only=sel))
        self._draw()

    def _zoom_at(self, x, y, f):
        if not self._shown():
            return
        s, ox, oy = self._current_view()
        s2 = max(1e-3, min(s * f, 5000.0))
        f = s2 / s
        self._view = (s2, x - (x - ox) * f, y - (y - oy) * f)
        self._draw()

    def _current_view(self):
        # Not stored: until the operator zooms or pans, the view keeps fitting
        # the window as it is resized and as passes are hidden or shown.
        if self._view is None:
            return self._fit_view(self._visible_extent())
        return self._view

    # -- line numbers -----------------------------------------------------
    def _describe(self, src, mv):
        chunk = (self._cmp["chunk"] if src == "compare" else self._primary()[1])
        stop = t("scl_stop_word") if mv["stop"] else ""
        return t("scl_line_info").format(
            src=(self._cmp["name"] + ": ") if src == "compare" else "",
            g=mv["g"], ref=line_ref(mv["g"], chunk), label=mv["label"] or "—",
            cmd=CMD_NAMES.get(mv["cmd"], f"CMD={mv['cmd']}"), f=mv["f"],
            x=f"{mv['xm']:.3f}", z=f"{mv['zm']:.3f}", stop=stop)

    def _goto_line(self):
        """Zoom to recipe line N — a number the operator read off the HMI."""
        try:
            g = int(self.var_goto.get().strip())
        except ValueError:
            return
        moves, _, _ = self._primary()
        if not moves:
            return
        # A marker, spindle or tool line has no position of its own: land on the
        # next move (the machine is still where the previous one ended).
        after = [mv for mv in moves if mv["g"] >= g]
        mv = after[0] if after else moves[-1]
        if abs(mv["g"] - g) > 50 and not after:
            self.lbl_info.config(text=t("scl_goto_missing").format(g=g))
            return
        if mv["path"] is not None and self.tree.exists(str(mv["path"])):
            if mv["path"] in self._hidden:
                self._set_hidden(self._hidden - {mv["path"]})
            self.tree.selection_set(str(mv["path"]))
            self.tree.see(str(mv["path"]))
        self._mark = ("primary", mv)
        x, z = mv["b"]
        pts = [(x - 20.0, z - 20.0), (x + 20.0, z + 20.0)]
        if mv["a"] is not None:
            pts.append(mv["a"])
        self._view = self._fit_view(pts)
        self._draw()
        self.lbl_info.config(text=self._describe("primary", mv))

    def _hit(self, x, y, radius=7.0):
        """The recipe point nearest to canvas (x, y), within `radius` pixels."""
        if not self._hits or not len(self._hits[0]):
            return None
        xy, refs = self._hits
        d2 = (xy[:, 0] - x) ** 2 + (xy[:, 1] - y) ** 2
        k = int(np.argmin(d2))
        return refs[k] if d2[k] <= radius * radius else None

    # -- mouse ------------------------------------------------------------
    def _on_wheel(self, e):
        self._zoom_at(e.x, e.y, 1.25 if e.delta > 0 else 0.8)

    def _on_press(self, e):
        self._drag = (e.x, e.y, e.x, e.y)

    def _on_motion_drag(self, e):
        if not self._drag or not self._shown():
            return
        x0, y0, lx, ly = self._drag
        s, ox, oy = self._current_view()
        self._view = (s, ox + e.x - lx, oy + e.y - ly)
        self._drag = (x0, y0, e.x, e.y)
        self._draw()

    def _on_release(self, e):
        """A click that did not drag picks the point, or the pass, under the cursor."""
        drag, self._drag = self._drag, None
        if not drag or abs(e.x - drag[0]) + abs(e.y - drag[1]) > 3:
            return
        hit = self._hit(e.x, e.y)
        if hit is not None:
            self._mark = hit
            src, mv = hit
            if src == "primary" and mv["path"] is not None and self.tree.exists(str(mv["path"])):
                self.tree.selection_set(str(mv["path"]))
                self.tree.see(str(mv["path"]))
            else:
                self._draw()
            self.lbl_info.config(text=self._describe(src, mv))
            return
        i = self._pass_at(e.x, e.y)
        if i is not None and self.tree.exists(str(i)):
            self.tree.selection_set(str(i))
            self.tree.see(str(i))

    def _on_double(self, e):
        i = self._pass_at(e.x, e.y)
        if i is not None and self.tree.exists(str(i)):
            self.tree.selection_set(str(i))
            self.tree.see(str(i))
            self._zoom_selected()

    def _pass_at(self, x, y):
        c = self.canvas
        for item in reversed(c.find_overlapping(x - 4, y - 4, x + 4, y + 4)):
            for tag in c.gettags(item):
                if tag.startswith("pass") and tag[4:].isdigit():
                    return int(tag[4:])
        return None

    def _on_hover(self, e):
        """Cursor position in MACHINE numbers — the ones the SCL file carries —
        and, over a recipe point, which line it is."""
        if not self._shown():
            return
        s, ox, oy = self._current_view()
        x, z = self._plane_to_cam((e.x - ox) / s, (oy - e.y) / s)
        xm, zm = machine_transform(self.app.params)[0](x, z)
        self.lbl_cursor.config(text=t("scl_cursor").format(x=f"{xm:.2f}", z=f"{zm:.2f}"))
        hit = self._hit(e.x, e.y)
        if hit is not None:
            self.lbl_info.config(text=self._describe(*hit))
        elif self._mark is not None:
            self.lbl_info.config(text=self._describe(*self._mark))

    # -- drawing --------------------------------------------------------
    def _layer_on(self, key):
        v = self._layer_vars.get(key)
        return bool(v.get()) if v is not None else True

    def _draw(self):
        c = self.canvas
        c.delete("all")
        self._hits = None
        if not self._shown():
            return
        W, H = self._canvas_size()
        if W < 60 or H < 60:
            return
        s, ox, oy = self._current_view()
        _plane = self._plane

        def cxy(p):
            h, v = _plane(p[0], p[1])
            return ox + h * s, oy - v * s          # canvas Y grows downward

        def coords(pts_xz):
            out = []
            for p in pts_xz:
                out += cxy(p)
            return out

        sel = set(self._selected_passes())
        hidden = self._hidden
        rows = {r["i"]: r for r in self._rows()}
        moves, _, _ = self._primary()
        feed_on = self._layer_on("feed")
        # Scale over what is SHOWN: one very slow line elsewhere (a 10 mm/min cut
        # in 280926) would otherwise squeeze every visible pass into one colour.
        fl = [mv["f"] for mv in moves if not mv["rapid"] and mv["f"] > 0
              and not (mv["path"] is not None and mv["path"] in hidden)]
        f_lo, f_hi = (min(fl), max(fl)) if fl else (0, 1)
        hit_xy, hit_ref = [], []

        # Intended path first (background), then the moves, then marks on top.
        if self._layer_on("full"):
            for i, p in enumerate(self._full_paths()):
                if i in hidden:
                    continue
                p = np.asarray(p, float)
                if len(p) >= 2:
                    c.create_line(*coords((q[0], q[2]) for q in p),
                                  fill=_COLOUR["full"], width=1)

        def visible(mv):
            """ONE visibility rule for both recipes — the shown one and the
            comparison file: its pass is not hidden and its kind's box is ticked."""
            if mv["path"] is not None and mv["path"] in hidden:
                return False
            return self._layer_on("plc" if mv["kind"] == "cut" else mv["kind"])

        show_pts = self._layer_on("points")
        show_stops = self._layer_on("stops")

        # Comparison file: same boxes, same hidden passes, its own light grey —
        # under the shown recipe so the two can be told apart where they differ.
        if self._cmp is not None and self._layer_on("compare"):
            for mv in self._cmp["moves"]:
                if mv["a"] is None or not visible(mv):
                    continue
                on = mv["path"] in sel if mv["path"] is not None else False
                c.create_line(*coords((mv["a"], mv["b"])), fill=_COMPARE,
                              width=2 if on else 1,
                              dash=(4, 3) if mv["rapid"] else None)
                x, y = cxy(mv["b"])
                if show_pts and mv["kind"] == "cut":
                    c.create_rectangle(x - 1.5, y - 1.5, x + 1.5, y + 1.5,
                                       fill=_COMPARE, outline=_COMPARE)
                if show_stops and mv["stop"]:
                    c.create_rectangle(x - 4, y - 4, x + 4, y + 4,
                                       outline=_COMPARE, dash=(2, 2))
                hit_xy.append((x, y))
                hit_ref.append(("compare", mv))

        for mv in moves:
            if mv["a"] is None or not visible(mv):
                continue
            k = mv["kind"]
            path = mv["path"]
            is_pass = k == "cut"
            on = path in sel if path is not None else False
            if is_pass:
                r = rows.get(path)
                colour = _FLAT if (r and r.get("flattened")) else _COLOUR["plc"]
                width = 3 if on else 1
            else:
                colour = _COLOUR[k]
                width = 2 if on else 1
            if feed_on and not mv["rapid"]:
                colour = feed_colour(mv["f"], f_lo, f_hi)
                width = max(width, 2)
            tags = (f"pass{path}",) if path is not None else ()
            c.create_line(*coords((mv["a"], mv["b"])), fill=colour, width=width,
                          dash=(4, 3) if mv["rapid"] else None, tags=tags)
            if show_pts and is_pass:        # retained points = what the PLC gets
                x, y = cxy(mv["b"])
                rr = 3 if on else 2
                c.create_oval(x - rr, y - rr, x + rr, y + rr,
                              fill=colour, outline=colour, tags=tags)
            hit_xy.append(cxy(mv["b"]))
            hit_ref.append(("primary", mv))

        # Where the machine stands still: the end of every feed line that does
        # not blend into the next one (plan_continuous_motion's own rule).
        if show_stops:
            for mv in moves:
                if not mv["stop"] or not visible(mv):
                    continue
                x, y = cxy(mv["b"])
                c.create_rectangle(x - 3, y - 3, x + 3, y + 3, outline=_STOP, width=1)

        if self._mark is not None:
            x, y = cxy(self._mark[1]["b"])
            c.create_oval(x - 7, y - 7, x + 7, y + 7, outline=_MARK, width=2)

        if feed_on and fl:
            # Legend: slow → fast, with the recipe's real numbers at the ends.
            x0, y0, bw = W - 190, 10, 120
            for k in range(24):
                c.create_rectangle(x0 + k * bw / 24.0, y0, x0 + (k + 1) * bw / 24.0, y0 + 8,
                                   fill=feed_colour(k, 0, 23), outline="")
            c.create_text(x0 - 4, y0 + 4, anchor="e", fill="#c9d1d9",
                          font=("Arial", 8), text=str(f_lo))
            c.create_text(x0 + bw + 4, y0 + 4, anchor="w", fill="#c9d1d9",
                          font=("Arial", 8), text=f"{f_hi} mm/min")

        self._hits = (np.asarray(hit_xy, float).reshape(-1, 2), hit_ref)

        # #102: say which way this actually got drawn — it is no longer fixed.
        _or = self._orient
        _hz, _hx = t("scl_axis_z"), t("scl_axis_x")
        _h, _v = ((_hz, _hx) if _or.z_horizontal else (_hx, _hz))
        _h += " →" if _or.h_sign > 0 else " ←"
        _v += " ↑" if _or.v_sign > 0 else " ↓"
        c.create_text(8, H - 8, anchor="w", fill="#5b6673",
                      font=("Arial", 7), text=t("scl_axis_hint").format(h=_h, v=_v))
