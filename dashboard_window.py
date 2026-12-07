"""NIRA dashboard = native desktop window (pywebview + Edge WebView2).

localhost / HTTP server / browser edhuvum illa. Python <-> JavaScript direct bridge:
  JS  -> Python : window.pywebview.api.get_state() / get_catalog() / command(cmd, payload) / ready()
  Python -> JS  : window.evaluate_js("window.NIRA_PUSH([...events])")   (state, log, speak, settings)
Window-ai X-la close pannina NIRA background-la run aagum (window hide aagum). Ctrl+Shift+D = thirumba open.
"""
import json
import os
import queue
import threading
import time

import config as C
import catalog
from bus import BUS, STATE

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard")
INDEX = os.path.join(ROOT, "index.html")


# ---------------------------------------------------------------- commands (UI -> backend)
def handle_command(sup, cmd, p):
    """Dashboard-oda ellaa button / switch / dropdown-um inga dhaan varum. Window illaama kooda test pannalam."""
    p = p or {}
    if cmd == "toggle_pause":
        sup.toggle_pause()
    elif cmd == "pause":
        sup.set_paused(True)
    elif cmd == "resume":
        sup.set_paused(False)
    elif cmd == "set_setting":
        return {"ok": sup.apply_setting(str(p.get("key")), p.get("value"))}
    elif cmd == "say":
        sup.nira.event_system("test")
    elif cmd == "clear_log":
        STATE.log.clear()
        BUS.emit("log_clear", {})
    elif cmd == "quit":
        threading.Thread(target=sup.stop, daemon=True).start()
    else:
        return {"ok": False, "error": "unknown command"}
    return {"ok": True}


def full_state(sup):
    s = STATE.snapshot(with_log=True)
    s["settings"] = sup.settings.snapshot()
    return s


def compact_state():
    s = STATE.snapshot()
    s.pop("settings", None)
    return s


class DashboardApi:
    """pywebview js_api. (Attributes '_' prefix -> JS-ku expose aagaadhu.)"""

    def __init__(self, win):
        self._win = win

    def get_state(self):
        return full_state(self._win.sup)

    def get_catalog(self):
        return catalog.full_catalog()

    def command(self, cmd, payload=None):
        try:
            return handle_command(self._win.sup, str(cmd), payload if isinstance(payload, dict) else {})
        except Exception as e:                       # UI-ai crash pannaadhu
            return {"ok": False, "error": str(e)[:100]}

    def ready(self):
        """Page load aagi JS ready aanadhum call pannum -> live events start."""
        self._win.start_push()
        return True


class DashboardWindow:
    def __init__(self, sup):
        self.sup = sup
        self.window = None
        self.api = DashboardApi(self)
        self._q = None
        self._push_started = False
        self._lock = threading.Lock()
        self._closing_for_real = False

    # ---------------- push: Python -> JS ----------------
    def start_push(self):
        with self._lock:
            if self._push_started:
                return
            self._push_started = True
            self._q = BUS.subscribe(maxsize=1000)
        threading.Thread(target=self._publisher, daemon=True).start()
        threading.Thread(target=self._pump, daemon=True).start()

    def _publisher(self):
        while not self.sup.stop_event.is_set():
            if BUS.clients():
                BUS.emit("state", compact_state())
            time.sleep(0.1)

    def _pump(self):
        q = self._q
        while not self.sup.stop_event.is_set():
            try:
                first = q.get(timeout=0.5)
            except queue.Empty:
                continue
            batch = [first]
            try:
                while len(batch) < 300:
                    batch.append(q.get_nowait())
            except queue.Empty:
                pass
            # state events 10/sec varum - kadaisi onnu mattum anuppu (UI lag aagaadhu)
            last_state = None
            out = []
            for m in batch:
                if m["type"] == "state":
                    last_state = m
                else:
                    out.append(m)
            if last_state is not None:
                out.append(last_state)
            self.eval_js("window.NIRA_PUSH && window.NIRA_PUSH(" + json.dumps(out) + ")")
        BUS.unsubscribe(q)

    def eval_js(self, js):
        w = self.window
        if w is None:
            return None
        try:
            return w.evaluate_js(js)
        except Exception:
            return None

    # ---------------- window control ----------------
    def show(self):
        w = self.window
        if w is None:
            return
        for name in ("restore", "show"):
            try:
                getattr(w, name)()
            except Exception:
                pass

    def hide(self):
        try:
            self.window.hide()
        except Exception:
            pass

    def close(self):
        """Nijama close (NIRA quit aagumbodhu)."""
        self._closing_for_real = True
        try:
            self.window.destroy()
        except Exception:
            pass

    def _on_closing(self):
        if self._closing_for_real or self.sup.stop_event.is_set():
            return True
        # X = background-la irukku, NIRA run aagitte irukkum. Handler UI thread-ai block pannum, adhanaala hide-ai vera thread-la (deadlock illa).
        threading.Thread(target=self.hide, daemon=True).start()
        return False

    def run(self, hidden=False):
        """Main thread-la block aagum. Window destroy aanadhum return aagum."""
        import webview
        self.window = webview.create_window(
            C.DASHBOARD_TITLE, url=INDEX, js_api=self.api,
            width=C.DASHBOARD_SIZE[0], height=C.DASHBOARD_SIZE[1], min_size=tuple(C.DASHBOARD_MIN_SIZE),
            background_color="#0a0820", hidden=hidden, text_select=False)
        self.window.events.closing += self._on_closing

        def watch_stop():
            self.sup.stop_event.wait()
            time.sleep(0.9)               # goodbye speech ketkattum
            self.close()
        threading.Thread(target=watch_stop, daemon=True).start()

        os.environ.setdefault("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "--autoplay-policy=no-user-gesture-required")
        kw = {"gui": "edgechromium"} if os.name == "nt" else {}
        webview.start(**kw)
