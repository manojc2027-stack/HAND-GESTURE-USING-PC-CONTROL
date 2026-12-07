"""Thread-safe event bus + shared STATE (gesture pipeline, dashboard ellaam idhai share pannum)."""
import copy
import queue
import threading
import time
from collections import deque


class EventBus:
    def __init__(self):
        self.subs = []
        self.lock = threading.Lock()
        self.last_client_seen = 0.0

    def subscribe(self, maxsize=500):
        q = queue.Queue(maxsize)
        with self.lock:
            self.subs.append(q)
        self.last_client_seen = time.time()
        return q

    def unsubscribe(self, q):
        with self.lock:
            if q in self.subs:
                self.subs.remove(q)
        self.last_client_seen = time.time()

    def clients(self):
        with self.lock:
            return len(self.subs)

    def emit(self, type_, data=None):
        msg = {"type": type_, "data": data, "t": time.time()}
        with self.lock:
            subs = list(self.subs)
        for q in subs:
            try:
                q.put_nowait(msg)
            except queue.Full:
                pass


class State:
    def __init__(self):
        self.lock = threading.RLock()
        self.d = {
            "gesture": {"name": "NONE", "label": "READY", "status": "Starting...", "progress": 0.0, "hands": 0, "active": 0},
            "fps": 0.0, "latency": 0.0,
            "camera": {"ok": False, "w": 0, "h": 0, "error": ""},
            "paused": False, "speaking": False,
            "last_action": None,
            "settings": {},
        }
        self.log = deque(maxlen=80)

    def get(self, key, default=None):
        with self.lock:
            return self.d.get(key, default)

    def set(self, key, value):
        with self.lock:
            self.d[key] = value

    def update(self, key, **kw):
        with self.lock:
            self.d[key].update(kw)

    def snapshot(self, with_log=False):
        with self.lock:
            s = copy.deepcopy(self.d)
            if with_log:
                s["log"] = list(self.log)
            return s


BUS = EventBus()
STATE = State()


def log_event(kind, title, detail="", icon=""):
    """Activity timeline-ku. kind: gesture|system|nira"""
    item = {"t": time.time(), "kind": kind, "title": title, "detail": detail, "icon": icon}
    STATE.log.appendleft(item)
    BUS.emit("log", item)
    return item
