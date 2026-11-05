# -*- coding: utf-8 -*-
"""Headless test: "Machine zero" reference for Cut / Bend / Point (2026-11-05).

The operator jogs to a spot, reads the HMI and types that number. The HMI
measures from machine zero; the CAM from the mandrel centre. With the
reference set to Machine zero the typed number must come out of the emitter
UNCHANGED — for every combination of origin, axis direction, work offset,
diameter mode and roller side.

What this pins:
1. Typed machine-zero X/Z == the X/Z in the .nc AND in the recipe G-code.
2. Machine zero is the same SPOT as the mandrel-mode value it converts from
   (the 3D view and the machine agree; the editor's "same spot" hint is right).
3. The two conversion helpers are exact inverses.
4. Ops without the new keys are untouched (golden net covers real programs).
"""
import itertools
import re

from path_generator import (PathGenerator, bend_x_to_real, machine_zero_to_real,
                            real_to_machine_zero, resolve_bend_points)


class _StubMgr:
    def __init__(self):
        self.props = {"top_z": 100.0, "min_z": 0.0, "max_radius": 50.0}
    def get_radius_fast(self, z): return 50.0
    def get_normal_at_z(self, z): return 1.0, 0.0
    def get_straightened_radius(self, z): return 50.0
    def get_straightened_normal(self, z): return 1.0, 0.0


def _machines():
    """Every machine-frame combination, including the real ID111-1 profile
    (negative side, origin = Safe Home -419.9 / -175)."""
    out = []
    for pos, use_home, inv_x, inv_z, offs, dia in itertools.product(
            (True, False), (True, False), (False, True), (False, True),
            ((0.0, 0.0), (12.5, -7.25)), (False, True)):
        out.append({
            "roller_positive_x_side": pos, "origin_use_home": use_home,
            "home_x": 300.0 if pos else -419.9, "home_z": -175.0,
            "machine_origin_x": 15.0, "machine_origin_z": -30.0,
            "machine_invert_x": inv_x, "machine_invert_z": inv_z,
            "machine_gcode_offset_x": offs[0], "machine_gcode_offset_z": offs[1],
            "machine_output_diameter_mode": dia,
        })
    return out


def _params(machine, ops):
    p = {"operations": ops, "retract_x": 50.0, "retract_z": 50.0,
         "mandrel_pos_x_offset": 0.0, "final_part_thickness_on_mandrel": 2.0,
         "shell_thickness": 0.0, "target_clearance": 2.0,
         "auto_calculate_paths": False}
    p.update(machine)
    return p


def _bend(**extra):
    op = {"type": "bending", "enabled": True, "count": 1, "tool_id": "T0303",
          "r_tool": 0.0, "retract_x": 50.0, "retract_z": 50.0,
          "feed": 50.0, "feed_mode": "mm_min", "speed": 300.0, "speed_mode": "RPM"}
    op.update(extra)
    return op


def _point(**extra):
    op = {"type": "point", "enabled": True, "count": 1, "tool_id": "T0303",
          "r_tool": 0.0, "point_motion": "synchronized", "point_rapid": True,
          "feed": 300.0, "speed": 300.0, "speed_mode": "RPM"}
    op.update(extra)
    return op


def _gcode(p, recipe=False):
    pg = PathGenerator()
    pg.calculate_paths(p, {}, _StubMgr())
    return pg, pg.generate_gcode(params=p, for_recipe=recipe).splitlines()


def _xz(line):
    x = re.search(r"X(-?\d+\.\d+)", line)
    z = re.search(r"Z(-?\d+\.\d+)", line)
    return float(x.group(1)), float(z.group(1))


def _op_lines(lines, tag):
    return [l for l in lines if tag in l and l.startswith(("G0", "G1"))]


# ── 1. helpers are inverses ────────────────────────────────────────────────
def test_round_trip_helpers():
    for m in _machines():
        for x, z in ((0.0, 0.0), (123.4, -56.7), (-419.9, -175.0)):
            rx, rz = machine_zero_to_real(m, x, z)
            bx, bz = real_to_machine_zero(m, rx, rz)
            assert abs(bx - x) < 1e-9 and abs(bz - z) < 1e-9, (m, x, z, bx, bz)
    # ID111-1: HMI = CAM + 419.9 / + 175
    m = {"origin_use_home": True, "home_x": -419.9, "home_z": -175.0}
    hx, hz = real_to_machine_zero(m, -100.0, 20.0)
    assert abs(hx - 319.9) < 1e-9 and abs(hz - 195.0) < 1e-9, (hx, hz)
    print("test_round_trip_helpers PASS")


# ── 2. Point: typed == emitted ─────────────────────────────────────────────
def test_point_typed_is_emitted():
    for m in _machines():
        for recipe in (False, True):
            p = _params(m, [_point(point_mode="machine_zero", point_x=287.5, point_z=41.25)])
            pg, lines = _gcode(p, recipe)
            ln = _op_lines(lines, "(Point Op1)")
            assert ln, lines
            x, z = _xz(ln[-1])
            assert (x, z) == (287.5, 41.25), (m, recipe, ln)
    print("test_point_typed_is_emitted PASS")


def test_point_same_spot_as_absolute():
    """Machine-zero values converted from an absolute point = same 3D marker."""
    for m in _machines():
        ax, az = 140.0 if m["roller_positive_x_side"] else -140.0, 30.0
        mx, mz = real_to_machine_zero(m, ax, az)
        pa, _ = _gcode(_params(m, [_point(point_mode="absolute", point_x=ax, point_z=az)]))
        pm, _ = _gcode(_params(m, [_point(point_mode="machine_zero", point_x=mx, point_z=mz)]))
        a, b = pa.last_point_markers[0], pm.last_point_markers[0]
        assert abs(a["x"] - b["x"]) < 1e-9 and abs(a["z"] - b["z"]) < 1e-9, (m, a, b)
    print("test_point_same_spot_as_absolute PASS")


# ── 3. Cut / Bend: typed == emitted ────────────────────────────────────────
def test_bend_typed_is_emitted():
    for m in _machines():
        for recipe in (False, True):
            op = _bend(plunge_ref="machine_zero",
                       plunge_start_x=330.0, plunge_start_z=60.5,
                       plunge_end_x=300.25, plunge_end_z=62.0)
            pg, lines = _gcode(_params(m, [op]), recipe)
            ln = _op_lines(lines, "(Op1 P1)")
            assert len(ln) >= 2, lines
            assert _xz(ln[0]) == (330.0, 60.5), (m, recipe, ln)
            assert _xz(ln[-1]) == (300.25, 62.0), (m, recipe, ln)
    print("test_bend_typed_is_emitted PASS")


def test_bend_same_spot_as_mandrel_mode():
    for m in _machines():
        sx, sz, ex, ez = 110.0, 10.0, 60.0, 45.0
        def hmi(x, z):
            return real_to_machine_zero(m, bend_x_to_real(m, x), z)
        msx, msz = hmi(sx, sz)
        mex, mez = hmi(ex, ez)
        pa, la = _gcode(_params(m, [_bend(plunge_start_x=sx, plunge_start_z=sz,
                                          plunge_end_x=ex, plunge_end_z=ez)]))
        pm, lm = _gcode(_params(m, [_bend(plunge_ref="machine_zero",
                                          plunge_start_x=msx, plunge_start_z=msz,
                                          plunge_end_x=mex, plunge_end_z=mez)]))
        a, b = pa.last_calculated_paths[0], pm.last_calculated_paths[0]
        assert abs(a - b).max() < 1e-9, (m, a, b)
        assert _op_lines(la, "(Op1 P1)") == _op_lines(lm, "(Op1 P1)"), m
    print("test_bend_same_spot_as_mandrel_mode PASS")


def test_bend_resolver_without_params_is_unchanged():
    """No params (old callers) or mandrel ref -> the old numbers exactly."""
    op = {"plunge_ref": "machine_zero", "plunge_start_x": 110.0, "plunge_start_z": 10.0,
          "plunge_end_x": 60.0, "plunge_end_z": 45.0}
    assert resolve_bend_points(op, 50.0) == ((110.0, 10.0), (60.0, 45.0))
    op2 = dict(op, plunge_ref="mandrel")
    m = _machines()[5]
    assert resolve_bend_points(op2, 50.0, params=m) == ((110.0, 10.0), (60.0, 45.0))
    print("test_bend_resolver_without_params_is_unchanged PASS")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
    print(f"\nAll {len(tests)} machine-zero checks passed.")
