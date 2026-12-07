"""Threaded camera: eppovum LATEST frame mattum (buffer lag illa). Processing slow-a irundhaalum stale frame process aagaadhu."""
import sys
import threading
import time

import cv2

import config as C


def open_camera():
    backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
    cap = cv2.VideoCapture(C.CAM_INDEX, backend)
    if C.CAM_FOURCC:
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*C.CAM_FOURCC))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, C.CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, C.CAM_H)
    cap.set(cv2.CAP_PROP_FPS, C.CAM_FPS)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


class FastCamera:
    def __init__(self, cap=None):
        self.cap = cap if cap is not None else open_camera()
        self.cond = threading.Condition()
        self.frame, self.t, self.seq, self.last_seq = None, 0.0, 0, 0
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def isOpened(self):
        return self.cap.isOpened()

    def _loop(self):
        while self.running:
            ok, f = self.cap.read()
            if not ok:
                time.sleep(0.005)
                continue
            t = time.perf_counter()
            with self.cond:
                self.frame, self.t, self.seq = f, t, self.seq + 1
                self.cond.notify_all()

    def read(self, timeout=1.0):
        """(frame, capture_time) ; naya frame varum varai wait. Timeout-la (None, 0)."""
        with self.cond:
            if not self.cond.wait_for(lambda: self.seq != self.last_seq, timeout):
                return None, 0.0
            self.last_seq = self.seq
            return self.frame, self.t

    def release(self):
        self.running = False
        self.thread.join(timeout=1.0)
        self.cap.release()
