# -*- coding: utf-8 -*-
"""Headless test: locked rows when a different mandrel model is loaded.

User decision 2026-10-24: on a new STEP the operator may let a locked row's
passes follow the new mandrel surface ("Clearance") and lock them again, while
the row's settings and PLC tolerance stay as tested.

    §1  the problem is real: after a model change the old lock is out of date
        and would send the old model's points
    §2  relock_for_new_model: the lock now matches the new model (not stale)
    §3  the row's settings are unchanged; the tested PLC tolerance is kept
        although the program's tolerance has changed since
    §4  a switched-off locked row is UNLOCKED (cannot be recalculated)
    §5  a locked row not in the list keeps its lock untouched
    §6  the frozen points ARE what the recipe now sends

Real engine, two synthetic cones; no fixtures needed.
Run:  conda run -n spinning_cam python _test_relock_new_model.py
"""
import copy
import sys

import numpy as np
from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeCone
from OCC.Core.gp import gp_Ax2, gp_Pnt, gp_Dir

import pass_lock as pl
from mandrel_analyzer import MandrelManager
from path_generator import PathGenerator

fails = 0


def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1


def cone(r_base, r_top, h):
    m = MandrelManager()
    m.raw_shape = BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)),
                                       r_base, r_top, h).Shape()
    m.update_geometry(0, 0, 0, 0.0, 0.0)
    return m


OLD = cone(60, 10, 100)      # the "18 konik"
NEW = cone(75, 20, 100)      # the "30 konik": same heights, bigger surface

BASE = {"type": "roughing", "enabled": True, "pass_shape": "linear_approach",
        "r_tool": 25.0, "clearance": 1.5, "p1_x": 40.0, "p1_z": 50.0,
        "p3_x": 30.0, "p3_z": -25.0, "count": 3, "start_z": 10.0, "end_z": 40.0,
        "pass_angle": 120.0, "reach": 40.0, "feed": 300.0}

params = {"operations": [dict(BASE, name="A"), dict(BASE, name="B", clearance=2.0),
                         dict(BASE, name="C (off)"), dict(BASE, name="D (not asked)")],
          "blank_radius": 90.0, "auto_calc_angle": False, "min_safety_gap": -999.0,
          "final_part_thickness_on_mandrel": 0.0, "shell_thickness": 0.0,
          "target_clearance": 0.0,
          "plc_mode": True, "plc_auto_tune": False,
          "plc_tolerance": 0.3, "plc_exit_tolerance": 0.3}
ops = params["operations"]

pg = PathGenerator()
pg.calculate_paths(params, {}, OLD)
locked, skipped = pl.lock_ops(pg, params, [0, 1, 2, 3])
check(locked == [0, 1, 2, 3], "setup: four rows locked on the old model")
ops[2]["enabled"] = False
settings_before = {i: pl.settings_of(ops[i]) for i in range(4)}
d_lock_before = copy.deepcopy(ops[3][pl.LOCK_KEY])

# The program's tolerance changed since locking (e.g. auto-tune on a new program).
params["plc_tolerance"] = params["plc_exit_tolerance"] = 0.8

# ── §1 the problem is real ────────────────────────────────────────────────
pg.calculate_paths(params, {}, NEW)
rep = pl.check_program(pg, params)
check(rep[0]["stale"] and rep[0]["shift"] > 1.0,
      "§1 after the model change the old lock is out of date (moved %.2f mm)"
      % rep[0]["shift"])

# ── §2 relock ─────────────────────────────────────────────────────────────
relocked, unlocked = pl.relock_for_new_model(pg, params, [0, 1, 2])
check(relocked == [0, 1], "§2 rows 1 and 2 locked again: %r" % relocked)
rep = pl.check_program(pg, params)
check(not rep[0]["stale"] and not rep[1]["stale"],
      "§2 the new locks are NOT out of date (shift %.4f / %.4f mm)"
      % (rep[0]["shift"], rep[1]["shift"]))

# ── §3 settings and tolerance as tested ───────────────────────────────────
check(all(pl.settings_of(ops[i]) == settings_before[i] for i in (0, 1)),
      "§3 row settings unchanged")
check(ops[0][pl.LOCK_KEY]["tol"] == 0.3 and ops[1][pl.LOCK_KEY]["tol"] == 0.3,
      "§3 tested PLC tolerance kept (0.3), not the program's new 0.8")

# ── §4 switched-off row is unlocked ───────────────────────────────────────
check(unlocked == [2] and not pl.is_locked(ops[2]),
      "§4 the switched-off locked row was unlocked, not left on old points")

# ── §5 a row not asked about is untouched ─────────────────────────────────
check(ops[3][pl.LOCK_KEY] == d_lock_before, "§5 row 4 (not in the list) keeps its old lock")

# ── §6 the frozen points are what the recipe sends ────────────────────────
p = dict(params, plc_tolerance=0.3, plc_exit_tolerance=0.3)
paths = pg.decimate_all_paths(0.3, 0.3, 0.0, params=p)
by_op = pl.op_path_indices(pl.path_owners(pg), ops)
same = all(np.allclose(np.asarray(fp), np.asarray(paths[j]))
           for i in (0, 1) for fp, j in zip(ops[i][pl.LOCK_KEY]["paths"], by_op[i]))
check(same, "§6 frozen points = the new model's recipe points at the tested tolerance")

print()
print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
sys.exit(1 if fails else 0)
