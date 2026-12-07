"""Windows: timer resolution 1ms + process priority (latency kammi)."""
import sys


def boost():
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        from ctypes import wintypes
        ctypes.windll.winmm.timeBeginPeriod(1)
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = wintypes.HANDLE
        k.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x00008000)    # ABOVE_NORMAL
    except Exception:
        pass
