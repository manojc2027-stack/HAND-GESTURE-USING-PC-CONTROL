"""Camera -> MediaPipe -> gestures -> controller. Background-la mattum; screen-la camera theriyaadhu."""
import ctypes
import sys
import time

import config as C
import gestures as G
from bus import STATE, log_event
from camera import FastCamera
from controller import AssistiveController
from hand_tracker import HandTracker
from smoothing import HandSmoother


def get_screen_size():
    if sys.platform.startswith("win"):
        try:
            u = ctypes.windll.user32
            u.SetProcessDPIAware()
            return u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        except Exception:
            pass
    try:
        import pyautogui
        return tuple(pyautogui.size())
    except Exception:
        return 1920, 1080


class GesturePipeline:
    def __init__(self, sup):
        self.sup = sup
        self.ctrl = None
        self.running = False

    def _on_action(self, aid, ok):
        import system_actions as S
        label = S.ACTIONS.get(aid, {}).get("label", aid.replace("_", " ").title())
        self.sup.nira.event_action(aid, ok)
        item = {"id": aid, "label": label, "ok": ok, "source": "gesture", "t": time.time()}
        STATE.set("last_action", item)
        log_event("gesture", label, self.ctrl.label if self.ctrl else "", aid)

    def run(self):
        sup = self.sup
        cam = FastCamera()
        if not cam.isOpened():
            STATE.update("camera", ok=False, error="Camera open aagala")
            sup.nira.event_system("camera_missing")
            log_event("system", "Camera not found", "config.py -> CAM_INDEX", "camera_off")
            return
        frame, _ = cam.read(3.0)
        if frame is None:
            STATE.update("camera", ok=False, error="Camera frame varala")
            sup.nira.event_system("camera_missing")
            cam.release()
            return
        ch, cw = frame.shape[:2]
        sw, sh = get_screen_size()
        STATE.update("camera", ok=True, w=cw, h=ch, error="")
        log_event("system", "Camera active (background)", f"{cw}x{ch}", "camera")

        tracker = HandTracker()
        smoother, classifier, stabilizer = HandSmoother(), G.MultiHandClassifier(), G.Stabilizer()
        ctrl = self.ctrl = AssistiveController(cw, ch, sw, sh)
        ctrl.on_mode = sup.nira.event_mode
        ctrl.on_action = self._on_action

        import cv2
        fps, prev_t, lat_ms = 0.0, time.perf_counter(), 0.0
        lat_sum = lat_max = n = 0.0
        last_log = last_pub = time.perf_counter()
        self.running = True
        try:
            while not sup.stop_event.is_set():
                frame, t_cap = cam.read(1.0)
                if frame is None:
                    continue
                enabled = sup.settings.get("gesture_enabled")
                ctrl.paused = (not enabled) or STATE.get("paused")
                if not enabled:
                    time.sleep(0.03)
                    continue
                if C.MIRROR:
                    frame = cv2.flip(frame, 1)
                try:
                    raw = tracker.process(frame, t_cap)
                    if not raw:
                        smoother.reset(); classifier.reset(); stabilizer.reset()
                        g_name, hands_n = G.NONE, 0
                        ctrl.handle(G.NONE, [], 0, t_cap)
                    else:
                        hands = smoother(t_cap, raw)
                        raw_g, idx = classifier.classify(hands)
                        g_name = stabilizer.update(raw_g)
                        ctrl.handle(g_name, hands, idx, t_cap)
                        hands_n = len(hands)
                except Exception as e:
                    print("frame error:", repr(e))
                    g_name, hands_n = G.NONE, 0

                now = time.perf_counter()
                lat = (now - t_cap) * 1000
                lat_ms = 0.9 * lat_ms + 0.1 * lat
                lat_sum += lat; lat_max = max(lat_max, lat); n += 1
                fps = 0.9 * fps + 0.1 / max(now - prev_t, 1e-6)
                prev_t = now
                if now - last_pub > 0.04:
                    last_pub = now
                    STATE.set("gesture", {"name": g_name, "label": ctrl.label, "status": ctrl.status,
                                          "progress": round(ctrl.progress, 3), "hands": hands_n, "active": ctrl.active_idx})
                    STATE.set("fps", round(fps, 1))
                    STATE.set("latency", round(lat_ms, 1))
                if now - last_log >= C.LATENCY_LOG_SEC and n:
                    print(f"[latency] capture->action avg {lat_sum / n:.1f} ms, max {lat_max:.1f} ms, {fps:.0f} fps")
                    lat_sum = lat_max = n = 0.0
                    last_log = now
        finally:
            ctrl.release_all()
            tracker.close()
            cam.release()
            STATE.update("camera", ok=False)
            self.running = False
