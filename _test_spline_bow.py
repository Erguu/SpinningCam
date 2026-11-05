# -*- coding: utf-8 -*-
"""Headless tests for the SPLINE BOW (`spline_bow`, `spline_bow_bias`, 2026-11-02).

The spline's P2→P3 part gets the same kind of bow the linear exit leg has,
without moving P1/P2/P3 (pass angle and reach keep their meaning).

1. REGRESSION vs git HEAD: programs that do not set spline_bow are
   byte-identical — including spline ops carrying a LEFTOVER exit_bow (352 such
   ops exist in the shop's saved programs) and linear ops using exit_bow, whose
   clearance fitting was moved into the shared _fit_bow.
2. The bow does what it says: ends pinned, the path up to P2 untouched, peak
   height = the typed mm, no new corner at P2, sign = side, bias = peak position.
3. Clearance: the bow never brings any point closer to the part than
   min(op clearance, where the un-bowed spline already was)."""
import numpy as np
from mandrel_analyzer import MandrelManager
from path_generator import PathGenerator

mgr = MandrelManager(); mgr.create_default_cone(); mgr.update_geometry(0, 0, 0, 0.0, 0.0)
pg = PathGenerator()

fails = 0
def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1

R_TOOL = 25.0
CLR = 2.0

def make_params(**op_over):
    op = {"type": "roughing", "count": 1, "start_z": 30.0, "r_tool": R_TOOL,
          "clearance": CLR, "p1_x": 40.0, "p1_z": 50.0, "p3_x": 30.0, "p3_z": -25.0,
          "pass_shape": "spline", "direction": "forward", "p2_radius": 0.0}
    op.update(op_over)
    return {"operations": [op], "auto_calc_angle": False, "min_safety_gap": 0.0,
            "final_part_thickness_on_mandrel": 0.0, "shell_thickness": 0.0,
            "collision_resolution": 0.1, "gcode_resolution": 0.05}

def build(gen=None, **op_over):
    g = gen if gen is not None else pg
    return np.asarray(g.calculate_paths(make_params(**op_over), {}, mgr)[0][0], dtype=float)

def clearances(path):
    out = []
    for x, _y, z in path:
        zc = min(max(z, mgr.props["min_z"]), mgr.props["top_z"])
        out.append(abs(x) - (max(0.0, mgr.get_radius_fast(zc)) + R_TOOL))
    return np.array(out)

def max_turn_deg(pts):
    d = np.diff(pts, axis=0)
    n = np.linalg.norm(d, axis=1)
    d = d[n > 1e-9] / n[n > 1e-9][:, None]
    dots = np.clip(np.einsum("ij,ij->i", d[:-1], d[1:]), -1.0, 1.0)
    return float(np.degrees(np.arccos(dots)).max())

# ─────────────────────────────────────────────────────────────────────────
# 1. REGRESSION vs git HEAD
# ─────────────────────────────────────────────────────────────────────────
def load_head_generator():
    import subprocess, tempfile, os, importlib.util
    src = subprocess.check_output(["git", "show", "HEAD:path_generator.py"],
                                  encoding="utf-8", errors="replace")
    fd, tmp = tempfile.mkstemp(suffix="_pg_head.py"); os.close(fd)
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(src)
    spec = importlib.util.spec_from_file_location("path_generator_head", tmp)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.PathGenerator()

pg_old = load_head_generator()
CASES = [
    ("spline, no bow",                      {}),
    ("spline, spline_bow empty",            {"spline_bow": ""}),
    ("spline, spline_bow 0",                {"spline_bow": 0.0}),
    ("spline + LEFTOVER exit_bow 5",        {"exit_bow": 5.0}),
    ("spline + rot 10",                     {"rot": 10.0}),
    ("linear_approach + exit_bow (trim)",   {"pass_shape": "linear_approach", "exit_bow": 12.0}),
    ("linear_approach + exit_bow (clamp)",  {"pass_shape": "linear_approach", "exit_bow": -40.0,
                                             "exit_bow_trim": False}),
    ("linear_approach + exit_bow (trim, into part)",
                                            {"pass_shape": "linear_approach", "exit_bow": -40.0}),
    ("linear_full + exit_bow",              {"pass_shape": "linear_full", "exit_bow": 12.0,
                                             "exit_bow_bias": 0.3}),
    ("linear + spline_bow (ignored)",       {"pass_shape": "linear_approach", "spline_bow": 9.0}),
]
for label, kw in CASES:
    a, b = build(pg_old, **kw), build(**kw)
    check(a.shape == b.shape and np.array_equal(a, b), f"HEAD-identical: {label}")

# ─────────────────────────────────────────────────────────────────────────
# 2. Geometry
# ─────────────────────────────────────────────────────────────────────────
U = build()
B = build(spline_bow=8.0)
check(U.shape == B.shape, "same point count (bow only moves points)")
diff = np.linalg.norm(B - U, axis=1)
check(np.allclose(B[0], U[0]) and np.allclose(B[-1], U[-1]), "P1 and P3 pinned")
k = int(np.argmax(diff > 1e-9))
check(k > 5, f"path up to P2 untouched (first moved point #{k} of {len(U)})")
check(abs(diff.max() - 8.0) < 0.15, f"peak offset = typed bow (got {diff.max():.3f} mm)")
check(max_turn_deg(B) < max_turn_deg(U) + 1.0,
      f"no new corner at P2 (max turn {max_turn_deg(U):.2f}° -> {max_turn_deg(B):.2f}°)")

Bn = build(spline_bow=-8.0)
check(np.mean(B[k:, 2] - U[k:, 2]) > 0 > np.mean(Bn[k:, 2] - U[k:, 2]),
      "+ leans to the mandrel top (+Z), − toward the base")

def peak_frac(P):
    d = np.linalg.norm(P - U, axis=1)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(U[k - 1:], axis=0), axis=1))])
    return s[int(np.argmax(d[k - 1:]))] / s[-1]
f3, f7 = peak_frac(build(spline_bow=8.0, spline_bow_bias=0.3)), \
         peak_frac(build(spline_bow=8.0, spline_bow_bias=0.7))
check(f3 < 0.45 < 0.55 < f7, f"bias moves the peak (0.3 -> {f3:.2f}, 0.7 -> {f7:.2f})")

# ─────────────────────────────────────────────────────────────────────────
# 3. Clearance
# ─────────────────────────────────────────────────────────────────────────
cu = clearances(U)
for bow in (-8.0, -25.0, -60.0, 25.0):
    cb = clearances(build(spline_bow=bow))
    floor = np.minimum(CLR, cu)
    worst = float((floor - cb).max())
    check(worst < 1e-3, f"bow {bow:+.0f}: never closer than min(op clearance, old spline) "
                        f"(worst {worst:+.4f} mm)")

print()
print("ALL PASS" if fails == 0 else f"{fails} FAIL(S)")
raise SystemExit(1 if fails else 0)
