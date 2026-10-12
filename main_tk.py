import sys
import logging
from ui.main_window import SpinningCamWindow

# Setup Logging
logging.basicConfig(
    filename='spinning_cam.log',
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger("SpinningCam")

if __name__ == "__main__":
    # Packaging self-test: proves a frozen build is complete without opening the GUI.
    # Used by check_packaging.py --post-build (see packaging_manifest.run_selfcheck).
    if "--selfcheck" in sys.argv:
        from packaging_manifest import run_selfcheck
        sys.exit(run_selfcheck())

    # A startup crash is almost always something in settings.json the operator
    # cannot see or edit. Offer to fix it and try again (startup_repair.py);
    # each repair step is offered once, then the original error is raised.
    while True:
        try:
            app = SpinningCamWindow()
            break
        except Exception:
            import traceback
            import startup_repair
            from main import SpinningApp
            err = traceback.format_exc()
            if not startup_repair.offer_repair(SpinningApp.get_base_path(None), err):
                raise
    app.mainloop()
