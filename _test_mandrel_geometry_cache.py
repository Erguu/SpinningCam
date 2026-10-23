# -*- coding: utf-8 -*-
"""Headless test: MandrelManager.update_geometry skips re-measuring unchanged input.

Measuring is 2-6 s on the shop's mandrels and ran again on every full scene
update (twice per STEP load, on every Blank radius / Mandrel X/Z slider edit)
with identical inputs (2026-10-24). The skip is only allowed if it can never
hand back a different answer than measuring again:

    §1  same inputs: skipped, and the state is IDENTICAL to a fresh measurement
    §2  every input re-measures when it changes: rotation x/y/z, offset x/z,
        scan resolution, mesh quality
    §3  a new shape re-measures (load / default cone / direct assignment) even
        when everything else is equal
    §4  geometry_would_change agrees with what update_geometry then does
    §5  a failure midway does not leave the skip armed

Run:  conda run -n spinning_cam python _test_mandrel_geometry_cache.py
"""
import sys

import numpy as np
from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeCone
from OCC.Core.gp import gp_Ax2, gp_Pnt, gp_Dir

from mandrel_analyzer import MandrelManager

fails = 0


def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1


def cone(r1=60, r2=10, h=100):
    return BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), r1, r2, h).Shape()


def state(m):
    return (dict(m.props), np.array(m.profile_z), np.array(m.profile_r))


def same(a, b):
    return (a[0] == b[0] and np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2]))


class Counting(MandrelManager):
    """Counts real measurements (the expensive ray scan)."""
    def __init__(self):
        super().__init__()
        self.scans = 0

    def _cache_mandrel_profile(self, *a):
        self.scans += 1
        return super()._cache_mandrel_profile(*a)


ARGS = (90.0, 0.0, 0.0, 5.0, 2.0)

# ── §1 ────────────────────────────────────────────────────────────────────
m = Counting(); m.raw_shape = cone()
m.update_geometry(*ARGS)
first = state(m)
m.update_geometry(*ARGS)
check(m.scans == 1, "§1 same inputs: measured once, second call skipped (%d scans)" % m.scans)
fresh = Counting(); fresh.raw_shape = m.raw_shape
fresh.update_geometry(*ARGS)
check(same(state(m), state(fresh)) and same(first, state(m)),
      "§1 skipped state is identical to a fresh measurement")
check(m.update_geometry(*(float(a) for a in ARGS)) is None and m.scans == 1,
      "§1 int vs float of the same number does not re-measure")

# ── §2 every input ────────────────────────────────────────────────────────
for i, name in enumerate(("rot_x", "rot_y", "rot_z", "offset_x", "offset_z")):
    args = list(ARGS)
    args[i] += 1.0
    n = m.scans
    m.update_geometry(*args)
    ref = MandrelManager(); ref.raw_shape = m.raw_shape; ref.update_geometry(*args)
    check(m.scans == n + 1 and same(state(m), state(ref)),
          "§2 %s changed: re-measured, equals a fresh measurement" % name)
m.update_geometry(*ARGS)
for attr, val in (("scan_resolution", 1.0), ("mesh_deflection", 0.2)):
    n = m.scans
    setattr(m, attr, val)
    m.update_geometry(*ARGS)
    check(m.scans == n + 1, "§2 %s changed: re-measured" % attr)

# ── §3 new shape ──────────────────────────────────────────────────────────
n = m.scans
m.raw_shape = cone(75, 20, 120)
m.update_geometry(*ARGS)
check(m.scans == n + 1 and m.props["h"] > 110, "§3 direct shape assignment re-measures")
n = m.scans
m.create_default_cone()
m.update_geometry(*ARGS)
check(m.scans == n + 1, "§3 default cone re-measures")
n = m.scans
m.raw_shape = cone()          # equal geometry, different object: must not be trusted
m.update_geometry(*ARGS)
check(m.scans == n + 1, "§3 an equal-looking but NEW shape object re-measures")

# ── §4 ────────────────────────────────────────────────────────────────────
check(not m.geometry_would_change(*ARGS), "§4 would_change False right after measuring")
check(m.geometry_would_change(90.0, 0.0, 0.0, 6.0, 2.0), "§4 would_change True for a new offset")
check(MandrelManager().geometry_would_change(*ARGS), "§4 never measured: True")

# ── §5 failure midway ─────────────────────────────────────────────────────
class Breaks(MandrelManager):
    boom = True

    def _cache_mandrel_profile(self, *a):
        if Breaks.boom:
            raise RuntimeError("scan failed")
        return super()._cache_mandrel_profile(*a)

b = Breaks(); b.raw_shape = cone()
try:
    b.update_geometry(*ARGS)
except RuntimeError:
    pass
check(b.geometry_would_change(*ARGS), "§5 after a failed measurement the next call measures again")

print()
print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
sys.exit(1 if fails else 0)
