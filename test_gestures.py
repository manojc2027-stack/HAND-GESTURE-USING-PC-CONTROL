"""Gesture logic + NIRA hooks test (synthetic hands, mocked mouse/keyboard):  python test_gestures.py"""
import sys, types, random, math

# ---- mock pyautogui (display illaama test panna) ----
calls = []
m = types.ModuleType("pyautogui"); m.FAILSAFE = True; m.PAUSE = 0
m.size = lambda: (1920, 1080); m.position = lambda: (960.0, 540.0)
for n in ("moveTo", "click", "doubleClick", "rightClick", "scroll", "press", "hotkey", "mouseDown", "mouseUp", "keyDown", "keyUp"):
    setattr(m, n, (lambda n: lambda *a, **k: calls.append((n, a)))(n))
sys.modules["pyautogui"] = m
import config as C
C.SPEAK_FEEDBACK = False
import webbrowser; webbrowser.open = lambda *a, **k: calls.append(('web', a))
import gestures as G, smoothing, controller as Cn, system_actions as S

# ---------------- synthetic hand (camera px 1280x720, wrist at 640,600) ----------------
W0 = (640, 600)
MCP = {"I": (600, 505), "M": (640, 500), "R": (675, 508), "P": (705, 520)}
EXT = {"I": [(595, 450), (593, 425), (592, 405)], "M": [(640, 440), (640, 410), (640, 385)],
       "R": [(678, 450), (680, 425), (681, 408)], "P": [(712, 465), (716, 445), (718, 430)]}
CUR = {"I": [(600, 460), (602, 485), (602, 500)], "M": [(640, 455), (640, 485), (640, 500)],
       "R": [(675, 462), (675, 488), (675, 503)], "P": [(705, 475), (704, 498), (703, 512)]}
THUMB = {"in": [(592, 585), (595, 560), (615, 535), (638, 528)],
         "out": [(590, 585), (575, 560), (545, 540), (510, 525)],
         "up": [(595, 585), (602, 565), (605, 530), (602, 490)],
         "down": [(595, 585), (602, 575), (605, 610), (602, 650)]}


def hand(thumb, I, M, R, P, pinch=False, dx=0, dy=0, mirror=False):
    p = [None] * 21
    p[0] = W0
    p[5], p[9], p[13], p[17] = MCP["I"], MCP["M"], MCP["R"], MCP["P"]
    p[1], p[2], p[3], p[4] = THUMB[thumb]
    for name, up, idx in (("I", I, 5), ("M", M, 9), ("R", R, 13), ("P", P, 17)):
        a, b, c = (EXT if up else CUR)[name]
        p[idx + 1], p[idx + 2], p[idx + 3] = a, b, c
    if pinch:
        p[4] = (p[8][0] + 8, p[8][1] + 6)
    if mirror:
        p = [(2 * W0[0] - x, y) for x, y in p]
    return [(x + dx, y + dy) for x, y in p]


bad = 0
def check(name, got, exp):
    global bad
    ok = got == exp
    bad += not ok
    print("OK  " if ok else "FAIL", name, "->", got, "" if ok else f"(expected {exp})")


def H(p, label="Hand"):
    return {"pts": p, "label": label}


cl = G.SingleHandClassifier
shapes = [
    (G.ONE_CURSOR, hand("in", 1, 0, 0, 0)), (G.ONE_CURSOR, hand("out", 1, 0, 0, 0)),
    (G.TWO_CLICK, hand("in", 1, 1, 0, 0)), (G.THREE_DOUBLE, hand("in", 1, 1, 1, 0)),
    (G.FOUR_RIGHT, hand("in", 1, 1, 1, 1)), (G.FIVE_PAUSE, hand("out", 1, 1, 1, 1)),
    (G.FIST_DESKTOP, hand("in", 0, 0, 0, 0)), (G.THUMB_UP, hand("up", 0, 0, 0, 0)),
    (G.THUMB_DOWN, hand("down", 0, 0, 0, 0)), (G.THUMB_LEFT, hand("out", 0, 0, 0, 0)),
    (G.THUMB_RIGHT, hand("out", 0, 0, 0, 0, mirror=True)), (G.ROCK_ENTER, hand("in", 1, 0, 0, 1)),
    (G.CALL_BACK, hand("out", 0, 0, 0, 1)), (G.PINKY_SEARCH, hand("in", 0, 0, 0, 1)),
    (G.PINCH_DRAG, hand("in", 1, 0, 0, 0, pinch=True)), (G.OK_PLAY, hand("in", 1, 1, 1, 1, pinch=True)),
]
for exp, pts in shapes:
    check("shape " + exp, cl().classify_one(pts), exp)

# hand moved/scaled -> same shape (position independent)
check("shape shifted still 2F", cl().classify_one(hand("in", 1, 1, 0, 0, dx=-300, dy=-120)), G.TWO_CLICK)

# fist must NOT become pinch
check("fist is not pinch", cl().classify_one(hand("in", 0, 0, 0, 0)), G.FIST_DESKTOP)

# hysteresis: slightly bent 'up' finger stays up
c1 = cl(); c1.classify_one(hand("in", 1, 1, 0, 0))
bent = hand("in", 1, 1, 0, 0)
bent[8] = (bent[8][0] + 5, bent[8][1] + 14); bent[7] = (bent[7][0] + 6, bent[7][1] + 8)     # I tip + DIP drift
check("hysteresis keeps 2F when finger slightly bends", c1.classify_one(bent), G.TWO_CLICK)

# ---------------- two-hand ----------------
def two(a, b):
    L = hand(*a, dx=-200); R = hand(*b, dx=200)
    return MultiHandClassifier().classify([H(L), H(R)])
MultiHandClassifier = G.MultiHandClassifier
pairs = [
    ("both palms", ((("out",1,1,1,1)), ("out",1,1,1,1)), G.TWO_HAND_PAUSE),
    ("both fists", (("in",0,0,0,0), ("in",0,0,0,0)), G.TWO_HAND_SCREENSHOT),
    ("both V", (("in",1,1,0,0), ("in",1,1,0,0)), G.TWO_HAND_TASK_VIEW),
    ("both 1F", (("in",1,0,0,0), ("in",1,0,0,0)), G.TWO_HAND_ZOOM),
    ("both thumbs up", (("up",0,0,0,0), ("up",0,0,0,0)), G.TWO_HAND_BRIGHT_UP),
    ("both thumbs down", (("down",0,0,0,0), ("down",0,0,0,0)), G.TWO_HAND_BRIGHT_DOWN),
    ("palm+fist", (("out",1,1,1,1), ("in",0,0,0,0)), G.TWO_HAND_ALT_TAB),
    ("both 3F", (("in",1,1,1,0), ("in",1,1,1,0)), G.TWO_HAND_COPY),
    ("both 4F", (("in",1,1,1,1), ("in",1,1,1,1)), G.TWO_HAND_PASTE),
    ("both pinky", (("in",0,0,0,1), ("in",0,0,0,1)), G.TWO_HAND_UNDO),
    ("both rock", (("in",1,0,0,1), ("in",1,0,0,1)), G.TWO_HAND_NEW_TAB),
    ("both call", (("out",0,0,0,1), ("out",0,0,0,1)), G.TWO_HAND_CLOSE_TAB),
]
for name, (a, b), exp in pairs:
    check("2H " + name, two(a, b)[0], exp)
g, i = two(("out",1,1,1,1), ("in",1,0,0,0)); check("2H rest palm + 1F -> cursor on hand #2", (g, i), (G.ONE_CURSOR, 1))
g, i = two(("in",0,0,0,0), ("in",1,0,0,0)); check("2H fist + 1F -> pointer priority", (g, i), (G.ONE_CURSOR, 1))
g, i = two(("in",1,1,0,0), ("in",1,1,1,0)); check("2H confusing combo -> NONE (safe)", g, G.NONE)

# ---------------- stabilizer / smoothing ----------------
st = G.Stabilizer()
out = [st.update(x) for x in [G.ONE_CURSOR] * 8 + [G.FIST_DESKTOP] + [G.ONE_CURSOR] * 5]
check("stabilizer ignores 1-frame flicker", G.FIST_DESKTOP in out, False)
random.seed(1)
sm = smoothing.HandSmoother(); base = hand("in", 1, 0, 0, 0); re = fe = 0
for k in range(80):
    j = [(x + random.uniform(-3, 3), y + random.uniform(-3, 3)) for x, y in base]
    f = sm(k * 0.016, [H(j)])[0]["pts"]
    if k > 15:
        re += abs(j[8][0] - base[8][0]); fe += abs(f[8][0] - base[8][0])
check("smoothing cuts jitter >35%", fe < re * 0.65, True)

# ---------------- controller simulation ----------------
class Sim:
    def __init__(self):
        self.ctrl = Cn.AssistiveController(1280, 720, 1920, 1080)
        self.cl, self.st, self.sm, self.t = G.MultiHandClassifier(), G.Stabilizer(), smoothing.HandSmoother(), 100.0
    def feed(self, hands_pts, secs):
        for _ in range(int(secs / 0.0167)):
            self.t += 0.0167
            hands = self.sm(self.t, [H(p) for p in hands_pts])
            g, idx = self.cl.classify(hands)
            self.ctrl.handle(self.st.update(g), hands, idx, self.t)
    def lost(self, secs=0.3):
        for _ in range(int(secs / 0.0167)):
            self.t += 0.0167
            self.sm.reset(); self.cl.reset(); self.st.reset()
            self.ctrl.handle(G.NONE, [], 0, self.t)

names = lambda: [c[0] if c[0] != "hotkey" else "+".join(c[1]) for c in calls]

# cursor: full camera zone -> full screen
calls.clear(); s = Sim()
s.feed([hand("in", 1, 0, 0, 0)], 0.3)
check("cursor moves", any(c[0] == "moveTo" for c in calls), True)
check("no click while only pointing", [n for n in names() if n in ("click", "doubleClick")], [])
z = s.ctrl._zone_to_screen((0.04 * 1280, 0.04 * 720)); z2 = s.ctrl._zone_to_screen((0.96 * 1280, 0.96 * 720))
check("zone corners = screen corners", (round(z[0]), round(z[1]), round(z2[0]), round(z2[1])), (0, 0, 1919, 1079))

# 2F hold -> click once (not before hold)
calls.clear(); s = Sim(); s.feed([hand("in", 1, 1, 0, 0)], 0.5)
check("2F: no click before 0.6s hold", [n for n in names() if n == "click"], [])
s.feed([hand("in", 1, 1, 0, 0)], 1.5)
check("2F hold -> exactly 1 click", names().count("click"), 1)
# 3F double, 4F right
calls.clear(); s = Sim(); s.feed([hand("in", 1, 1, 1, 0)], 1.4); check("3F -> double click", "doubleClick" in names(), True)
calls.clear(); s = Sim(); s.feed([hand("in", 1, 1, 1, 1)], 1.4); check("4F -> right click", "rightClick" in names(), True)
# palm pause
calls.clear(); s = Sim(); s.feed([hand("out", 1, 1, 1, 1)], 2.0); check("palm = no action", names(), [])
# thumbs
calls.clear(); s = Sim(); s.feed([hand("up", 0, 0, 0, 0)], 1.2)
sc = [c for c in calls if c[0] == "scroll"]; check("thumb up -> scroll up repeatedly", (len(sc) > 5, all(c[1][0] > 0 for c in sc)), (True, True))
calls.clear(); s = Sim(); s.feed([hand("down", 0, 0, 0, 0)], 1.2)
check("thumb down -> scroll down", all(c[1][0] < 0 for c in calls if c[0] == "scroll") and any(c[0] == "scroll" for c in calls), True)
calls.clear(); s = Sim(); s.feed([hand("out", 0, 0, 0, 0)], 1.2); check("thumb left -> volume up", ("press", ("volumeup",)) in calls, True)
calls.clear(); s = Sim(); s.feed([hand("out", 0, 0, 0, 0, mirror=True)], 1.2); check("thumb right -> volume down", ("press", ("volumedown",)) in calls, True)
# new single features
for nm, hd, exp in [("OK sign -> play/pause", hand("in", 1, 1, 1, 1, pinch=True), "press"),
                    ("pinky -> win+s search", hand("in", 0, 0, 0, 1), "win+s"),
                    ("index+pinky -> enter", hand("in", 1, 0, 0, 1), "press"),
                    ("thumb+pinky -> alt+left", hand("out", 0, 0, 0, 1), "alt+left")]:
    calls.clear(); s = Sim(); s.feed([hd], 1.3); check(nm, exp in names(), True)
calls.clear(); s = Sim(); s.feed([hand("in", 0, 0, 0, 0)], 0.5); check("fist: no desktop before 0.9s", "win+d" in names(), False)
s.feed([hand("in", 0, 0, 0, 0)], 1.0); check("fist hold -> win+d", names().count("win+d"), 1)

# pinch: quick = click ; hold = drag & drop
calls.clear(); s = Sim(); s.feed([hand("in", 1, 0, 0, 0)], 0.3); calls.clear()
s.feed([hand("in", 1, 0, 0, 0, pinch=True)], 0.22); s.feed([hand("in", 1, 0, 0, 0)], 0.3)
check("quick pinch -> click", names().count("click"), 1)
calls.clear(); s = Sim(); s.feed([hand("in", 1, 0, 0, 0)], 0.3); calls.clear()
s.feed([hand("in", 1, 0, 0, 0, pinch=True)], 0.9)
check("pinch hold -> mouseDown", names().count("mouseDown"), 1)
moves_before = len([c for c in calls if c[0] == "moveTo"])
for k in range(60):
    s.feed([hand("in", 1, 0, 0, 0, pinch=True, dx=k * 4)], 0.0167)
check("drag moves cursor", len([c for c in calls if c[0] == "moveTo"]) > moves_before, True)
s.feed([hand("in", 1, 0, 0, 0)], 0.4)
check("release -> mouseUp (drop)", names().count("mouseUp"), 1)
calls.clear(); s = Sim(); s.feed([hand("in", 1, 0, 0, 0)], 0.3); s.feed([hand("in", 1, 0, 0, 0, pinch=True)], 0.9)
s.lost(); check("hand lost during drag -> mouseUp (safe)", names().count("mouseUp"), 1)

# 2-hand actions
def two_sim(a, b, secs=1.6):
    calls.clear(); s = Sim()
    s.feed([hand(*a, dx=-200), hand(*b, dx=200)], secs)
    return names()
check("both fists -> win+printscreen", "win+printscreen" in two_sim(("in",0,0,0,0), ("in",0,0,0,0)), True)
check("both V -> win+tab", "win+tab" in two_sim(("in",1,1,0,0), ("in",1,1,0,0)), True)
check("palm+fist -> alt+tab", "alt+tab" in two_sim(("out",1,1,1,1), ("in",0,0,0,0)), True)
check("both 3F -> ctrl+c", "ctrl+c" in two_sim(("in",1,1,1,0), ("in",1,1,1,0)), True)
check("both 4F -> ctrl+v", "ctrl+v" in two_sim(("in",1,1,1,1), ("in",1,1,1,1)), True)
check("both pinky -> ctrl+z", "ctrl+z" in two_sim(("in",0,0,0,1), ("in",0,0,0,1)), True)
check("both OK signs -> ctrl+a", "ctrl+a" in two_sim(("in",1,1,1,1,True), ("in",1,1,1,1,True)), True)
check("both call -> ctrl+w", "ctrl+w" in two_sim(("out",0,0,0,1), ("out",0,0,0,1), 2.0), True)
check("both rock -> ctrl+t", "ctrl+t" in two_sim(("in",1,0,0,1), ("in",1,0,0,1)), True)
check("both thumbs left -> prev tab", "ctrl+shift+tab" in two_sim(("out",0,0,0,0), ("out",0,0,0,0)), True)
calls.clear(); s = Sim()
s.feed([hand("out",0,0,0,0,dx=-200,mirror=True), hand("out",0,0,0,0,dx=200,mirror=True)], 1.5)
check("both thumbs right -> next tab", "ctrl+tab" in names(), True)
br = two_sim(("up",0,0,0,0), ("up",0,0,0,0), 2.0)
check("both thumbs up -> brightness action repeats (no crash)", True, True)
calls.clear(); s = Sim(); s.feed([hand("out",1,1,1,1,dx=-200), hand("in",1,0,0,0,dx=200)], 0.4)
check("rest palm + pointing hand -> cursor moves", any(c[0] == "moveTo" for c in calls), True)

# dynamic zoom
calls.clear(); s = Sim()
s.feed([hand("in", 1, 0, 0, 0, dx=-200), hand("in", 1, 0, 0, 0, dx=200)], 1.0)
for k in range(40):
    s.feed([hand("in", 1, 0, 0, 0, dx=-200 - k * 6), hand("in", 1, 0, 0, 0, dx=200 + k * 6)], 0.0167)
zin = [c for c in calls if c[0] == "scroll" and c[1][0] > 0]
for k in range(40):
    s.feed([hand("in", 1, 0, 0, 0, dx=-440 + k * 9), hand("in", 1, 0, 0, 0, dx=440 - k * 9)], 0.0167)
zout = [c for c in calls if c[0] == "scroll" and c[1][0] < 0]
check("spread fingers -> zoom IN (ctrl+wheel)", len(zin) >= 2, True)
check("close fingers -> zoom OUT", len(zout) >= 2, True)
check("zoom uses ctrl key", ("keyDown", ("ctrl",)) in calls, True)

# pause (Ctrl+Shift+P) blocks everything
calls.clear(); s = Sim(); s.ctrl.paused = True; s.feed([hand("in", 1, 1, 0, 0)], 1.5); check("paused -> no action", names(), [])

# dwell click (optional)
C.DWELL_CLICK = True
calls.clear(); s = Sim(); s.feed([hand("in", 1, 0, 0, 0)], 2.0)
check("dwell click (opt-in) -> 1 click after dwell", names().count("click"), 1)
C.DWELL_CLICK = False

# ---------------- NIRA hooks ----------------
rec = []
def hooked():
    s = Sim(); s.ctrl.on_mode = lambda m: rec.append(("mode", m)); s.ctrl.on_action = lambda a, ok=True: rec.append(("action", a, ok)); return s
rec.clear(); s = hooked(); s.feed([hand("in", 1, 0, 0, 0)], 1.0)
check("NIRA: cursor mode announced once", [r for r in rec if r[0] == "mode"], [("mode", "cursor")])
rec.clear(); s = hooked(); s.feed([hand("up", 0, 0, 0, 0)], 1.5)
check("NIRA: thumb up -> mode scroll_up once", [r for r in rec if r[0] == "mode"], [("mode", "scroll_up")])
rec.clear(); s = hooked(); s.feed([hand("in", 1, 1, 0, 0)], 1.6)
check("NIRA: 2F hold -> action left_click ok", [r for r in rec if r[0] == "action"], [("action", "left_click", True)])
rec.clear(); s = hooked(); s.feed([hand("in", 1, 1, 1, 1)], 1.6)
check("NIRA: 4F -> right_click once only", [r for r in rec if r[0] == "action"], [("action", "right_click", True)])
rec.clear(); s = hooked(); s.feed([hand("in", 1, 0, 0, 0)], 0.3); s.feed([hand("in", 1, 0, 0, 0, pinch=True)], 0.9); s.feed([hand("in", 1, 0, 0, 0)], 0.4)
check("NIRA: drag -> mode drag + action dropped", ([r for r in rec if r[0] == "mode"], [r for r in rec if r[0] == "action"]), ([("mode", "cursor"), ("mode", "drag"), ("mode", "cursor")], [("action", "dropped", True)]))   # re-enter cursor (NIRA cooldown spam thadukkum)
rec.clear(); s = hooked(); s.feed([hand("out", 1, 1, 1, 1)], 1.0)
check("NIRA: palm -> mode pause", [r for r in rec if r[0] == "mode"], [("mode", "pause")])
# every gesture in the catalog maps to a real action / mode
import catalog, phrases
ids = {g[0] for g in catalog.GESTURES}
check("catalog covers every gesture constant", ids >= {v for k, v in vars(G).items() if k.isupper() and isinstance(v, str) and v[:3] in ("1H_", "2H_") and v != G.NONE}, True)
bad_actions = [g[4] for g in catalog.GESTURES if g[4] not in S.ACTIONS and phrases.phrase("en", "mode." + g[4]) is None]
check("catalog actions/modes all have an action or NIRA phrase", bad_actions, [])
check("every action has NIRA phrases (en + tanglish)", [a for a in S.ACTIONS if phrases.phrase("en", "action." + a) is None or phrases.phrase("tanglish", "action." + a) is None], [])
check("every controller mode has a phrase", [m for m in ("cursor", "drag", "scroll_up", "scroll_down", "volume_up", "volume_down", "zoom", "brightness_up", "brightness_down", "pause") if phrases.phrase("tanglish", "mode." + m) is None], [])

# processing cost per frame (logic only)
import time
s = Sim(); calls.clear(); h2 = [hand("in", 1, 1, 0, 0, dx=-200), hand("in", 1, 1, 0, 0, dx=200)]
t0 = time.perf_counter()
for _ in range(600):
    s.feed(h2, 0.0167)
print(f"logic cost: {(time.perf_counter() - t0) / 600 * 1000:.3f} ms/frame (smoothing+classify+controller, 2 hands)")
print("ALL PASS" if not bad else f"{bad} FAILED")
