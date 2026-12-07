"""Assistive Controller: hold-to-confirm, drag & drop, dwell click, dynamic zoom, repeat actions, NIRA hooks."""
import math

import config as C
import gestures as G
import system_actions as S

_NOOP = lambda *a, **k: None

# Hold-to-confirm one-shot: gesture -> action id (system_actions.ACTIONS)
ONE_SHOT = {
    G.TWO_CLICK: "left_click", G.THREE_DOUBLE: "double_click", G.FOUR_RIGHT: "right_click",
    G.FIST_DESKTOP: "show_desktop", G.ROCK_ENTER: "enter", G.CALL_BACK: "back",
    G.OK_PLAY: "play_pause", G.PINKY_SEARCH: "search",
    G.TWO_HAND_SCREENSHOT: "screenshot", G.TWO_HAND_TASK_VIEW: "task_view", G.TWO_HAND_ALT_TAB: "switch_app",
    G.TWO_HAND_TAB_PREV: "tab_prev", G.TWO_HAND_TAB_NEXT: "tab_next", G.TWO_HAND_COPY: "copy",
    G.TWO_HAND_PASTE: "paste", G.TWO_HAND_UNDO: "undo", G.TWO_HAND_SELECT_ALL: "select_all",
    G.TWO_HAND_CLOSE_TAB: "close_tab", G.TWO_HAND_NEW_TAB: "new_tab",
}
REPEAT = {                                   # gesture -> (action id, interval)
    G.TWO_HAND_BRIGHT_UP: ("brightness_up", C.BRIGHTNESS_REPEAT),
    G.TWO_HAND_BRIGHT_DOWN: ("brightness_down", C.BRIGHTNESS_REPEAT),
}
THUMB_MODES = {G.THUMB_UP: "scroll_up", G.THUMB_DOWN: "scroll_down",
               G.THUMB_LEFT: "volume_up", G.THUMB_RIGHT: "volume_down"}
LABELS = {
    G.ONE_CURSOR: "1 FINGER: CURSOR MOVE", G.PINCH_DRAG: "PINCH: CLICK / DRAG & DROP",
    G.FIVE_PAUSE: "OPEN PALM: SAFE PAUSE", G.TWO_HAND_PAUSE: "BOTH PALMS: SAFE PAUSE",
    G.THUMB_UP: "THUMB UP: SCROLL UP", G.THUMB_DOWN: "THUMB DOWN: SCROLL DOWN",
    G.THUMB_LEFT: "THUMB LEFT: VOLUME UP", G.THUMB_RIGHT: "THUMB RIGHT: VOLUME DOWN",
    G.TWO_HAND_ZOOM: "BOTH 1-FINGER: ZOOM MODE",
}
PAUSE_GESTURES = (G.FIVE_PAUSE, G.TWO_HAND_PAUSE)


def _lerp(v, a, b, c, d):
    t = (v - a) / (b - a)
    return c + max(0.0, min(1.0, t)) * (d - c)


class AssistiveController:
    def __init__(self, cam_w, cam_h, screen_w, screen_h):
        self.cw, self.ch = cam_w, cam_h
        self.sw, self.sh = screen_w, screen_h
        self.zx0, self.zx1 = C.BOX_X[0] * cam_w, C.BOX_X[1] * cam_w
        self.zy0, self.zy1 = C.BOX_Y[0] * cam_h, C.BOX_Y[1] * cam_h
        self.gain_x = (screen_w - 1) / (self.zx1 - self.zx0)
        self.gain_y = (screen_h - 1) / (self.zy1 - self.zy0)

        self.paused = False
        self.on_mode = _NOOP           # NIRA: mode start (cursor / scroll / volume ...)
        self.on_action = _NOOP         # NIRA: (action_id, ok)
        self.prev = None
        self.enter_t = 0.0
        self.sx = self.sy = None
        self.fired = False
        self.last_action = -10.0
        self.last_repeat = 0.0
        self.mode_said = False
        self.dragging = False
        self.pinch_mid0 = None
        self.drag_anchor = (0.0, 0.0)
        self.dwell_anchor = None
        self.dwell_t0 = 0.0
        self.dwell_armed = True
        self.zoom_ref = None
        self.last_zoom = 0.0
        self.progress = 0.0
        self.label = "READY"
        self.status = "Show 1 or 2 hands comfortably in front of camera"
        self.active_idx = 0

    # ---------------- helpers ----------------
    def _do(self, aid):
        ok, msg = S.run(aid)
        self.on_action(aid, ok)
        return ok, msg

    def _say_mode(self, mode_id):
        if not self.mode_said:
            self.mode_said = True
            self.on_mode(mode_id)

    def _set_cursor(self, x, y):
        x = max(0.0, min(self.sw - 1, x))
        y = max(0.0, min(self.sh - 1, y))
        if self.sx is None:
            self.sx, self.sy = x, y
        else:
            d = math.hypot(x - self.sx, y - self.sy)
            if d < C.DEADZONE_PX:
                return
            k = min(1.0, d / (self.sw * 0.06))
            a = C.SMOOTH_MIN + (C.SMOOTH_MAX - C.SMOOTH_MIN) * k
            self.sx += (x - self.sx) * a
            self.sy += (y - self.sy) * a
        S.move_cursor(self.sx, self.sy)

    def _zone_to_screen(self, pt):
        return (_lerp(pt[0], self.zx0, self.zx1, 0, self.sw - 1),
                _lerp(pt[1], self.zy0, self.zy1, 0, self.sh - 1))

    def _sync_cursor(self):
        self.sx, self.sy = S.cursor_pos()

    # ---------------- state ----------------
    def _enter(self, g, now):
        self.enter_t = now
        self.fired = False
        self.last_repeat = 0.0
        self.progress = 0.0
        self.zoom_ref = None
        self.pinch_mid0 = None
        self.dwell_anchor = None
        self.dwell_armed = True
        self.mode_said = False
        if g in G.POINTER_GESTURES:
            self._sync_cursor()

    def _leave(self, now):
        if self.prev == G.PINCH_DRAG:
            if self.dragging:
                S.mouse_up()
                self.on_action("dropped", True)
            elif C.PINCH_CLICK_MIN <= now - self.enter_t < C.DRAG_HOLD:
                self._do("left_click")
                self.label, self.status = "PINCH: CLICK", "Pinch click"
            self.dragging = False
        self.zoom_ref = None

    def release_all(self):
        if self.dragging:
            S.mouse_up()
            self.dragging = False

    # ---------------- main ----------------
    def handle(self, gesture, hands, idx, now):
        two = gesture in G.TWO_HAND_GESTURES
        invalid = (not hands or gesture == G.NONE or (two and len(hands) < 2)
                   or (not two and idx >= len(hands)))
        if invalid:
            if self.prev is not None:
                self._leave(now)
            self.prev = None
            self.progress = 0.0
            self.label = "NO HAND DETECTED" if not hands else "READY"
            self.status = "Waiting for a gesture"
            return
        if self.paused:
            if self.prev is not None:
                self._leave(now)
            self.prev = None
            self.progress = 0.0
            self.label, self.status = "PAUSED", "Gesture control paused"
            return

        if gesture != self.prev:
            if self.prev is not None:
                self._leave(now)
            self._enter(gesture, now)
            self.prev = gesture
        self.active_idx = idx

        elapsed = now - self.enter_t
        hold = C.HOLD_OVERRIDES.get(gesture, C.HOLD_CONFIRM_SEC)
        self.progress = min(1.0, elapsed / hold)

        if gesture in PAUSE_GESTURES:
            self.progress = 0.0
            self.label = LABELS[gesture]
            self.status = "Open palm(s) -> PC safe-a paused"
            self._say_mode("pause")
            return

        if gesture == G.ONE_CURSOR:
            self.label = LABELS[gesture]
            self.status = "Move index finger (full camera = full screen)"
            self.progress = 0.0
            tx, ty = self._zone_to_screen(hands[idx]["pts"][8])
            self._set_cursor(tx, ty)
            self._say_mode("cursor")
            if C.DWELL_CLICK:
                self._dwell(now)
            return

        if gesture == G.PINCH_DRAG:
            self._pinch(hands[idx]["pts"], elapsed)
            return

        if gesture in THUMB_MODES:
            self._thumbs(gesture, elapsed, now)
            return

        if gesture == G.TWO_HAND_ZOOM:
            self._zoom(hands, elapsed, hold, now)
            return

        if gesture in REPEAT:
            aid, interval = REPEAT[gesture]
            self.label = S.ACTIONS[aid]["label"].upper()
            if elapsed < hold:
                self.status = f"Hold steady... {int(self.progress * 100)}%"
            elif now - self.last_repeat >= interval:
                ok, msg = S.run(aid)
                self.status = msg
                self.last_repeat = now
                self._say_mode(aid)
            return

        if gesture in ONE_SHOT:
            aid = ONE_SHOT[gesture]
            self.label = S.ACTIONS[aid]["label"].upper()
            if self.fired:
                self.progress = 1.0
                self.status = "DONE (gesture maathina dhaan marubadiyum)"
            elif elapsed >= hold and now - self.last_action >= C.ACTION_COOLDOWN:
                ok, msg = self._do(aid)
                self.status = ("EXECUTED: " if ok else "FAILED: ") + msg
                self.fired = True
                self.last_action = now
                self.progress = 1.0
            else:
                self.status = f"Hold steady to confirm... {int(self.progress * 100)}%"

    # ---------------- behaviours ----------------
    def _dwell(self, now):
        pos = (self.sx, self.sy)
        if self.dwell_anchor is None or math.hypot(pos[0] - self.dwell_anchor[0], pos[1] - self.dwell_anchor[1]) > C.DWELL_RADIUS:
            self.dwell_anchor, self.dwell_t0, self.dwell_armed = pos, now, True
            self.progress = 0.0
            return
        if self.dwell_armed:
            self.progress = min(1.0, (now - self.dwell_t0) / C.DWELL_TIME)
            self.status = f"Dwell click... {int(self.progress * 100)}%"
            if self.progress >= 1.0:
                self._do("left_click")
                self.dwell_armed = False

    def _pinch(self, p, elapsed):
        mid = ((p[4][0] + p[8][0]) / 2, (p[4][1] + p[8][1]) / 2)
        if self.pinch_mid0 is None:
            self.pinch_mid0 = mid
            self.drag_anchor = (self.sx, self.sy)
        self.label = LABELS[G.PINCH_DRAG]
        if not self.dragging and elapsed >= C.DRAG_HOLD:
            S.mouse_down()
            self.dragging = True
            self._say_mode("drag")
        if self.dragging:
            self.progress = 1.0
            self.status = "DRAGGING... release pinch = drop"
            self._set_cursor(self.drag_anchor[0] + (mid[0] - self.pinch_mid0[0]) * self.gain_x,
                             self.drag_anchor[1] + (mid[1] - self.pinch_mid0[1]) * self.gain_y)
        else:
            self.progress = min(1.0, elapsed / C.DRAG_HOLD)
            self.status = "Quick release = click | hold = drag"

    def _thumbs(self, g, elapsed, now):
        self.label = LABELS[g]
        self.progress = min(1.0, elapsed / C.CONTINUOUS_DELAY)
        if elapsed < C.CONTINUOUS_DELAY:
            self.status = "Hold steady..."
            return
        self._say_mode(THUMB_MODES[g])
        if g in (G.THUMB_UP, G.THUMB_DOWN):
            if now - self.last_repeat >= C.SCROLL_INTERVAL:
                amount = C.SCROLL_AMOUNT
                if C.SCROLL_RAMP:
                    amount *= 1.0 + min(elapsed - C.CONTINUOUS_DELAY, 2.0) / 2.0
                S.scroll(amount if g == G.THUMB_UP else -amount)
                self.last_repeat = now
                self.status = "Scrolling " + ("Up..." if g == G.THUMB_UP else "Down...")
        elif now - self.last_repeat >= C.VOLUME_INTERVAL:
            S.volume(g == G.THUMB_LEFT)
            self.last_repeat = now
            self.status = "Volume " + ("Up..." if g == G.THUMB_LEFT else "Down...")

    def _zoom(self, hands, elapsed, hold, now):
        self.label = LABELS[G.TWO_HAND_ZOOM]
        if elapsed < hold:
            self.status = f"Hold steady to start zoom... {int(self.progress * 100)}%"
            return
        a, b = hands[0]["pts"][8], hands[1]["pts"][8]
        d = math.hypot(a[0] - b[0], a[1] - b[1]) / self.cw
        if self.zoom_ref is None:
            self.zoom_ref = d
            self._say_mode("zoom")
        self.status = "Spread fingers = zoom IN | bring close = zoom OUT"
        diff = d - self.zoom_ref
        if abs(diff) > C.ZOOM_STEP_FRAC and now - self.last_zoom >= C.ZOOM_MIN_INTERVAL:
            S.zoom_step(1 if diff > 0 else -1)
            self.zoom_ref = d
            self.last_zoom = now
            self.status = "ZOOM IN" if diff > 0 else "ZOOM OUT"
