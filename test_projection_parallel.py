"""
Regression: projections must stay one-per-path, even when a pass has none.

Field report 2026-10-12 (operator's settings.json): the program would not
start. IndexError on projections[-1] in the reverse-pass branch of
calculate_paths.

At startup the STEP is not loaded yet, so the mandrel's Z range is the default
0..100. The operator's passes ran at Z~127-189, so every projection point was
filtered out and _create_and_store_pass appended NOTHING to the projection
list - while it did append the path. The lists drifted apart; the first
reverse pass then indexed a projection that did not exist. Without a reverse
pass it did not crash, but every later pass was paired with its neighbour's
projection.

Rather than depend on a geometry that lands outside the range, the mandrel's
Z range is pushed far below the passes - the same "nothing survives the
filter" state the field produced.

Checks:
  1. A forward + reverse pair calculates (crashed before the fix).
  2. projections and deviations have exactly one entry per path.
"""
import sys, os
sys.path.append(os.getcwd())

import numpy as np
from mandrel_analyzer import MandrelManager
from path_generator import PathGenerator


def op(direction):
    return {
        "type": "roughing",
        "tool_id": "T0101",
        "passes": 1,
        "feed": 800,
        "speed": 200,
        "r_tool": 30.0,
        "direction": direction,
    }


mgr = MandrelManager()
mgr.create_default_cone()
mgr.update_geometry(0, 0, 0, 0, 0)
# Every pass is now "outside the mandrel" for the projection filter.
mgr.props["min_z"] = -2000.0
mgr.props["top_z"] = -1000.0

params = {
    "mandrel_pos_x_offset": 0.0,
    "shell_thickness": 2.0,
    "operations": [op("forward"), op("reverse"), op("forward")],
    "feed": 800,
    "speed": 200,
}

pg = PathGenerator()
paths, projs, cps, devs, rapids, _ = pg.calculate_paths(params, {}, mgr)
print(f"[PASS] forward + reverse calculates: {len(paths)} paths")

assert len(paths) == 3, f"[SETUP] expected 3 paths, got {len(paths)}"
assert len(projs) == len(paths), \
    f"[FAIL] {len(projs)} projections for {len(paths)} paths"
assert len(devs) == len(paths), \
    f"[FAIL] {len(devs)} deviation arrays for {len(paths)} paths"
assert all(np.asarray(p).size == 0 for p in projs), \
    "[SETUP] a projection survived the filter - the test no longer exercises the field case"
print("[PASS] One (empty) projection per path.")

print("\n--- ALL CHECKS PASSED ---")
