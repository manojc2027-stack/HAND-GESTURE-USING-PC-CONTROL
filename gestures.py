"""Single-Hand & Two-Hand gesture recognition (Advanced: 33 features, hysteresis, pinch, pointer priority)."""
import math
from collections import Counter, deque

import config as C

# ---------------- Single-hand gestures ----------------
ONE_CURSOR = "1H_CURSOR"
TWO_CLICK = "1H_LEFT_CLICK"
THREE_DOUBLE = "1H_DOUBLE_CLICK"
FOUR_RIGHT = "1H_RIGHT_CLICK"
FIVE_PAUSE = "1H_PAUSE_REST"
FIST_DESKTOP = "1H_DESKTOP"
THUMB_UP = "1H_SCROLL_UP"
THUMB_DOWN = "1H_SCROLL_DOWN"
THUMB_LEFT = "1H_VOL_UP"
THUMB_RIGHT = "1H_VOL_DOWN"
ROCK_ENTER = "1H_ENTER"
CALL_BACK = "1H_BACK"
PINCH_DRAG = "1H_PINCH_DRAG"
OK_PLAY = "1H_OK_PLAYPAUSE"
PINKY_SEARCH = "1H_PINKY_SEARCH"

# ---------------- Two-hand gestures ----------------
TWO_HAND_PAUSE = "2H_BOTH_PALMS_PAUSE"
TWO_HAND_SCREENSHOT = "2H_BOTH_FISTS_SCREENSHOT"
TWO_HAND_TASK_VIEW = "2H_BOTH_V_TASKVIEW"
TWO_HAND_ZOOM = "2H_BOTH_1F_ZOOM"
TWO_HAND_BRIGHT_UP = "2H_BOTH_THUMBS_UP_BRIGHT+"
TWO_HAND_BRIGHT_DOWN = "2H_BOTH_THUMBS_DOWN_BRIGHT-"
TWO_HAND_ALT_TAB = "2H_PALM_AND_FIST_SWITCH_APP"
TWO_HAND_TAB_PREV = "2H_TAB_PREV"
TWO_HAND_TAB_NEXT = "2H_TAB_NEXT"
TWO_HAND_COPY = "2H_COPY"
TWO_HAND_PASTE = "2H_PASTE"
TWO_HAND_UNDO = "2H_UNDO"
TWO_HAND_SELECT_ALL = "2H_SELECT_ALL"
TWO_HAND_CLOSE_TAB = "2H_CLOSE_TAB"
TWO_HAND_NEW_TAB = "2H_NEW_TAB"

NONE = "NONE"

TWO_HAND_GESTURES = {
    TWO_HAND_PAUSE, TWO_HAND_SCREENSHOT, TWO_HAND_TASK_VIEW, TWO_HAND_ZOOM, TWO_HAND_BRIGHT_UP,
    TWO_HAND_BRIGHT_DOWN, TWO_HAND_ALT_TAB, TWO_HAND_TAB_PREV, TWO_HAND_TAB_NEXT, TWO_HAND_COPY,
    TWO_HAND_PASTE, TWO_HAND_UNDO, TWO_HAND_SELECT_ALL, TWO_HAND_CLOSE_TAB, TWO_HAND_NEW_TAB,
}

PAIRS = {
    (FIVE_PAUSE, FIVE_PAUSE): TWO_HAND_PAUSE,
    (FIST_DESKTOP, FIST_DESKTOP): TWO_HAND_SCREENSHOT,
    (TWO_CLICK, TWO_CLICK): TWO_HAND_TASK_VIEW,
    (ONE_CURSOR, ONE_CURSOR): TWO_HAND_ZOOM,
    (THUMB_UP, THUMB_UP): TWO_HAND_BRIGHT_UP,
    (THUMB_DOWN, THUMB_DOWN): TWO_HAND_BRIGHT_DOWN,
    (THUMB_LEFT, THUMB_LEFT): TWO_HAND_TAB_PREV,
    (THUMB_RIGHT, THUMB_RIGHT): TWO_HAND_TAB_NEXT,
    (THREE_DOUBLE, THREE_DOUBLE): TWO_HAND_COPY,
    (FOUR_RIGHT, FOUR_RIGHT): TWO_HAND_PASTE,
    (PINKY_SEARCH, PINKY_SEARCH): TWO_HAND_UNDO,
    (OK_PLAY, OK_PLAY): TWO_HAND_SELECT_ALL,
    (CALL_BACK, CALL_BACK): TWO_HAND_CLOSE_TAB,
    (ROCK_ENTER, ROCK_ENTER): TWO_HAND_NEW_TAB,
}
POINTER_GESTURES = (ONE_CURSOR, PINCH_DRAG)


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def angle_deg(a, b, c):
    ba = (a[0] - b[0], a[1] - b[1])
    bc = (c[0] - b[0], c[1] - b[1])
    na, nc = math.hypot(*ba), math.hypot(*bc)
    if na < 1e-6 or nc < 1e-6:
        return 0.0
    cos_val = max(-1.0, min(1.0, (ba[0] * bc[0] + ba[1] * bc[1]) / (na * nc)))
    return math.degrees(math.acos(cos_val))


def hand_size(p):
    return max(dist(p[0], p[9]), 1e-6)


class SingleHandClassifier:
    """Joint-angle + hysteresis. Hand tilt / konjam vaLanja finger-um work aagum."""

    JOINTS = [(5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20)]

    def __init__(self):
        self.state = {}

    def reset(self):
        self.state.clear()

    def fingers(self, p, slot=0):
        st = self.state.setdefault(slot, {"f": [False] * 5, "pinch": False})
        hs = hand_size(p)
        f = st["f"]

        # thumb (hysteresis)
        d_thumb = dist(p[4], p[17]) / hs
        t_ang = angle_deg(p[2], p[3], p[4])
        if f[0]:
            f[0] = d_thumb > C.THUMB_RELEASE_RATIO and t_ang > 115.0
        else:
            f[0] = d_thumb > C.THUMB_EXT_RATIO and t_ang > 130.0

        # 4 fingers (hysteresis)
        for i, (mcp, pip, dip, tip) in enumerate(self.JOINTS, start=1):
            pa = angle_deg(p[mcp], p[pip], p[dip])
            ratio = dist(p[tip], p[0]) / max(dist(p[pip], p[0]), 1e-6)
            if f[i]:
                f[i] = pa > C.FINGER_BEND_ANGLE and ratio > 1.0
            else:
                f[i] = pa > C.FINGER_STRAIGHT_ANGLE and ratio > 1.08

        # pinch (thumb tip <-> index tip) (hysteresis)
        pr = dist(p[4], p[8]) / hs
        reach = dist(p[8], p[0]) / hs
        if st["pinch"]:
            st["pinch"] = pr < C.PINCH_OFF and reach > C.PINCH_MIN_REACH * 0.9
        else:
            st["pinch"] = pr < C.PINCH_ON and reach > C.PINCH_MIN_REACH
        return f[0], f[1], f[2], f[3], f[4], st["pinch"]

    @staticmethod
    def thumb_dir(p):
        vx, vy = p[4][0] - p[2][0], p[4][1] - p[2][1]
        n = math.hypot(vx, vy)
        if n < 1e-6:
            return None
        nx, ny = vx / n, vy / n
        if abs(ny) > abs(nx):
            if ny < -C.THUMB_DIR_THRESH:
                return "UP"
            if ny > C.THUMB_DIR_THRESH:
                return "DOWN"
        else:
            if nx < -C.THUMB_DIR_THRESH:
                return "LEFT"
            if nx > C.THUMB_DIR_THRESH:
                return "RIGHT"
        return None

    def classify_one(self, p, slot=0):
        T, I, M, R, P, pinch = self.fingers(p, slot)

        if pinch:
            if M and R and P:
                return OK_PLAY
            if not (M or R or P):
                return PINCH_DRAG
            return NONE
        if T and I and M and R and P:
            return FIVE_PAUSE
        if I and M and R and P:
            return FOUR_RIGHT
        if I and M and R and not P:
            return THREE_DOUBLE
        if I and M and not (R or P):
            return TWO_CLICK
        if I and P and not (M or R):
            return ROCK_ENTER
        if I and not (M or R or P):
            return ONE_CURSOR                     # thumb ethu irundhaalum cursor work aagum (forgiving)
        if P and not (I or M or R):
            return CALL_BACK if T else PINKY_SEARCH
        if not (I or M or R or P):
            if not T:
                return FIST_DESKTOP
            return {"UP": THUMB_UP, "DOWN": THUMB_DOWN, "LEFT": THUMB_LEFT,
                    "RIGHT": THUMB_RIGHT}.get(self.thumb_dir(p), NONE)
        return NONE


class MultiHandClassifier:
    """1-hand & 2-hand. classify() -> (gesture, active_hand_index)."""

    def __init__(self):
        self.single = SingleHandClassifier()
        self.n = 0

    def reset(self):
        self.single.reset()
        self.n = 0

    def classify(self, hands):
        if not hands:
            return NONE, 0
        if len(hands) != self.n:
            self.single.reset()
            self.n = len(hands)
        if len(hands) == 1:
            return self.single.classify_one(hands[0]["pts"], 0), 0

        g1 = self.single.classify_one(hands[0]["pts"], 0)
        g2 = self.single.classify_one(hands[1]["pts"], 1)
        if (g1, g2) in PAIRS:
            return PAIRS[(g1, g2)], 0
        if {g1, g2} == {FIVE_PAUSE, FIST_DESKTOP}:
            return TWO_HAND_ALT_TAB, 0
        # Oru kai rest (palm) -> mathe kai active
        if g1 == FIVE_PAUSE and g2 != NONE:
            return g2, 1
        if g2 == FIVE_PAUSE and g1 != NONE:
            return g1, 0
        # Pointer priority: cursor/drag kai active, mathe kai vera shape-la irundhaalum
        if g1 in POINTER_GESTURES and g2 not in POINTER_GESTURES:
            return g1, 0
        if g2 in POINTER_GESTURES and g1 not in POINTER_GESTURES:
            return g2, 1
        return NONE, 0           # confusing combo -> safe (edhuvum nadakkaadhu)


class Stabilizer:
    def __init__(self):
        self.buf = deque(maxlen=C.STABLE_FRAMES)
        self.current = NONE

    def update(self, raw):
        self.buf.append(raw)
        if len(self.buf) < self.buf.maxlen:
            return self.current
        g, count = Counter(self.buf).most_common(1)[0]
        if count / len(self.buf) >= C.STABLE_RATIO:
            self.current = g
        return self.current

    def reset(self):
        self.buf.clear()
        self.current = NONE
