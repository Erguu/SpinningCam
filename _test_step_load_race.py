# -*- coding: utf-8 -*-
"""Headless test: loading a STEP while a background calculation runs.

THE PROBLEM (field report, 2026-10-24): after loading a different mandrel
(18 -> 20/22/24/30 konik kap) the passes sometimes stayed on the old model,
or only some of them moved. Cause: the background worker reads the LIVE
mandrel model. A load during a calculation swapped the model under it, and the
stale result then landed after the load's own fresh calculation and was drawn
over it.

    §1  the problem is real: a calculation running across a model swap sees both models
    §2  load_step_file waits for the running calculation before touching the model
    §3  the old result is tagged out of date; the poller throws it away
    §4  a current result is still drawn (the poller did not just stop working)
    §5  a failed read keeps the previous model's path (it goes into the .ssp)
    §6  opening a .ssp waits too
    §7  a STEP load never guesses the sheet radius; "suggested" follows the model
    §8  .ssp with a picked model (step_path): that model is loaded
    §9  picked model missing or unreadable: NOTHING is loaded (params, model,
        path all unchanged) and project_load_error says why
    §9b headless (no step_path) and the saved model missing: old fallback —
        mandrel stays, project_step_expected names the program's model
    §11 the suggestion is 155 mm until a real mandrel has been measured
    §10 an old .ssp (no sheet-radius keys) keeps its own value as MANUAL

Uses fakes for the model and the path generator, so it is fast and exact.
Run:  conda run -n spinning_cam python _test_step_load_race.py
"""
import os
import queue
import sys
import tempfile
import threading
import time
import types

import main
from main import SpinningApp


class FakeReader:
    """main.MandrelManager as load_project uses it: read only."""
    def __init__(self):
        self.raw_shape = None

    def load_step(self, path):
        if not READ_OK["value"]:
            return False
        self.raw_shape = os.path.splitext(os.path.basename(path))[0]
        return True


main.MandrelManager = FakeReader
from ui.tabs.program_tab import ProgramTab

fails = 0


def check(cond, msg):
    global fails
    print(("PASS" if cond else "FAIL"), "-", msg)
    if not cond:
        fails += 1


READ_OK = {"value": True}      # what the fake STEP reader answers


class FakeModel:
    """Stands in for MandrelManager. The shape is just the model's name; the
    moment it is REPLACED is recorded (was a calculation still running?)."""
    def __init__(self):
        self._shape = "18 konik kap"
        self._geo_key = ("measured",)
        self.props = {"br": 80.0, "min_z": 0.0}
        self.seen_running = None
        self.app = None

    @property
    def raw_shape(self):
        return self._shape

    @raw_shape.setter
    def raw_shape(self, v):
        t = self.app._calc_thread if self.app else None
        self.seen_running = bool(t is not None and t.is_alive())
        self._shape = v

    @property
    def model(self):
        return self._shape

    @model.setter
    def model(self, v):            # tests poke the model directly (§1)
        self._shape = v

    def load_step(self, path):
        if not READ_OK["value"]:
            return False
        self.raw_shape = os.path.splitext(os.path.basename(path))[0]
        return True

    def update_geometry(self, *a):
        pass


class SlowPathGen:
    """calculate_paths notes the model at the start and at the end."""
    def calculate_paths(self, params, overrides, mgr, visual_roller_pos=None):
        start = mgr.model
        time.sleep(0.4)
        return (start, mgr.model)


def make_app():
    app = types.SimpleNamespace()
    for name in ("calculate_async", "_run_calc_worker", "discard_background_calc",
                 "load_step_file", "load_project", "suggested_blank_radius",
                 "apply_blank_radius_mode"):
        setattr(app, name, types.MethodType(getattr(SpinningApp, name), app))
    app.mandrel_mgr = FakeModel()
    app.mandrel_mgr.app = app
    app.path_gen = SlowPathGen()
    app.params = {"mandrel_rot_x": 0, "mandrel_rot_y": 0, "mandrel_rot_z": 0,
                  "mandrel_pos_x_offset": 0, "mandrel_pos_z_offset": 0,
                  "operations": []}
    app.gui_pass_overrides = {}
    app._calc_queue = queue.Queue()
    app._calc_running = False
    app._calc_thread = None
    app._calc_gen = 0
    app._pending_paths = None
    app.step_file_path_global = "C:/m/18 konik kap.STEP"
    app.project_step_expected = ""
    app.sync_operation_r_tools = lambda: None
    app.scene_calls = []
    app.update_scene = lambda *a, **k: app.scene_calls.append((a, k))
    return app


def temp_step(name):
    d = tempfile.mkdtemp()
    p = os.path.join(d, name)
    open(p, "w").close()
    return p


# ── §1 the problem is real ────────────────────────────────────────────────
app = make_app()
app.calculate_async()
time.sleep(0.1)
app.mandrel_mgr.model = "30 konik kap"     # the old load_step_file did exactly this
app._calc_thread.join()
st, res, gen = app._calc_queue.get_nowait()
check(res == ("18 konik kap", "30 konik kap"),
      "§1 without the fix one calculation spans two models: %r" % (res,))

# ── §2 load waits for the running calculation ─────────────────────────────
app = make_app()
app.calculate_async()
time.sleep(0.1)
check(app._calc_thread.is_alive(), "§2 setup: a calculation is running")
path30 = temp_step("30 konik kap.STEP")
ok = app.load_step_file(path30)
check(ok, "§2 load succeeded")
check(app.mandrel_mgr.seen_running is False,
      "§2 the model was swapped only after the calculation had finished")
st, res, gen = app._calc_queue.get_nowait()
check(res == ("18 konik kap", "18 konik kap"),
      "§2 the running calculation saw ONE model: %r" % (res,))
check(app.mandrel_mgr.model == "30 konik kap", "§2 new model is loaded")
check(app.scene_calls and app.scene_calls[-1][1].get("force_path_calc"),
      "§2 load ends with a fresh calculation")


# ── §3/§4 the poller ──────────────────────────────────────────────────────
class _W:
    def __init__(self):
        self.cfg = {}

    def config(self, **k):
        self.cfg.update(k)


def make_tab(app):
    tab = types.SimpleNamespace(app=app, btn_qcalc=_W(), frame=None)
    ui = _W()
    ui.lbl_info = _W()
    for n in ("refresh_clamp_status", "refresh_flatness_status",
              "refresh_tool_change_status", "refresh_retract_motion_status",
              "refresh_point_status"):
        setattr(ui, n, lambda: None)
    ui.ui_process = types.SimpleNamespace(refresh_process_time=lambda: None)
    tab.ui_root = ui
    tab.update_time_estimate = lambda: None
    return tab


app.scene_calls.clear()
app._calc_queue.put(("ok", ("STALE",), gen))   # put back the old result
app._calc_running = True
tab = make_tab(app)
ProgramTab._poll_calc_queue(tab)
check(gen != app._calc_gen, "§3 the old result is tagged with an older number")
check(app._pending_paths is None and not app.scene_calls,
      "§3 the old result is NOT drawn")
check(app._calc_running is False, "§3 the busy flag is cleared anyway")
check(tab.btn_qcalc.cfg.get("state") == "normal" and tab.ui_root.cfg.get("cursor") == "",
      "§3 the Calculate button and cursor come back")

app._calc_queue.put(("ok", ("FRESH",), app._calc_gen))
app._calc_running = True
ProgramTab._poll_calc_queue(tab)
check(app.scene_calls and app.scene_calls[-1][1].get("use_cached_paths"),
      "§4 a current result is still drawn")

# ── §5 failed read keeps the previous path ────────────────────────────────
app = make_app()
READ_OK["value"] = False
before = app.step_file_path_global
ok = app.load_step_file(temp_step("broken.STEP"))
READ_OK["value"] = True
check(ok is False, "§5 a failed read reports failure")
check(app.step_file_path_global == before,
      "§5 the previous model's path is kept (was overwritten before the fix)")
check(app.mandrel_mgr.model == "18 konik kap", "§5 the previous model is still loaded")

# ── §6 opening a .ssp waits too ───────────────────────────────────────────
app = make_app()
app.calculate_async()
time.sleep(0.1)
ssp = os.path.join(tempfile.mkdtemp(), "p.ssp")
import json
with open(ssp, "w") as f:
    json.dump({"params": {}, "overrides": {}, "step": path30}, f)
g0 = app._calc_gen
try:
    app.load_project(ssp)
except Exception as e:
    print("   (load_project stopped after the model swap: %s)" % e)
check(app.mandrel_mgr.seen_running is False and app._calc_gen == g0 + 1,
      "§6 .ssp load waited for the calculation and marked it out of date")

# ── §7 no guess on load; "suggested" follows the model ────────────────────
app = make_app()
app.params.update(blank_radius=150.0, blank_radius_manual=150.0, blank_radius_mode="manual")
app.load_step_file(temp_step("30 konik kap.STEP"))
check(app.params["blank_radius"] == 150.0, "§7 manual: a new model keeps the sheet radius (no guess)")
app.params["blank_radius_mode"] = "suggested"
app.load_step_file(temp_step("24 konik kap.STEP"))
check(app.params["blank_radius"] == 88.0, "§7 suggested: taken from the new mandrel (80 x 1.1)")
check(app.params["blank_radius_manual"] == 150.0, "§7 the manual value is kept meanwhile")
app.params["blank_radius_mode"] = "manual"
app.apply_blank_radius_mode()
check(app.params["blank_radius"] == 150.0, "§7 back to manual: 150 again")

# ── §8/§9 the program's model ────────────────────────────────────────────
def write_ssp(step, params=None):
    p = os.path.join(tempfile.mkdtemp(), "p.ssp")
    with open(p, "w") as f:
        json.dump({"params": params or {}, "overrides": {}, "step": step}, f)
    return p


def try_load(app, *a, **k):
    try:
        return app.load_project(*a, **k)
    except Exception as e:
        print("   (load_project stopped after the model: %s)" % e)
        return None


missing = "D:/Solidworks/Meksika/20 konik kap.STEP"
stages = []
app = make_app()
picked = temp_step("20 konik kap.STEP")
try_load(app, write_ssp(missing), step_path=picked, progress=stages.append)
check(app.mandrel_mgr.model == "20 konik kap" and app.step_file_path_global == picked,
      "§8 the picked model is loaded and recorded")
check(stages[:3] == ["read", "measure", "calc"], "§8 the wait window gets read / measure / calc: %r" % stages)

for label, step, ok_read in (("missing", "C:/nowhere/20 konik kap.STEP", True),
                             ("unreadable", picked, False)):
    app = make_app()
    app.params["blank_radius"] = 150.0
    before = (dict(app.params), app.mandrel_mgr.model, app.step_file_path_global)
    READ_OK["value"] = ok_read
    r = try_load(app, write_ssp(missing, {"blank_radius": 77.8}), step_path=step)
    READ_OK["value"] = True
    check(r is False and (dict(app.params), app.mandrel_mgr.model, app.step_file_path_global) == before,
          "§9 picked model %s: NOTHING loaded (params, model and path unchanged)" % label)
    check(app.project_load_error and app.project_load_error[0] in ("missing", "read"),
          "§9 ...and project_load_error says why: %r" % (app.project_load_error,))

app = make_app()
try_load(app, write_ssp(missing))
check(app.mandrel_mgr.model == "18 konik kap" and app.project_step_expected == missing,
      "§9b headless, saved model missing: mandrel stays, the program's model is named")

# ── §10 old program keeps its sheet radius as manual ──────────────────────
app = make_app()
app.params.update(blank_radius=150.0, blank_radius_manual=150.0, blank_radius_mode="suggested")
try:
    app.load_project(write_ssp(path30, {"blank_radius": 77.8}))
except Exception as e:
    print("   (load_project stopped after the model: %s)" % e)
check(app.params["blank_radius_manual"] == 77.8 and app.params["blank_radius_mode"] == "manual",
      "§10 old .ssp: its 77.8 becomes the manual value, mode manual (not this session's)")

# ── §11 default suggestion ────────────────────────────────────────────────
app = make_app()
app.mandrel_mgr._geo_key = None          # nothing measured yet
check(app.suggested_blank_radius() == 155.0, "§11 no measured mandrel: suggestion 155 mm (was 66)")
app.mandrel_mgr._geo_key = ("measured",)
check(app.suggested_blank_radius() == 88.0, "§11 measured mandrel: base radius + 10 %")

print()
print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
sys.exit(1 if fails else 0)
