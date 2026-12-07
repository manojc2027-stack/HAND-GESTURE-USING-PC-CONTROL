"""Windows global hotkeys (focus venaam): Ctrl+Shift+Q = quit | Ctrl+Shift+P = pause/resume gestures | Ctrl+Shift+D = dashboard open"""
import sys

IS_WIN = sys.platform.startswith("win")
if IS_WIN:
    import ctypes
    _u = ctypes.windll.user32
    _u.GetAsyncKeyState.argtypes = [ctypes.c_int]


class GlobalKeys:
    COMBOS = {0x51: "quit", 0x50: "pause", 0x44: "dashboard"}

    def __init__(self):
        self.prev = set()

    def poll(self):
        if not IS_WIN:
            return None
        down = lambda vk: _u.GetAsyncKeyState(vk) & 0x8000
        if not (down(0x11) and down(0x10)):
            self.prev.clear()
            return None
        out = None
        for vk, name in self.COMBOS.items():
            if down(vk):
                if vk not in self.prev:
                    out = name
                self.prev.add(vk)
            else:
                self.prev.discard(vk)
        return out
