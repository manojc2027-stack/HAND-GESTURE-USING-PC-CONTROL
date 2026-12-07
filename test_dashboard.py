"""Backend + native-window bridge test (camera / browser / pywebview illaama).   python test_dashboard.py"""
import json, os, sys, tempfile, threading, time, types

# ---- fake pyautogui + fake pywebview ----
calls = []
m = types.ModuleType("pyautogui"); m.FAILSAFE = True; m.PAUSE = 0; m.size = lambda: (1920, 1080); m.position = lambda: (0, 0)
for n in ("moveTo", "click", "doubleClick", "rightClick", "scroll", "press", "hotkey", "mouseDown", "mouseUp", "keyDown", "keyUp"):
    setattr(m, n, (lambda n: lambda *a, **k: calls.append((n, a)))(n))
sys.modules["pyautogui"] = m


class Ev:
    def __init__(self): self.fns = []
    def __iadd__(self, f): self.fns.append(f); return self
    def fire(self):
        res = [f() for f in self.fns]
        return not any(r is False for r in res)           # False = cancelled


class FakeWindow:
    def __init__(self, **kw):
        self.kw = kw; self.events = types.SimpleNamespace(closing=Ev()); self.js = []; self.log = []; self.alive = True
    def evaluate_js(self, js): self.js.append(js); return None
    def hide(self): self.log.append("hide")
    def show(self): self.log.append("show")
    def restore(self): self.log.append("restore")
    def destroy(self):
        self.log.append("destroy")
        if self.events.closing.fire(): self.alive = False


fake_webview = types.ModuleType("webview")
WIN = {}
def create_window(title, url=None, **kw):
    WIN["w"] = FakeWindow(title=title, url=url, **kw); return WIN["w"]
def start(**kw):
    WIN["start_kw"] = kw
    t0 = time.time()
    while WIN["w"].alive and time.time() - t0 < 10: time.sleep(0.05)
fake_webview.create_window, fake_webview.start = create_window, start
sys.modules["webview"] = fake_webview

import config as C
C.SPEAK_FEEDBACK = False
import settings as ST
tmp = os.path.join(tempfile.mkdtemp(), "s.json")
orig = ST.Settings.__init__
ST.Settings.__init__ = lambda self, path=None: orig(self, tmp)
import main
from bus import BUS, STATE
import dashboard_window as DW

bad = 0
def check(name, got, exp):
    global bad
    ok = got == exp
    bad += not ok
    print("OK  " if ok else "FAIL", name, "->", got, "" if ok else f"(expected {exp})")

# ---- sound feature is really gone ----
for mod in ("sound_engine", "sound_control", "server"):
    try:
        __import__(mod); gone = False
    except ImportError:
        gone = True
    check(f"module '{mod}' removed / not needed", gone, True)
check("no sound/mic keys in settings", [k for k in ST.Settings().snapshot() if "sound" in k or "mic" in k or "sens" in k], [])
check("no sound/mic keys in STATE", [k for k in STATE.snapshot() if "sound" in k or "mic" in k], [])
import catalog, phrases
check("catalog has no sounds", sorted(catalog.full_catalog()), ["actions", "gestures"])
check("no mic/clap phrases", [k for k in phrases.TANGLISH if "mic" in k or "sound" in k or "unmapped" in k], [])
check("dashboard files have no sound UI", [f for f in ("index.html", "app.js", "style.css")
      if any(w in open(os.path.join("dashboard", f), encoding="utf-8").read().lower() for w in ("clap", "whistle", "microphone", "sensitivity", "calibrate", "page-sounds", "wave2"))], [])
check("no localhost / fetch / EventSource in dashboard js", [w for w in ("fetch(", "EventSource", "127.0.0.1", "localhost") if w in open("dashboard/app.js", encoding="utf-8").read()], [])
check("no server import in python", [f for f in os.listdir(".") if f.endswith(".py") and not f.startswith("test_") and "http.server" in open(f, encoding="utf-8").read()], [])

check("sounddevice not required / not imported anywhere", ("sounddevice" in open("requirements.txt").read(), [f for f in os.listdir(".") if f.endswith(".py") and not f.startswith("test_") and "sounddevice" in open(f, encoding="utf-8").read()]), (False, []))

# ---- supervisor + commands ----
args = types.SimpleNamespace(no_open=False, no_gesture=True, no_dashboard=False)
sup = main.Supervisor(args)
win = sup.dashboard = DW.DashboardWindow(sup)
api = win.api
exposed = [n for n in dir(api) if not n.startswith("_")]
check("js api exposes only the 4 methods", sorted(exposed), ["command", "get_catalog", "get_state", "ready"])
st = api.get_state()
check("state has settings + log, json-able", ("settings" in st and "log" in st, bool(json.dumps(st))), (True, True))
check("state has no mic/sound", [k for k in st if "mic" in k or "sound" in k], [])
check("catalog json-able", sorted(json.loads(json.dumps(api.get_catalog()))), ["actions", "gestures"])
check("unknown command rejected", api.command("rm_rf")["ok"], False)
check("old sound commands rejected", [api.command(c, {"key": "clap_1"})["ok"] for c in ("test_sound", "set_sound", "calibrate")], [False] * 3)
check("bad payload doesn't crash", api.command("set_setting", "garbage")["ok"], False)

# ---- push pump ----
threading.Thread(target=sup.run, daemon=True).start()
check("ready() starts live push", api.ready(), True)
time.sleep(0.6)
js_batches = [j for j in win.window.js] if win.window else []
win.window = FakeWindow(); fw = win.window         # attach a fake window for evaluate_js
BUS.emit("speak", {"text": "hi", "key": "action.copy"}); BUS.emit("log", {"t": time.time(), "kind": "gesture", "title": "Copy", "detail": "", "icon": "copy"})
time.sleep(1.0)
payload = [json.loads(j[len("window.NIRA_PUSH && window.NIRA_PUSH("):-1]) for j in fw.js]
types_seen = {e["type"] for b in payload for e in b}
check("python->js push has state + speak + log", {"state", "speak", "log"} <= types_seen, True)
check("states are coalesced (max 1 per batch)", all(sum(e["type"] == "state" for e in b) <= 1 for b in payload), True)
check("pushed state has camera/gesture, no mic", all("camera" in e["data"] and "mic" not in e["data"] for b in payload for e in b if e["type"] == "state"), True)
check("dashboard counts as a client (NIRA voice in window)", BUS.clients() >= 1, True)

# ---- commands from the UI ----
paused0 = STATE.get("paused")
api.command("toggle_pause"); time.sleep(0.2)
check("toggle_pause works", STATE.get("paused"), not paused0)
api.command("resume"); time.sleep(0.1)
check("resume works", STATE.get("paused"), False)
check("set language english", api.command("set_setting", {"key": "lang", "value": "en"})["ok"], True)
n0 = len(fw.js); api.command("say"); time.sleep(0.6)
check("NIRA speaks English test phrase", any("Voice test is working" in j for j in fw.js[n0:]), True)
check("invalid language rejected", api.command("set_setting", {"key": "lang", "value": "klingon"})["ok"], False)
api.command("set_setting", {"key": "lang", "value": "tanglish"})
check("gesture off / on", [api.command("set_setting", {"key": "gesture_enabled", "value": v})["ok"] for v in (False, True)], [True, True])
check("old sound settings rejected", [api.command("set_setting", {"key": k, "value": 1})["ok"] for k in ("sound_enabled", "sensitivity", "sound_map")], [False] * 3)
check("settings persisted", json.load(open(tmp))["lang"], "tanglish")
open(tmp, "w").write(json.dumps({"lang": "en", "sound_map": {"clap_1": "open_youtube"}, "sensitivity": 9, "sound_enabled": True}))
s2 = ST.Settings()
check("old settings.json loads (sound keys ignored)", (s2.get("lang"), sorted(s2.snapshot())), ("en", ["chatty", "gesture_enabled", "lang", "voice"]))
api.command("clear_log"); check("clear log", len(STATE.log), 0)

# ---- real window lifecycle with fake pywebview ----
sup2 = main.Supervisor(types.SimpleNamespace(no_open=False, no_gesture=True, no_dashboard=False))
w2 = sup2.dashboard = DW.DashboardWindow(sup2)
res = {}
th = threading.Thread(target=lambda: w2.run(hidden=False)); th.start(); time.sleep(0.4)
fw2 = WIN["w"]
check("window is native: file path url, js api, no http", (os.path.isabs(fw2.kw["url"]) and fw2.kw["url"].endswith("index.html"), fw2.kw["js_api"] is w2.api, "http" in fw2.kw["url"]), (True, True, False))
check("webview.start() without http_server", "http_server" not in WIN["start_kw"] or WIN["start_kw"]["http_server"] is False, True)
fw2.events.closing.fire(); time.sleep(0.2)
check("X button hides window instead of closing", ("hide" in fw2.log, fw2.alive, sup2.stop_event.is_set()), (True, True, False))
w2.show(); check("Ctrl+Shift+D -> window shown again", fw2.log[-2:], ["restore", "show"])
threading.Thread(target=sup2.stop, daemon=True).start(); th.join(5)
check("quit -> window really destroyed", (fw2.alive, th.is_alive(), sup2.stop_event.is_set()), (False, False, True))

# ---- main() headless fallback when pywebview missing ----
sys.modules.pop("webview"); sys.modules["webview"] = None          # import webview -> ImportError
sys.argv = ["main.py", "--no-gesture"]
r = {}
def run_main():
    main.main(); r["done"] = True
orig_sup_run = main.Supervisor.run
main.Supervisor.run = lambda self: (time.sleep(0.5), self.stop_event.set())
t = threading.Thread(target=run_main); t.start(); t.join(6)
main.Supervisor.run = orig_sup_run
check("no pywebview -> NIRA still runs headless (no crash)", r.get("done"), True)

# ---- quit via dashboard ----
sup.stop_event.clear()
api.command("quit"); time.sleep(0.6)
check("quit command stops supervisor", sup.stop_event.is_set(), True)
print("ALL PASS" if not bad else f"{bad} FAILED")
sys.exit(1 if bad else 0)
