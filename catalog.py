"""Dashboard-ku gesture / action catalogs (icon spec: frontend hand-icon generator-ku)."""
import gestures as G
import system_actions as S

# fingers string = T I M R P (1 = up). extras: pinch, thumb(up/down/left/right), mirror
def _h(f, **kw):
    d = {"f": f}
    d.update(kw)
    return d


GESTURES = [
    # id, title, hands, icons, description, action/mode id, hold
    (G.ONE_CURSOR, "1 Finger", [_h("01000")], "Cursor move (full camera zone = full screen)", "cursor", "live"),
    (G.PINCH_DRAG, "Pinch", [_h("01000", pinch=True)], "Quick = click | hold = drag & drop", "drag", "live"),
    (G.TWO_CLICK, "2 Fingers", [_h("01100")], "Left click", "left_click", "hold"),
    (G.THREE_DOUBLE, "3 Fingers", [_h("01110")], "Double click", "double_click", "hold"),
    (G.FOUR_RIGHT, "4 Fingers", [_h("01111")], "Right click", "right_click", "hold"),
    (G.FIVE_PAUSE, "Open Palm", [_h("11111")], "Safe pause (rest)", "pause", "live"),
    (G.FIST_DESKTOP, "Fist", [_h("00000")], "Show desktop", "show_desktop", "hold"),
    (G.THUMB_UP, "Thumb Up", [_h("10000", thumb="up")], "Scroll up (hold = faster)", "scroll_up", "live"),
    (G.THUMB_DOWN, "Thumb Down", [_h("10000", thumb="down")], "Scroll down", "scroll_down", "live"),
    (G.THUMB_LEFT, "Thumb Left", [_h("10000", thumb="left")], "Volume up", "volume_up", "live"),
    (G.THUMB_RIGHT, "Thumb Right", [_h("10000", thumb="right")], "Volume down", "volume_down", "live"),
    (G.ROCK_ENTER, "Index + Pinky", [_h("01001")], "Enter", "enter", "hold"),
    (G.CALL_BACK, "Thumb + Pinky", [_h("10001")], "Go back", "back", "hold"),
    (G.OK_PLAY, "OK Sign", [_h("01111", pinch=True)], "Play / Pause", "play_pause", "hold"),
    (G.PINKY_SEARCH, "Pinky", [_h("00001")], "Windows search", "search", "hold"),
    (G.TWO_HAND_PAUSE, "Both Palms", [_h("11111"), _h("11111")], "Safe pause", "pause", "live"),
    (G.TWO_HAND_SCREENSHOT, "Both Fists", [_h("00000"), _h("00000")], "Screenshot", "screenshot", "hold"),
    (G.TWO_HAND_TASK_VIEW, "Both V-Sign", [_h("01100"), _h("01100")], "Task view", "task_view", "hold"),
    (G.TWO_HAND_ZOOM, "Both 1-Finger", [_h("01000"), _h("01000")], "Zoom: spread = in, close = out", "zoom", "live"),
    (G.TWO_HAND_BRIGHT_UP, "Both Thumbs Up", [_h("10000", thumb="up"), _h("10000", thumb="up")], "Brightness +", "brightness_up", "repeat"),
    (G.TWO_HAND_BRIGHT_DOWN, "Both Thumbs Down", [_h("10000", thumb="down"), _h("10000", thumb="down")], "Brightness -", "brightness_down", "repeat"),
    (G.TWO_HAND_ALT_TAB, "Palm + Fist", [_h("11111"), _h("00000")], "Switch app (Alt+Tab)", "switch_app", "hold"),
    (G.TWO_HAND_TAB_PREV, "Both Thumbs Left", [_h("10000", thumb="left"), _h("10000", thumb="left")], "Previous tab", "tab_prev", "hold"),
    (G.TWO_HAND_TAB_NEXT, "Both Thumbs Right", [_h("10000", thumb="right"), _h("10000", thumb="right")], "Next tab", "tab_next", "hold"),
    (G.TWO_HAND_COPY, "Both 3-Finger", [_h("01110"), _h("01110")], "Copy", "copy", "hold"),
    (G.TWO_HAND_PASTE, "Both 4-Finger", [_h("01111"), _h("01111")], "Paste", "paste", "hold"),
    (G.TWO_HAND_UNDO, "Both Pinky", [_h("00001"), _h("00001")], "Undo", "undo", "hold"),
    (G.TWO_HAND_SELECT_ALL, "Both OK Signs", [_h("01111", pinch=True), _h("01111", pinch=True)], "Select all", "select_all", "hold"),
    (G.TWO_HAND_CLOSE_TAB, "Both Call Signs", [_h("10001"), _h("10001")], "Close tab", "close_tab", "hold"),
    (G.TWO_HAND_NEW_TAB, "Both Rock Signs", [_h("01001"), _h("01001")], "New tab", "new_tab", "hold"),
]

def gesture_catalog():
    return [{"id": g, "title": t, "hands": len(icons), "icons": icons, "desc": d, "action": a, "type": ty}
            for g, t, icons, d, a, ty in GESTURES]


def full_catalog():
    return {"gestures": gesture_catalog(), "actions": S.catalog()}
