"""NIRA - Assistive PC Control (Gesture) with 3D assistant dashboard (native desktop window, localhost illa).
 python main.py                 camera (background) + dashboard window
 python main.py --no-open       dashboard hidden-a start aagum (Ctrl+Shift+D-la open pannalam)
 python main.py --no-gesture    camera illaama dashboard mattum
 python main.py --no-dashboard  window illaama gesture mattum (background)
Global keys: Ctrl+Shift+Q quit | Ctrl+Shift+P pause gestures | Ctrl+Shift+D open dashboard
"""
import os
import sys
import threading
import time

import config as C
import perf
from bus import BUS, STATE, log_event
from hotkeys import GlobalKeys
from nira import Nira
from settings import Settings
import system_actions as S


def setup_logging():
    if sys.stdout is None or sys.stderr is None:          # pythonw
        f = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "nira.log"), "a", buffering=1)
        sys.stdout = sys.stderr = f


class Supervisor:
    def __init__(self, args):
        self.args = args
        self.stop_event = threading.Event()
        self.settings = Settings()
        self.nira = Nira(BUS, STATE, self.settings)
        S.set_handler("toggle_pause", self.toggle_pause)
        self.dashboard = None          # DashboardWindow (main.py-la set aagum)
        self.gesture = None
        STATE.set("settings", self.settings.snapshot())

    # ---- shared operations (dashboard / hotkeys use pannum) ----
    def set_paused(self, value):
        value = bool(value)
        if STATE.get("paused") == value:
            return
        STATE.set("paused", value)
        self.nira.event_system("paused" if value else "resumed")
        log_event("system", "Gestures paused" if value else "Gestures resumed", "", "pause")

    def toggle_pause(self):
        self.set_paused(not STATE.get("paused"))

    def apply_setting(self, key, value):
        if not self.settings.set(key, value):
            return False
        v = self.settings.get(key)
        if key == "gesture_enabled":
            self.nira.event_system("gesture_on" if v else "gesture_off")
        elif key == "lang":
            self.nira.event_system("lang_changed")
        STATE.set("settings", self.settings.snapshot())
        BUS.emit("settings", self.settings.snapshot())
        return True

    def stop(self):
        self.nira.say("system.goodbye", cooldown=0)
        time.sleep(0.2)
        self.stop_event.set()

    # ---- run ----
    def greet_when_ready(self):
        if self.dashboard is not None:
            deadline = time.time() + 10
            while BUS.clients() == 0 and time.time() < deadline and not self.stop_event.is_set():
                time.sleep(0.2)
            time.sleep(1.2)                   # page init (voices / 3D) mudiya
        self.nira.event_system("startup")

    def run(self):
        """Background services (gesture + hotkeys). Blocks until stop."""
        a = self.args
        perf.boost()
        threading.Thread(target=self.greet_when_ready, daemon=True).start()
        threading.Thread(target=self._hotkeys, daemon=True).start()
        if not a.no_gesture:
            from gesture_pipeline import GesturePipeline
            self.gesture = GesturePipeline(self)
            threading.Thread(target=self.gesture.run, daemon=True).start()
        try:
            while not self.stop_event.is_set():
                time.sleep(0.2)
        except KeyboardInterrupt:
            self.stop_event.set()

    def _hotkeys(self):
        keys = GlobalKeys()
        while not self.stop_event.is_set():
            g = keys.poll()
            if g == "quit":
                self.stop()
            elif g == "pause":
                self.toggle_pause()
            elif g == "dashboard" and self.dashboard:
                self.dashboard.show()
            time.sleep(0.05)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    for f in ("--no-open", "--no-gesture", "--no-dashboard"):
        ap.add_argument(f, action="store_true")
    args = ap.parse_args()
    setup_logging()

    sup = Supervisor(args)
    want_window = C.DASHBOARD_ENABLED and not args.no_dashboard
    window = None
    if want_window:
        try:
            import webview                      # noqa: F401  (pywebview)
            from dashboard_window import DashboardWindow
            window = sup.dashboard = DashboardWindow(sup)
        except ImportError:
            print("pywebview illa -> dashboard window open aagaadhu. Run: pip install pywebview")

    worker = threading.Thread(target=sup.run, daemon=True)
    worker.start()

    if window is not None:
        try:
            window.run(hidden=(args.no_open or not C.OPEN_DASHBOARD))      # main thread-la block aagum
        except Exception as e:                  # WebView2 runtime illa, etc.
            print("Dashboard window start aagala:", repr(e))
            print("Microsoft Edge WebView2 Runtime install pannunga: https://developer.microsoft.com/microsoft-edge/webview2/")
            sup.dashboard = None
        if sup.dashboard is not None:           # window destroy aanadhu = NIRA quit
            sup.stop_event.set()
    try:
        while worker.is_alive() and not sup.stop_event.is_set():
            worker.join(0.3)
    except KeyboardInterrupt:
        sup.stop_event.set()
    worker.join(2.0)


if __name__ == "__main__":
    main()
