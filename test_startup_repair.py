"""
Startup repair (startup_repair.py): when settings.json crashes the program at
startup, find the cause, back up, fix, and let the operator undo it.

Field report 2026-10-12. The crash itself is fixed in path_generator; these
checks fake a crash so the repair keeps working for the NEXT unknown one.

Checks:
  1. Greedy search turns off only the ops that bring the crash back, keeping
     the most ops on (a crash that needs two ops together loses one, not both).
  2. Ops are "not the cause" when the crash stays with every op off.
  3. Factory reset keeps the operations (switched off), language and "_"
     license fields; drops the rest.
  4. probe() reports a real calculate_paths crash and passes a clean program.
  5. The dialog flow: backup made, ops step, then reset step, then the
     original is put back and False returned - never an endless loop.
  6. Backups list newest first and restore byte-for-byte.
"""
import sys, os, json, tempfile, time
sys.path.append(os.getcwd())

import startup_repair as sr


def ops(*specs):
    return [{"name": n, "type": "roughing", "enabled": e, "direction": d}
            for n, e, d in specs]


# ── 1. greedy search ──────────────────────────────────────────────────────
s = {"operations": ops(("a", True, "forward"), ("bad", True, "forward"),
                       ("c", False, "forward"), ("d", True, "forward"))}

def crash_on_bad(cand):
    on = [o["name"] for o in cand["operations"] if o["enabled"]]
    return RuntimeError("boom") if "bad" in on else None

assert sr.find_ops_to_switch_off(s, crash_on_bad) == [1], "[FAIL] single culprit"

# Field shape: a reverse pass right after a forward one crashes; alone it does not.
s2 = {"operations": ops(("f1", True, "forward"), ("r1", True, "reverse"),
                        ("f2", True, "forward"), ("r2", True, "reverse"))}

def crash_on_pair(cand):
    on = [o for o in cand["operations"] if o["enabled"]]
    for x, y in zip(on, on[1:]):
        if x["direction"] == "forward" and y["direction"] == "reverse":
            return IndexError("list index out of range")
    return None

assert sr.find_ops_to_switch_off(s2, crash_on_pair) == [1, 3], "[FAIL] pair culprit"
print("[PASS] greedy search keeps the most ops on")

# ── 2. not the ops ────────────────────────────────────────────────────────
assert sr.find_ops_to_switch_off(s, lambda c: RuntimeError("x")) is None
assert sr.find_ops_to_switch_off({"operations": []}, crash_on_bad) is None
print("[PASS] ops not the cause -> None")

# ── 3. reset ──────────────────────────────────────────────────────────────
full = {"operations": ops(("a", True, "forward")), "language": "ES",
        "_customer_name": "X", "blank_radius": 99.0, "op_presets": {"p": 1}}
r = sr.reset_keep_ops(full)
assert set(r) == {"operations", "language", "_customer_name", "op_presets"}, r.keys()
assert r["operations"][0]["enabled"] is False and full["operations"][0]["enabled"] is True
print("[PASS] reset keeps ops (off), language, license fields")

# ── 4. probe on the real engine ───────────────────────────────────────────
clean = {"operations": [{"type": "roughing", "passes": 1, "r_tool": 30.0,
                         "tool_id": "T0101", "feed": 800, "speed": 200}]}
assert sr.probe(clean) is None, "[FAIL] clean program should calculate"
import path_generator
_real = path_generator.PathGenerator.calculate_paths
def _boom(self, *a, **k):
    raise IndexError("list index out of range")
path_generator.PathGenerator.calculate_paths = _boom
try:
    assert isinstance(sr.probe(clean), IndexError), "[FAIL] probe missed the crash"
finally:
    path_generator.PathGenerator.calculate_paths = _real
print("[PASS] probe sees a calculate_paths crash")

# ── 5. dialog flow ────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as base:
    original = dict(s2, language="EN", blank_radius=50.0)
    sr.write_settings(base, original)
    raw = open(sr.settings_path(base), "rb").read()
    asked = []
    sr._ask = lambda title, text, yes_no=True: asked.append(text) or True
    sr.probe = crash_on_pair

    assert sr.offer_repair(base, "trace") is True
    after1 = sr.read_settings(base)
    assert [o["enabled"] for o in after1["operations"]] == [True, False, True, False]
    assert "r1" in asked[-1] and "r2" in asked[-1], asked[-1]
    assert len(sr.list_backups(base)) == 1

    assert sr.offer_repair(base, "trace") is True          # still crashing -> reset
    after2 = sr.read_settings(base)
    assert "blank_radius" not in after2
    assert not any(o["enabled"] for o in after2["operations"])

    assert sr.offer_repair(base, "trace") is False         # give up
    assert open(sr.settings_path(base), "rb").read() == raw, "[FAIL] original not restored"
    assert len(sr.list_backups(base)) == 1, "[FAIL] more than one backup per crash"
print("[PASS] flow: ops -> reset -> original back, bounded")

# ── 6. backups ────────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as base:
    sr.write_settings(base, {"v": 1})
    b1 = sr.make_backup(base)
    time.sleep(0.05)
    sr.write_settings(base, {"v": 2})
    b2 = sr.make_backup(base)
    os.utime(b1, (time.time() - 100, time.time() - 100))
    assert sr.list_backups(base) == [b2, b1]
    sr.restore_backup(base, b1)
    assert sr.read_settings(base) == {"v": 1}
print("[PASS] backups newest first, restore works")

print("\n--- ALL CHECKS PASSED ---")
