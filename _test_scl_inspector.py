# -*- coding: utf-8 -*-
"""Headless tests for the SCL Inspector's analysis layer.

The window is a viewer, but its NUMBERS are the whole point — if the flattened-
curve flag is wrong it is worse than no viewer at all. `analyze_plc_output` is
deliberately Tk-free so it can be tested directly."""
import numpy as np
from mandrel_analyzer import MandrelManager
from path_generator import PathGenerator
from ui.dialogs.scl_inspector import (analyze_plc_output, _chord_bulge, _poly_dev,
                                      machine_transform, gcode_motion_kinds,
                                      heuristic_kinds, read_scl, line_ref,
                                      stops_after, build_moves, recipe_from_converter)
from i18n import t

fails = 0
def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1

mgr = MandrelManager(); mgr.create_default_cone(); mgr.update_geometry(0, 0, 0, 0.0, 0.0)

def params(tol=0.5, curl=-60.0, auto=False, budget=350, count=4):
    op = {"type": "roughing", "name": "Rough A", "count": count,
          "start_z": 10.0, "end_z": 50.0, "r_tool": 25.0, "clearance": 0.0,
          "p1_x": 40.0, "p1_z": 50.0, "p3_x": 30.0, "p3_z": -25.0,
          "pass_shape": "linear_approach", "direction": "forward", "p2_radius": 2.0,
          "exit_mid_t": 0.5}
    if curl:
        op["exit_mid_radius"] = curl
    return {"operations": [op], "auto_calc_angle": False, "min_safety_gap": -999.0,
            "final_part_thickness_on_mandrel": 0.0, "shell_thickness": 0.0,
            "collision_resolution": 0.5, "gcode_resolution": 2.0,
            "plc_mode": True, "plc_tolerance": tol, "plc_exit_tolerance": tol,
            "plc_auto_tune": auto, "plc_target_lines": budget}

def run(**kw):
    p = params(**kw)
    pg = PathGenerator()
    pg.calculate_paths(p, {}, mgr)
    pg.last_mandrel_mgr = mgr
    return pg, analyze_plc_output(pg, p), p

# ── geometry helpers ────────────────────────────────────────────────────
straight = np.stack([np.linspace(0, 10, 40), np.zeros(40), np.zeros(40)], axis=1)
check(_chord_bulge(straight) < 1e-9, "helper: a straight run has zero bulge")
th = np.linspace(0, 0.6, 60)
arc = np.stack([20 * np.sin(th), np.zeros(60), 20 * (1 - np.cos(th))], axis=1)
check(abs(_chord_bulge(arc) - 20 * (1 - np.cos(0.3))) < 0.05,
      f"helper: arc bulge matches the sagitta formula ({_chord_bulge(arc):.3f} mm)")
check(_poly_dev(arc, np.vstack([arc[0], arc[-1]])) > 0.5,
      "helper: deviation from a chord is measured, not assumed")

# ── no paths ────────────────────────────────────────────────────────────
check(analyze_plc_output(PathGenerator(), params())["ok"] is False,
      "no calculated paths → ok=False instead of raising")

# ── PLC mode off: the SCL ships every point, so there is no thinned route ──
_off = params(); _off["plc_mode"] = False
_pg_off = PathGenerator(); _pg_off.calculate_paths(_off, {}, mgr)
_d_off = analyze_plc_output(_pg_off, _off)
check(_d_off["ok"] is False and _d_off["reason"] == "plc_off",
      "PLC mode off → nothing to inspect (reason plc_off), not a made-up route")

# ── coarse tolerance flattens the curl and SAYS SO ──────────────────────
pg, d, p = run(tol=0.5)
check(d["ok"], "analysis runs on a real program")
check(d["source"] == "manual" and abs(d["tolerance"] - 0.5) < 1e-9,
      "manual tolerance reported when auto-tune is off")
check(d["dec_points"] < d["full_points"],
      f"decimation reduces points ({d['full_points']} → {d['dec_points']})")
bulges = [r["bulge"] for r in d["passes"]]
check(all(0.2 < b < 2.0 for b in bulges),
      f"curl's OWN bulge measured, not the whole exit's "
      f"(R60 → {min(bulges):.2f}–{max(bulges):.2f} mm; sagitta L²/8R for these "
      f"tails ≈ 0.5, whole-exit bulge would read several mm)")
degraded = [r for r in d["passes"] if r["state"] in ("flat", "coarse")]
check(len(degraded) > 0,
      f"R60 curl at 0.5mm tolerance is reported as degraded "
      f"({len(degraded)}/{len(d['passes'])} passes: "
      f"{sorted({r['state'] for r in degraded})})")

# A coarser tolerance than the bulge itself ⇒ the curve can vanish outright.
_pg, d_coarse, _ = run(tol=2.0)
check(any(r["state"] == "flat" for r in d_coarse["passes"]),
      "tolerance above the curl's bulge ⇒ flagged FLAT (curve may vanish)")

# ── fine tolerance keeps it, and the flags clear ────────────────────────
pg2, d2, _ = run(tol=0.02)
check(all(r["state"] == "ok" for r in d2["passes"]),
      "at 0.02mm tolerance every pass reports ok")
check(d2["dec_points"] > d["dec_points"],
      f"finer tolerance keeps more points ({d2['dec_points']} > {d['dec_points']})")
check(max(r["worst_dev"] for r in d2["passes"]) < max(r["worst_dev"] for r in d["passes"]),
      "finer tolerance lowers the worst path error")

# The FLAT flag must mean exactly one thing: the curve bulges less than the
# tolerance, so RDP is free to delete it entirely. Nothing looser.
_bad = None
for dd in (d, d2, d_coarse):
    for r in dd["passes"]:
        expect = (r["bulge"] > 0.02) and (r["bulge"] <= dd["exit_tolerance"])
        if r["flattened"] != expect:
            _bad = (dd["exit_tolerance"], r)
            break
    if _bad:
        break
check(_bad is None,
      "FLAT flag == (curve bulge <= exit tolerance) on every pass"
      + (f" — disagreed at tol={_bad[0]}, bulge={_bad[1]['bulge']:.3f}" if _bad else ""))

# ── worst_dev must respect the RDP guarantee ────────────────────────────
for dd, tol in ((d, 0.5), (d2, 0.02)):
    worst = max(r["worst_dev"] for r in dd["passes"])
    check(worst <= tol + 1e-6,
          f"worst error {worst:.4f} mm never exceeds the tolerance {tol} mm")

# ── a pass with no curl is not falsely flagged ──────────────────────────
pg3, d3, _ = run(tol=0.5, curl=None)
check(all(r["state"] == "ok" for r in d3["passes"]),
      "straight-exit passes are never flagged (nothing to lose)")
check(all(r["bulge"] <= 0.02 for r in d3["passes"]),
      "straight-exit passes report no curve bulge")

# ── auto-tune path: reports the FITTED tolerance, not the manual one ────
pg4, d4, _ = run(tol=0.5, auto=True, budget=60)
check(d4["source"] == "auto", "auto-tune result is used when enabled")
check(abs(d4["tolerance"] - 0.5) > 1e-6,
      f"fitted tolerance differs from the manual 0.5 (got {d4['tolerance']:.4f})")
if d4["lines"] is not None and d4["budget"]:
    check(d4["lines"] <= d4["budget"],
          f"reported line count fits the budget ({d4['lines']} <= {d4['budget']})")

# ── every move: read back from the recipe, landing on the right pass ─────
_to_m, _to_c = machine_transform({"machine_origin_x": 12.0, "machine_origin_z": -3.0,
                                  "machine_invert_x": True, "machine_invert_z": True,
                                  "machine_gcode_offset_x": 5.0,
                                  "machine_gcode_offset_z": 7.0,
                                  "machine_output_diameter_mode": True})
_rt = _to_c(*_to_m(31.5, -8.25))
check(abs(_rt[0] - 31.5) < 1e-9 and abs(_rt[1] + 8.25) < 1e-9,
      "machine_transform: to_cam undoes to_machine (origin, invert, offset, diameter)")

_pgm, _dm, _pm = run(tol=0.5, count=3)
_mv = _dm["moves"]
_kinds = {m["kind"] for m in _mv}
check({"cut", "approach"} <= _kinds, f"moves include cuts and approaches ({sorted(_kinds)})")
check(sorted({m["path"] for m in _mv if m["kind"] == "cut"}) == list(range(len(_dm["dec_paths"]))),
      "one cut group per pass, numbered like the passes")
_worst = 0.0
for m in _mv:
    if m["kind"] in ("cut", "approach"):
        _dec = np.asarray(_dm["dec_paths"][m["path"]], float)[:, [0, 2]]
        _worst = max(_worst, float(np.min(np.linalg.norm(_dec - np.asarray(m["b"]), axis=1))))
check(_worst < 0.002, f"recipe points read back onto their own pass ({_worst:.4f} mm) — "
      "if this fails, generate_gcode's transform changed and machine_transform must follow")
check([m["g"] for m in _mv] == sorted(m["g"] for m in _mv) and len(_dm["recipe"]) == _dm["lines"],
      "moves carry the recipe's own line numbers, in order")

# The label heuristic (used for .scl files) must agree with the tags on what
# matters: which lines are the pass cuts, and which pass they belong to.
_tag = gcode_motion_kinds(_pgm.generate_gcode(params=dict(_pm, plc_tolerance=_dm["tolerance"],
                                                          plc_exit_tolerance=_dm["exit_tolerance"]),
                                              for_recipe=True))
_heu = heuristic_kinds(_dm["recipe"])
check(len(_tag) == len(_heu) and all((a[0] == "cut") == (b[0] == "cut") and
                                     (a[0] != "cut" or a[1] == b[1])
                                     for a, b in zip(_tag, _heu)),
      "label heuristic finds the same pass cuts as the G-code tags")

# Tagged lines of every kind, parsed from a hand-written recipe.
_g = """G0 X0 Z0
G0 Z50.000 (Home Z)
G0 X10.000 Z1.000 (Op1 P1)
G1 X11.000 Z2.000 F500 (Op1 P1)
G1 X12.000 Z3.000 (Op1 P1)
G0 X20.000 Z3.000 (Retract Op1 P1)
G1 F300
M41 P2 (Clamp On)
G1 X12.000 Z4.000 F300 (Link Op1 P2)
G1 X13.000 Z5.000 (Op1 P2)
G1 X30.000 Z30.000 F100 (Point Op2)
G0 Z74.000
G0 X174.000"""
_gk = gcode_motion_kinds(_g)
check(_gk == [("toolchange", None), ("toolchange", None), ("approach", 0), ("cut", 0),
              ("cut", 0), ("retract", 0), ("link", 1), ("cut", 1), ("point", None),
              ("toolchange", None), ("toolchange", None)],
      f"gcode_motion_kinds sorts every tagged move, skips feed-only and M lines ({_gk})")

# The PLC's stop rule: CMD=2 blends only into a following feed line.
_L = [{"cmd": 2, "f": 500}, {"cmd": 2, "f": 400}, {"cmd": 1, "f": 400},
      {"cmd": 2, "f": 300}, {"cmd": 0, "f": 0}, {"cmd": 2, "f": 300}]
check([stops_after(_L, i) for i in range(len(_L))] == [False, False, True, True, False, True],
      "full stop: after CMD=1, before a rapid, at the end — never between blending CMD=2")

# ── item 1: markers are counted like the export counts them ─────────────
from export_manager import ExportManager
_pmk = params(tol=0.5, auto=True, budget=60, count=4)
_pmk["plc_pass_markers"] = True
_pgk = PathGenerator(); _pgk.calculate_paths(_pmk, {}, mgr); _pgk.last_mandrel_mgr = mgr
_dk = analyze_plc_output(_pgk, _pmk)
_fl = _pgk.measure_min_clearance(_pgk.last_calculated_paths, _pmk)
_ek = ExportManager.auto_fit_plc_tolerance(_pgk, _pmk, 60, _fl, emit_pass_markers=True)
check(abs(_dk["tolerance"] - _ek["tolerance"]) < 1e-9 and _dk["lines"] == _ek["lines"],
      f"with pass markers the inspector fits the export's tolerance "
      f"({_dk['tolerance']:.4f} vs {_ek['tolerance']:.4f}, {_dk['lines']} vs {_ek['lines']} lines)")
check(any(r["cmd"] in (50, 51) for r in _dk["recipe"]), "and its recipe carries the markers")

# ── item 4: an .scl file reads back line for line ───────────────────────
from recipe_to_scl import GCodeToSCLConverter, continuous_settings
_pc = dict(_pm, plc_continuous=True, plc_pass_markers=True,
           plc_tolerance=_dm["tolerance"], plc_exit_tolerance=_dm["exit_tolerance"])
_conv = GCodeToSCLConverter(emit_pass_markers=True, continuous_motion=continuous_settings(_pc))
_conv.parse_gcode(_pgm.generate_gcode(params=_pc, for_recipe=True))
_scl = _conv.generate_scl("DB_Test", "T", force=True, chunk_size=7,
                          params={"turret_slots": [{"code": 101}]})
_rd = read_scl(_scl)
_want = recipe_from_converter(_conv.lines)
check(_rd["chunk"] == 7 and len(_rd["lines"]) == len(_want)
      and all(abs(a["x"] - b["x"]) < 5e-4 and abs(a["z"] - b["z"]) < 5e-4
              and (a["g"], a["f"], a["cmd"], a["param"], a["label"])
              == (b["g"], b["f"], b["cmd"], b["param"], b["label"])
              for a, b in zip(_rd["lines"], _want)),
      f"read_scl returns the converter's lines, numbers and labels ({len(_rd['lines'])} lines)")
check(line_ref(0, 7) == "Lines1[0]" and line_ref(15, 7) == "Lines3[1]" and line_ref(5, None) == "Lines[5]",
      "line_ref names a line the way the file does")
_fm = build_moves(_rd["lines"], None, machine_transform(_pc)[1])
check(any(m["cmd"] == 2 for m in _fm) and any(m["stop"] for m in _fm),
      "a continuous file shows CMD=2 lines and full stops")

# ── read-only: analysis must not mutate params or stored paths ──────────
p_before = params(tol=0.5, auto=True, budget=60)
pg5 = PathGenerator(); pg5.calculate_paths(p_before, {}, mgr); pg5.last_mandrel_mgr = mgr
snap = {k: (list(v) if isinstance(v, list) else v) for k, v in p_before.items()}
paths_before = [np.array(x, copy=True) for x in pg5.last_calculated_paths]
analyze_plc_output(pg5, p_before)
check(p_before["plc_tolerance"] == snap["plc_tolerance"]
      and p_before["plc_mode"] == snap["plc_mode"],
      "analysis does not mutate params")
check(all(np.array_equal(a, b) for a, b in zip(paths_before, pg5.last_calculated_paths)),
      "analysis does not mutate the calculated paths")

# ── widget smoke: the window must build, populate and redraw ────────────
try:
    import tkinter as tk
    from ui.dialogs.scl_inspector import SclInspectorDialog

    class _AppStub:
        pass

    root = tk.Tk(); root.withdraw()
    stub = _AppStub()
    stub.path_gen, stub.params = pg, p
    dlg = SclInspectorDialog(root, stub)
    # The canvas deliberately refuses to draw before it has a real size, so the
    # window has to be mapped for the drawing path to be exercised at all.
    dlg.deiconify()
    dlg.update()
    n_rows = len(dlg.tree.get_children())
    check(n_rows == len(d["passes"]), f"window lists every pass ({n_rows} rows)")
    check(bool(dlg.lbl_head.cget("text")), "header line is populated")
    dlg.tree.selection_set(dlg.tree.get_children()[0])
    dlg._draw()                                   # selection redraw must not raise
    check(len(dlg.canvas.find_all()) > 0, "canvas draws the overlay")
    dlg.refresh()                                 # re-entrant refresh must not raise
    check(len(dlg.tree.get_children()) == n_rows, "refresh is idempotent")

    # Follows the program: a change is picked up after it has held for one
    # watch tick (debounce), with no Refresh press.
    calls = []
    _orig = dlg.refresh
    dlg.refresh = lambda: (calls.append(1), _orig())
    dlg._watch(); dlg._watch()
    check(calls == [], "no change → watcher does not re-analyse")
    p["plc_tolerance"] = 0.25
    dlg._watch()
    check(calls == [], "a fresh change waits one tick (debounce)")
    dlg._watch()
    check(len(calls) == 1 and "0.250" in dlg.lbl_head.cget("text"),
          "a change that held for a tick refreshes the window on its own")
    dlg._watch()
    check(len(calls) == 1, "and only once")
    pg.last_calculated_paths = list(pg.last_calculated_paths)   # a recalculation
    dlg._watch(); dlg._watch()
    check(len(calls) == 2, "a recalculation (new paths list) refreshes too")
    p["plc_mode"] = False
    dlg._watch(); dlg._watch()
    check(len(dlg.tree.get_children()) == 0
          and dlg.lbl_head.cget("text") == t("scl_plc_off"),
          "turning PLC mode off empties the window and shows the note")
    p["plc_mode"] = True; p["plc_tolerance"] = 0.5
    dlg.refresh(); dlg.update()

    # Layers: switching a move type off removes exactly its lines.
    def _n():
        return len(dlg.canvas.find_all())
    n_all = _n()
    dlg._layer_vars["approach"].set(False); dlg._draw()
    check(_n() < n_all, "unticking 'rapid to pass start' removes those lines")
    dlg._layer_vars["approach"].set(True); dlg._draw()
    check(_n() == n_all, "ticking it again brings them back")

    # Hiding passes.
    first = dlg.tree.get_children()[0]
    dlg._set_hidden({int(first)})
    check(dlg.tree.set(first, "show") == "☐" and _n() < n_all,
          "hiding a pass unticks its row and removes its lines")
    dlg._hide_all()
    check(all(dlg.tree.set(i, "show") == "☐" for i in dlg.tree.get_children()),
          "Hide all unticks every row")
    dlg._show_all()
    check(_n() == n_all, "Show all restores the full drawing")
    dlg.tree.selection_set(first); dlg._only_selected()
    check(dlg._hidden == set(range(1, n_rows)), "Show only selected hides every other pass")
    dlg._show_all()

    # Zoom / pan / zoom-to-pass.
    s0 = dlg._current_view()[0]
    dlg._zoom_at(100, 100, 1.25)
    check(abs(dlg._current_view()[0] / s0 - 1.25) < 1e-9, "wheel zoom scales the view")
    dlg._fit()
    check(dlg._view is None, "Fit all returns to the fitted view")
    dlg.tree.selection_set(first); dlg._zoom_selected()
    check(dlg._view is not None and dlg._view[0] >= s0 - 1e-9,
          "Zoom to selected zooms in on that pass")
    dlg._fit()
    # A click on a pass line selects its row.
    dlg.tree.selection_set(()); dlg._draw()
    _items = dlg.canvas.find_withtag("pass1")
    if _items:
        _x1, _y1, _x2, _y2 = dlg.canvas.bbox(_items[0])
        _co = dlg.canvas.coords(_items[0])
        _hit = dlg._pass_at(int(_co[0]), int(_co[1]))
        check(_hit is not None, f"a click on a drawn pass finds it ({_hit})")

    # Item 2: feed colours and full stops — each behind its own checkbox.
    dlg._fit(); n0 = _n()
    dlg._layer_vars["stops"].set(True); dlg._draw()
    n_stops = _n()
    check(n_stops > n0, "ticking 'full stops' draws the stop marks")
    dlg._layer_vars["stops"].set(False); dlg._draw()
    check(_n() == n0, "unticking it removes them again")
    dlg._layer_vars["feed"].set(True); dlg._draw()
    check(_n() > n0, "ticking 'colour by feed' draws the feed legend")
    dlg._layer_vars["feed"].set(False); dlg._draw()
    check(_n() == n0, "unticking it restores the plain drawing")

    # Item 3: line numbers — go to a line, and read it back under the cursor.
    _cut = next(m for m in dlg._data["moves"] if m["kind"] == "cut" and m["a"] is not None)
    dlg.var_goto.set(str(_cut["g"])); dlg._goto_line()
    check(dlg._mark is not None and dlg._mark[1]["g"] == _cut["g"],
          "Go to line marks that recipe line")
    check(f"{_cut['g']} (" in dlg.lbl_info.cget("text"),
          f"and names it ({dlg.lbl_info.cget('text')!r})")
    _hx, _hy = dlg._hits[0][[r[1]["g"] for r in dlg._hits[1]].index(_cut["g"])]
    check(dlg._hit(_hx + 2, _hy - 2)[1]["g"] == _cut["g"], "a point is found under the cursor")
    dlg._fit()

    # Item 4: an .scl file instead of the program, and a second one over it.
    import tempfile, os as _os
    _tmp = _os.path.join(tempfile.mkdtemp(), "DB_Test.scl")
    with open(_tmp, "w", encoding="utf-8") as _f:
        _f.write(_scl)
    dlg.open_file(_tmp)
    check(dlg._file is not None and "DB_Test.scl" in dlg.lbl_head.cget("text"),
          "Open .scl shows the file")
    check(len(dlg.tree.get_children()) == len(dlg._file["summary"]) and _n() > 0,
          "its passes fill the table and the drawing")
    dlg.compare_file(_tmp)
    n_cmp = _n()
    dlg._layer_vars["compare"].set(False); dlg._draw()
    check(_n() < n_cmp, "the comparison file has its own checkbox")
    dlg._layer_vars["compare"].set(True); dlg._draw()

    # Both recipes share ONE visibility: every box and every hidden pass applies
    # to the comparison file exactly as to the shown one.
    from ui.dialogs.scl_inspector import _COMPARE

    def _n_cmp():
        return sum(1 for i in dlg.canvas.find_all()
                   if dlg.canvas.type(i) == "line"
                   and dlg.canvas.itemcget(i, "fill") == _COMPARE)
    c_all = _n_cmp()
    for _key in ("approach", "retract"):
        _kinds_there = [m for m in dlg._cmp["moves"] if m["kind"] == _key and m["a"] is not None]
        if _kinds_there:
            dlg._layer_vars[_key].set(False); dlg._draw()
            check(_n_cmp() == c_all - len(_kinds_there),
                  f"unticking '{_key}' removes it from the comparison file too")
            dlg._layer_vars[_key].set(True); dlg._draw()
    dlg._layer_vars["stops"].set(True); dlg._draw()
    n_st = sum(1 for i in dlg.canvas.find_all() if dlg.canvas.type(i) == "rectangle"
               and dlg.canvas.itemcget(i, "outline") == _COMPARE
               and not dlg.canvas.itemcget(i, "fill"))       # points are filled squares
    check(n_st == sum(1 for m in dlg._cmp["moves"] if m["stop"] and m["a"] is not None),
          "full stops are marked on the comparison file too")
    dlg._layer_vars["stops"].set(False)
    dlg._set_hidden({0})
    check(_n_cmp() < c_all, "a hidden pass is hidden in the comparison file too")
    dlg._hide_all()
    check(set(dlg._cmp["summary"]) <= dlg._hidden,
          "Hide all reaches every pass of the comparison file")
    dlg._show_all()
    dlg._clear_compare(); dlg._use_program()
    check(dlg._file is None and dlg._cmp is None and len(dlg.tree.get_children()) == n_rows,
          "This program / Remove comparison go back")
    dlg.destroy(); root.destroy()
except Exception as exc:                          # noqa: BLE001
    check(False, f"widget smoke raised: {exc!r}")

print()
print("FAILURES:" if fails else "ALL PASS", fails if fails else "")
raise SystemExit(1 if fails else 0)
