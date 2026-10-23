# -*- coding: utf-8 -*-
"""Headless test: the engine's record of blank radius + follow-blank reach.

User request 2026-10-24: "see the blank radius an operation was calculated for,
and the reach follow-blank gave". path_generator.last_op_follow records it per
forming pass; the op editor shows it (program_tab.refresh_follow_info). The
record must describe the passes EXACTLY as built:

    §1  one entry per forming pass, blank = the blank radius used
    §2  recorded reach = the engine's own end reach (#61) — the COMMANDED
        exit length (Reach-field meaning; clearance then shifts P3 slightly)
    §3  follow on and healthy: follow = reach (nothing else won)
    §4  a bigger blank gives longer follow reach (the record follows the input)
    §5  follow below the minimum: follow = None, the normal reach was used
    §6  follow off: follow_on False, follow None
    §7  a pinned reach wins over follow; the follow value is still recorded
    §8  the editor read-out: range, blank, fallback passes, "changed since"

Run:  conda run -n spinning_cam python _test_follow_record.py
"""
import copy
import sys
import types

from mandrel_analyzer import MandrelManager
from path_generator import PathGenerator

fails = 0


def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1


mgr = MandrelManager(); mgr.create_default_cone(); mgr.update_geometry(0, 0, 0, 0.0, 0.0)
min_z = float(mgr.props["min_z"])

OP = {"type": "roughing", "enabled": True, "pass_shape": "linear_approach",
      "r_tool": 25.0, "clearance": 1.5, "p1_x": 40.0, "p1_z": 50.0,
      "p3_x": 30.0, "p3_z": -25.0, "count": 4, "start_z": min_z + 10,
      "end_z": min_z + 40, "pass_angle": 120.0, "reach": 40.0, "feed": 300.0,
      "reach_follow_blank": True, "reach_follow_min": 0.0}


def run(blank, **op_kw):
    p = {"operations": [dict(OP, **op_kw)], "blank_radius": blank,
         "auto_calc_angle": False, "min_safety_gap": -999.0,
         "final_part_thickness_on_mandrel": 0.0, "shell_thickness": 0.0,
         "target_clearance": 0.0}
    pg = PathGenerator()
    pg.calculate_paths(p, {}, mgr)
    return pg, p


# ── §1-3 ──────────────────────────────────────────────────────────────────
pg, p = run(150.0)
rec = pg.last_op_follow.get(0)
check(rec is not None and len(rec) == 4, "§1 one record per forming pass (4)")
check(all(r["blank"] == 150.0 for r in rec), "§1 blank radius recorded = 150.0")
check(all(r["follow_on"] and r["follow"] is not None for r in rec),
      "§3 follow on, all passes got a follow reach")
check(all(abs(r["reach"] - r["follow"]) < 1e-6 for r in rec),
      "§3 the reach used IS the follow reach")
print("    follow reach per pass:", [round(r["follow"], 2) for r in rec])

# §2: the engine's own end-reach (#61) for the last pass agrees with the record
check(abs(pg.last_op_reach[0] - rec[-1]["reach"]) < 1e-9,
      "§2 last pass's recorded (commanded) reach = engine's own end reach (#61)")

# ── §4 ────────────────────────────────────────────────────────────────────
pg2, _ = run(180.0)
rec2 = pg2.last_op_follow[0]
check(all(b["follow"] > a["follow"] for a, b in zip(rec, rec2)),
      "§4 blank 150 → 180: every pass's follow reach got longer")

# ── §5 below the minimum ──────────────────────────────────────────────────
pg3, _ = run(150.0, reach_follow_min=1000.0)
rec3 = pg3.last_op_follow[0]
check(all(r["follow_on"] and r["follow"] is None for r in rec3),
      "§5 under the floor: follow recorded as None (fell back)")
check(all(abs(r["reach"] - 40.0) < 1e-6 for r in rec3),
      "§5 ...and the normal Reach (40) was used")

# ── §6 follow off ─────────────────────────────────────────────────────────
pg4, _ = run(150.0, reach_follow_blank=False)
rec4 = pg4.last_op_follow[0]
check(all(not r["follow_on"] and r["follow"] is None for r in rec4), "§6 follow off recorded")

# ── §7 pin ────────────────────────────────────────────────────────────────
pg5, _ = run(150.0, pass_edits={"1": {"reach": 99.0}})
rec5 = pg5.last_op_follow[0]
check(abs(rec5[1]["reach"] - 99.0) < 1e-6 and rec5[1]["follow"] is not None,
      "§7 pass 2 pinned to 99: reach 99, follow value still recorded")

# ── §8 editor read-out ────────────────────────────────────────────────────
import tkinter as tk
from ui.tabs.program_tab import ProgramTab
root = tk.Tk(); root.withdraw()
lbl = tk.Label(root)
var = tk.StringVar()
mixed = copy.deepcopy(rec)
mixed[3]["follow"] = None
mixed[3]["reach"] = 40.0
app = types.SimpleNamespace(path_gen=types.SimpleNamespace(last_op_follow={0: mixed}),
                            params={"blank_radius": 150.0},
                            calc_blank_used=("manual", 150.0))
tab = types.SimpleNamespace(app=app, _lbl_follow_info=lbl, _follow_reach_var=(0, var))
ProgramTab.refresh_follow_info(tab)
txt = lbl.cget("text")
check(var.get().startswith("oto ") and "40.0 mm" in var.get(),
      "§8 Reach box shows the engine's range: %s" % var.get())
check("150.0" in txt and "4" in txt.split("\n")[-1], "§8 blank radius named; pass 4 named as fallen back")
check(lbl.cget("fg") == "#c06000", "§8 a fallback makes the line orange")
app.params["blank_radius"] = 160.0
mixed[3]["follow"] = 50.0
ProgramTab.refresh_follow_info(tab)
check("160.0" in lbl.cget("text") and lbl.cget("fg") == "#c06000",
      "§8 blank radius changed since: says so, orange")
app.params["operations"] = [{"enabled": False}]
ProgramTab.refresh_follow_info(tab)
check("Calculate" not in lbl.cget("text") and lbl.cget("fg") == "#777"
      and "off" in var.get() + lbl.cget("text"),
      "§8 switched-off row: says it is off, does NOT ask for Calculate")
app.params["operations"] = []
app.path_gen.last_op_follow = {}
ProgramTab.refresh_follow_info(tab)
check("Calculate" in var.get() or "Hesapla" in var.get() or "Calcular" in var.get(),
      "§8 no record yet: asks for Calculate")
# ── §9 the program-wide warning (main_window.refresh_follow_fallback_status) ──
from ui.main_window import SpinningCamWindow
shown = []
lbl_info = tk.Label(root)
win = types.SimpleNamespace(
    app=types.SimpleNamespace(path_gen=types.SimpleNamespace(
        last_op_follow={0: rec, 1: rec3, 2: rec4})),
    lbl_info=lbl_info, _loading_model=False,
    _show_follow_fallback_popup=lambda body: shown.append(body),
    after=lambda ms, fn: shown.append("deferred"))
f = lambda: SpinningCamWindow.refresh_follow_fallback_status(win)
win.refresh_follow_fallback_status = f
f()
check(len(shown) == 1 and "2" in shown[0] and "150.0" in shown[0],
      "§9 one warning naming row 2 (the fallen-back one) and the blank radius")
check(lbl_info.cget("fg") == "#ffb020" and "2" in lbl_info.cget("text"),
      "§9 amber status line names row 2")
f()
check(len(shown) == 1, "§9 same rows + same blank: no second popup (no nagging)")
win.app.path_gen.last_op_follow = {0: rec, 1: rec3, 3: copy.deepcopy(rec3)}
f()
check(len(shown) == 2, "§9 the affected rows changed: warned again")
win._follow_fb_suppressed = True
win.app.path_gen.last_op_follow = {1: rec3}
f()
check(len(shown) == 2 and "1" in lbl_info.cget("text"),
      "§9 'Don't show again': no popup, status line still there")
win._loading_model = True
f()
check(shown[-1] == "deferred", "§9 while a model loads: deferred, not shown over its window")
win._loading_model = False
win._follow_fb_suppressed = False
win.app.path_gen.last_op_follow = {0: rec}
f()
check(len(shown) == 3, "§9 nothing fell back: no warning")
root.destroy()

print()
print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
sys.exit(1 if fails else 0)
