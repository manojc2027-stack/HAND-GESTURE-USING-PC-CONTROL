"""PC actions registry (action id -> function). Gesture pipeline idhai use pannum."""
import queue
import subprocess
import sys
import threading
import webbrowser

import pyautogui

import config as C

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0
IS_WIN = sys.platform.startswith("win")
if IS_WIN:
    import ctypes
    _user32 = ctypes.windll.user32

# ---------------- low-level helpers ----------------
def move_cursor(x, y):
    if IS_WIN:
        _user32.SetCursorPos(int(x), int(y))
    else:
        pyautogui.moveTo(int(x), int(y), _pause=False)


def cursor_pos():
    p = pyautogui.position()
    return float(p[0]), float(p[1])


def mouse_down():
    pyautogui.mouseDown()


def mouse_up():
    pyautogui.mouseUp()


def scroll(amount):
    pyautogui.scroll(int(amount))


def volume(up):
    for _ in range(C.VOLUME_PRESSES):
        pyautogui.press("volumeup" if up else "volumedown")


def zoom_step(direction):
    pyautogui.keyDown("ctrl")
    pyautogui.scroll(C.ZOOM_SCROLL if direction > 0 else -C.ZOOM_SCROLL)
    pyautogui.keyUp("ctrl")


# ---------------- brightness (background thread) ----------------
_sbc_ok = True
_bright = {"val": None, "busy": False}


def _change_brightness(delta):
    global _sbc_ok
    if not _sbc_ok:
        return "Brightness not supported"

    def work():
        global _sbc_ok
        try:
            import screen_brightness_control as sbc
            if _bright["val"] is None:
                cur = sbc.get_brightness(display=0)
                _bright["val"] = int(cur[0] if isinstance(cur, list) else cur)
            _bright["val"] = max(0, min(100, _bright["val"] + delta))
            sbc.set_brightness(_bright["val"], display=0)
        except Exception:
            _sbc_ok = False
        finally:
            _bright["busy"] = False

    if not _bright["busy"]:
        _bright["busy"] = True
        threading.Thread(target=work, daemon=True).start()
    v = _bright["val"]
    return "Brightness " + ("+" if delta > 0 else "-") + (f" ({v}%)" if v is not None else "")


# ---------------- registry ----------------
ACTIONS = {}      # id -> {"label", "group", "fn", "assignable"}
_handlers = {}    # supervisor-oda callbacks (toggle_pause ...)


def register(aid, label, group, fn, assignable=True):
    ACTIONS[aid] = {"label": label, "group": group, "fn": fn, "assignable": assignable}


def set_handler(name, fn):
    _handlers[name] = fn


def _hot(*keys):
    return lambda: pyautogui.hotkey(*keys)


def _press(k):
    return lambda: pyautogui.press(k)


def _url(url):
    return lambda: webbrowser.open(url)


def _start_exe(exe):
    def run():
        if IS_WIN:
            subprocess.Popen([exe], shell=False)
        else:
            raise RuntimeError(exe + " Windows-la mattum")
    return run


def _open_settings():
    if IS_WIN:
        import os
        os.startfile("ms-settings:")
    else:
        raise RuntimeError("Windows-la mattum")


def _lock():
    if IS_WIN:
        _user32.LockWorkStation()
    else:
        raise RuntimeError("Windows-la mattum")


def _toggle_pause():
    fn = _handlers.get("toggle_pause")
    if fn:
        fn()


# mouse
register("left_click", "Left Click", "mouse", pyautogui.click)
register("double_click", "Double Click", "mouse", pyautogui.doubleClick)
register("right_click", "Right Click", "mouse", pyautogui.rightClick)
# keyboard / window
register("enter", "Enter", "keyboard", _press("enter"))
register("back", "Go Back", "keyboard", _hot("alt", "left"))
register("copy", "Copy", "keyboard", _hot("ctrl", "c"))
register("paste", "Paste", "keyboard", _hot("ctrl", "v"))
register("undo", "Undo", "keyboard", _hot("ctrl", "z"))
register("select_all", "Select All", "keyboard", _hot("ctrl", "a"))
register("new_tab", "New Tab", "keyboard", _hot("ctrl", "t"))
register("close_tab", "Close Tab", "keyboard", _hot("ctrl", "w"))
register("tab_next", "Next Tab", "keyboard", _hot("ctrl", "tab"))
register("tab_prev", "Previous Tab", "keyboard", _hot("ctrl", "shift", "tab"))
register("search", "Windows Search", "window", _hot("win", "s"))
register("switch_app", "Switch App", "window", _hot("alt", "tab"))
register("task_view", "Task View", "window", _hot("win", "tab"))
register("show_desktop", "Show Desktop", "window", _hot("win", "d"))
register("screenshot", "Screenshot", "window", _hot("win", "printscreen"))
# media / display
register("play_pause", "Play / Pause", "media", _press("playpause"))
register("mute", "Mute", "media", _press("volumemute"))
register("volume_up", "Volume Up", "media", lambda: volume(True))
register("volume_down", "Volume Down", "media", lambda: volume(False))
register("brightness_up", "Brightness Up", "media", lambda: _change_brightness(C.BRIGHTNESS_STEP))
register("brightness_down", "Brightness Down", "media", lambda: _change_brightness(-C.BRIGHTNESS_STEP))
# web
register("open_youtube", "Open YouTube", "web", _url("https://www.youtube.com"))
register("open_google", "Open Google", "web", _url("https://www.google.com"))
register("open_gmail", "Open Gmail", "web", _url("https://mail.google.com"))
register("open_whatsapp", "Open WhatsApp Web", "web", _url("https://web.whatsapp.com"))
# apps / system
register("open_notepad", "Open Notepad", "apps", _start_exe("notepad.exe"))
register("open_calculator", "Open Calculator", "apps", _start_exe("calc.exe"))
register("open_explorer", "Open File Explorer", "apps", _hot("win", "e"))
register("open_settings", "Open Settings", "apps", _open_settings)
register("lock_screen", "Lock Screen", "system", _lock)
register("toggle_pause", "Pause / Resume Gestures", "system", _toggle_pause)


def run(aid):
    """Action run pannum. Return (ok, label_or_error)."""
    a = ACTIONS.get(aid)
    if not a:
        return False, "Unknown action: " + str(aid)
    try:
        res = a["fn"]()
        return True, res if isinstance(res, str) and res else a["label"]
    except Exception as e:
        return False, f"{a['label']} failed: {e}"


def catalog():
    return [{"id": k, "label": v["label"], "group": v["group"], "assignable": v["assignable"]}
            for k, v in ACTIONS.items()]


# ---------------- local voice fallback (dashboard close aanaa) ----------------
class _Speaker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.q = queue.Queue(maxsize=2)
        self.start()

    def run(self):
        try:
            import pyttsx3
            eng = pyttsx3.init()
            eng.setProperty("rate", 165)
        except Exception:
            return
        while True:
            text = self.q.get()
            try:
                eng.say(text)
                eng.runAndWait()
            except Exception:
                pass


_speaker = None


def speak_local(text):
    global _speaker
    if not C.SPEAK_FEEDBACK:
        return
    if _speaker is None:
        _speaker = _Speaker()
    try:
        _speaker.q.put_nowait(text)
    except queue.Full:
        pass
