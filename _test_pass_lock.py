# -*- coding: utf-8 -*-
"""Headless test: a locked operation sends the same lines whatever else changes.

THE PROBLEM (user, 2026-10-16): with PLC auto-tune, turning half the passes off
frees line budget, the shared tolerance drops, and the passes still on get more
points — their curves change although nobody touched them. §1 proves that
problem exists on a real shop program, so the rest is not testing a fiction.

    §1  the problem is real: without a lock, switching other rows off changes a row
    §2  with a lock, that row's recipe lines are identical
    §3  a fresh lock is NOT out of date (frozen points lie on today's path)
    §4  moving the mandrel makes it out of date, export still sends the frozen pass
    §5  a changed setting on a locked row is reported, the frozen value is sent
    §6  survives a JSON round trip (.ssp)
    §7  no lock anywhere = recipe byte-identical to an unlocked program
    §8  Point op: frozen target, out of date when its anchor moves
    §9  negative-side machine: a fresh lock is not out of date
    §10 copies start unlocked; unlock removes the key
    §11 pass count changed: lock not applied, reported

Uses the golden "bundan devam" fixture (80 rows, 12 on, curved passes,
auto-tune — the working part); SKIPS if fixtures are absent. kalin.ssp was
tried first and is useless here: all straight passes, nothing to thin.
Run:  conda run -n spinning_cam python _test_pass_lock.py
"""
import copy
import json
import os
import re
import sys

import golden_snapshot as gs
import pass_lock as pl
from path_generator import PathGenerator

fails = 0


def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1


_cands = [f for f in gs.fixtures() if os.path.basename(f).startswith("bundan devam")]
if not _cands:
    print("SKIP - the 'bundan devam' fixture is not present in %s" % gs.FIXTURE_DIR)
    sys.exit(0)
FIX = _cands[0]

base_params, overrides, step = gs.load_program(FIX)
MGR, _loaded = gs.build_mandrel(base_params, gs.resolve_step(step))


def fresh(params=None, mgr=None):
    p = copy.deepcopy(params if params is not None else base_params)
    pg = PathGenerator()
    pg.calculate_paths(p, overrides, mgr or MGR)
    return p, pg


def recalc(pg, p, mgr=None):
    pg.calculate_paths(p, overrides, mgr or MGR)


def recipe(pg, p):
    """What the SCL export would ship (auto-tune fitted when it is on)."""
    rp = pl.recipe_params(pg, p)
    return pg.generate_gcode(params=rp, for_recipe=True)


def op_cut_lines(gcode, op_no):
    """The cutting lines of row `op_no` (1-based): G1 lines inside its passes."""
    out, inside = [], False
    for ln in gcode.splitlines():
        s = ln.strip()
        if s.startswith("(--- OP "):
            inside = s.startswith("(--- OP %d: " % op_no)
            continue
        if inside and s.startswith("G1"):
            out.append(s)
    return out


# Auto-tune on, with a budget that forces real thinning: 55 % of the lines the
# program needs at (almost) full resolution.
p0, pg0 = fresh()
p0["plc_mode"] = True
p0["plc_auto_tune"] = False
p0["plc_tolerance"] = 0.001
p0["plc_exit_tolerance"] = 0.001
full_lines = len([l for l in pg0.generate_gcode(params=p0, for_recipe=True).splitlines()
                  if l.strip() and not l.strip().startswith("(")])
base_params["plc_mode"] = True
base_params["plc_auto_tune"] = True
base_params["plc_target_lines"] = int(full_lines * 0.55)
print("full-resolution motion lines %d, budget %d\n"
      % (full_lines, base_params["plc_target_lines"]))

ON = [i for i, o in enumerate(base_params["operations"]) if o.get("enabled", True)]
KEEP = ON[:len(ON) // 2]               # the rows the operator "tested"
OTHERS = ON[len(ON) // 2:]

# ── §1 the problem is real ────────────────────────────────────────────────
p, pg = fresh()
_txt0 = recipe(pg, p)
before = {i: op_cut_lines(_txt0, i + 1) for i in KEEP}
motion = lambda g: len([l for l in g.splitlines() if l.strip() and not l.strip().startswith("(")])
unlocked_lines = motion(_txt0)
for i in OTHERS:
    p["operations"][i]["enabled"] = False
recalc(pg, p)
after_txt = recipe(pg, p)
changed = [i for i in KEEP if op_cut_lines(after_txt, i + 1) != before[i]]
check(len(changed) > 0,
      "§1 without a lock, switching %d other rows off changes %d of %d tested rows"
      % (len(OTHERS), len(changed), len(KEEP)))

# ── §2 with a lock it does not ────────────────────────────────────────────
p, pg = fresh()
locked, skipped = pl.lock_ops(pg, p, KEEP)
check(locked == KEEP and not skipped, "§2 all tested rows locked (%d)" % len(locked))
tested = {i: op_cut_lines(recipe(pg, p), i + 1) for i in KEEP}
check(all(tested[i] for i in KEEP), "§2 every locked row has cutting lines")
for i in OTHERS:
    p["operations"][i]["enabled"] = False
recalc(pg, p)
txt_half = recipe(pg, p)
for i in OTHERS:
    p["operations"][i]["enabled"] = True
recalc(pg, p)
txt_all = recipe(pg, p)
same_half = [i for i in KEEP if op_cut_lines(txt_half, i + 1) == tested[i]]
same_all = [i for i in KEEP if op_cut_lines(txt_all, i + 1) == tested[i]]
check(len(same_half) == len(KEEP), "§2 rows off: locked rows identical (%d/%d)"
      % (len(same_half), len(KEEP)))
check(len(same_all) == len(KEEP), "§2 rows back on: locked rows identical (%d/%d)"
      % (len(same_all), len(KEEP)))
# Locked at the all-rows-on fit, so the full program costs what it did unlocked
# (the budget used here cannot be met at any tolerance; the fit does its best).
check(motion(txt_all) == unlocked_lines,
      "§2 all rows on: same line count as unlocked (%d = %d)"
      % (motion(txt_all), unlocked_lines))

# ── §3 a fresh lock is not out of date ────────────────────────────────────
rep = pl.check_program(pg, p)
check(set(rep) == set(KEEP), "§3 every enabled locked row is checked")
stale = [i for i, r in rep.items() if r["stale"]]
worst = max((r["shift"] or 0.0) for r in rep.values())
check(not stale, "§3 none out of date (worst shift %.6f mm)" % worst)

# ── §4 moving the mandrel makes it out of date ────────────────────────────
p4 = copy.deepcopy(p)
p4["mandrel_pos_x_offset"] = float(p4.get("mandrel_pos_x_offset", 0.0) or 0.0) + 0.5
mgr4, _ = gs.build_mandrel(p4, gs.resolve_step(step))
recalc(pg, p4, mgr4)
rep4 = pl.check_program(pg, p4)
check(all(r["stale"] for r in rep4.values()), "§4 mandrel moved 0.5 mm: all locks out of date")
check(all("mandrel_pos_x_offset" in r["inputs"] for r in rep4.values()),
      "§4 the cause is named (mandrel_pos_x_offset)")
check(all(r["shift"] is not None and r["shift"] > 0.1 for r in rep4.values()),
      "§4 shift measured (min %.3f mm)" % min(r["shift"] for r in rep4.values()))
txt4 = recipe(pg, p4)
check(all(op_cut_lines(txt4, i + 1) == tested[i] for i in KEEP),
      "§4 export still sends the frozen passes (warn, not block)")
recalc(pg, p)

# ── §5 a changed setting on a locked row ──────────────────────────────────
p5 = copy.deepcopy(p)
op0 = p5["operations"][KEEP[0]]
old_feed = float(op0.get("feed", 0))
op0["feed"] = old_feed + 123.0
recalc(pg, p5)
rep5 = pl.check_program(pg, p5)
check(rep5[KEEP[0]]["stale"] and "feed" in rep5[KEEP[0]]["settings"], "§5 changed feed reported")
txt5 = recipe(pg, p5)
check(op_cut_lines(txt5, KEEP[0] + 1) == tested[KEEP[0]], "§5 the frozen feed is what is sent")
recalc(pg, p)

# ── §6 JSON round trip ────────────────────────────────────────────────────
p6 = json.loads(json.dumps(p))
recalc(pg, p6)
rep6 = pl.check_program(pg, p6)
check(not any(r["stale"] for r in rep6.values()), "§6 after save/load: still not out of date")
txt6 = recipe(pg, p6)
check(all(op_cut_lines(txt6, i + 1) == tested[i] for i in KEEP),
      "§6 after save/load: identical lines")

# ── §7 no lock = unchanged recipe ─────────────────────────────────────────
pa, pga = fresh()
pb = copy.deepcopy(pa)
for o in pb["operations"]:
    o["enabled"] = o.get("enabled", True)
ta = recipe(pga, pa)
pgb = PathGenerator()
pgb.calculate_paths(pb, overrides, MGR)
tb = recipe(pgb, pb)
strip = lambda s: re.sub(r"\(Generated: [^)]*\)", "", s)
check(strip(ta) == strip(tb), "§7 no lock: recipe identical")

# ── §8 Point op ───────────────────────────────────────────────────────────
p8 = copy.deepcopy(base_params)
for o in p8["operations"]:
    o.pop(pl.LOCK_KEY, None)
A8 = ON[1]                              # an enabled row; the Point goes after it
p8["operations"].insert(A8 + 1, {"type": "point", "enabled": True, "tool_id": p8["operations"][A8].get("tool_id"),
                            "point_mode": "relative", "point_dx": 5.0, "point_dz": 10.0})
_, pg8 = fresh(p8)
p8, pg8 = fresh(p8)
P8 = A8 + 1
lk, sk = pl.lock_ops(pg8, p8, [P8])
check(lk == [P8] and p8["operations"][P8][pl.LOCK_KEY]["point"] is not None, "§8 Point op locked")
check(not pl.check_program(pg8, p8)[P8]["stale"], "§8 fresh Point lock not out of date")
pt_line = lambda g: [l for l in g.splitlines() if "(Point Op%d)" % (P8 + 1) in l]
frozen_pt = pt_line(recipe(pg8, p8))
p8["operations"][A8]["enabled"] = False         # its anchor (previous pass end) moves
recalc(pg8, p8)
r8 = pl.check_program(pg8, p8)[P8]
check(r8["stale"] and r8["shift"] > 0.01, "§8 anchor moved: Point out of date (%.3f mm)" % r8["shift"])
check(pt_line(recipe(pg8, p8)) == frozen_pt, "§8 the frozen target is still sent")

# ── §9 negative-side machine ──────────────────────────────────────────────
p9 = copy.deepcopy(base_params)
for o in p9["operations"]:
    o.pop(pl.LOCK_KEY, None)
p9["roller_positive_x_side"] = not p9.get("roller_positive_x_side", True)
p9, pg9 = fresh(p9)
pl.lock_ops(pg9, p9, ON[:3])
r9 = pl.check_program(pg9, p9)
check(r9 and not any(r["stale"] for r in r9.values()),
      "§9 roller side flipped: fresh locks not out of date")

# ── §10 copies start unlocked; unlock ─────────────────────────────────────
cp = pl.without_lock(p["operations"][KEEP[0]])
check(pl.LOCK_KEY not in cp and pl.is_locked(p["operations"][KEEP[0]]), "§10 copy has no lock, original keeps it")
ch = pl.unlock_ops(p["operations"], KEEP[:2])
check(ch == KEEP[:2] and not pl.is_locked(p["operations"][KEEP[0]]), "§10 unlock removes the key")

# ── §11 pass count changed ────────────────────────────────────────────────
p11 = copy.deepcopy(base_params)
for o in p11["operations"]:
    o.pop(pl.LOCK_KEY, None)
p11, pg11 = fresh(p11)
target = next(i for i in ON if p11["operations"][i].get("type") == "roughing")
pl.lock_ops(pg11, p11, [target])
p11["operations"][target]["count"] = int(p11["operations"][target].get("count", 1)) + 1
recalc(pg11, p11)
r11 = pl.check_program(pg11, p11)[target]
check(r11["stale"] and not r11["applied"] and r11["count"] is not None,
      "§11 pass count changed: reported, lock not applied (%s)" % (r11["count"],))
recipe(pg11, p11)       # must not raise or misalign
check(pg11.last_lock_applied.get(target) is False, "§11 emitter fell back to the live row")

# ── §12 THE WINDOW'S WAY: calculate on a COPY, lock the live rows ─────────
# main.py calculate_async deep-copies params before calculating, so the
# engine's op dicts are never the rows on screen. The first version matched by
# identity: every pass row was "skipped" in the real app (only Point rows
# locked) while §1-§11 above — which calculate on the live params — all passed.
live = copy.deepcopy(base_params)
for o in live["operations"]:
    o.pop(pl.LOCK_KEY, None)
pg12 = PathGenerator()
pg12.calculate_paths(copy.deepcopy(live), overrides, MGR)       # like calculate_async
rows = [i for i in ON if live["operations"][i].get("type") == "roughing"][:3]
lk12, sk12 = pl.lock_ops(pg12, live, rows)
check(lk12 == rows and not sk12, "§12 calc on a copy: pass rows lock (%s, skipped %s)" % (lk12, sk12))
r12 = pl.check_program(pg12, live)
check(set(r12) == set(rows) and not any(r["stale"] for r in r12.values()),
      "§12 calc on a copy: fresh locks not out of date")
frozen12 = {i: op_cut_lines(recipe(pg12, live), i + 1) for i in rows}
for i in ON:
    if i not in rows:
        live["operations"][i]["enabled"] = False
pg12.calculate_paths(copy.deepcopy(live), overrides, MGR)
txt12 = recipe(pg12, live)
check(all(pg12.last_lock_applied.get(i) for i in rows),
      "§12 calc on a copy: export applies the locks")
check(all(op_cut_lines(txt12, i + 1) == frozen12[i] for i in rows),
      "§12 calc on a copy: other rows off, locked rows identical")

print("\n%s - %d failure(s)" % ("OK" if not fails else "FAILED", fails))
sys.exit(1 if fails else 0)
