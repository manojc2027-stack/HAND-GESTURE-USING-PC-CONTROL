"""settings.json persistence (dashboard-la maathina settings save aagum)."""
import json
import os
import threading

import config as C

LANGS = ("tanglish", "en", "ta")
CHATTY = ("full", "actions", "off")


class Settings:
    def __init__(self, path=None):
        base = os.path.dirname(os.path.abspath(__file__))
        self.path = path or os.path.join(base, C.SETTINGS_FILE)
        self.lock = threading.RLock()
        self.d = {"lang": C.NIRA_LANG, "chatty": C.NIRA_CHATTY, "gesture_enabled": True, "voice": ""}
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except Exception:
            return
        with self.lock:
            for k, v in saved.items():
                if k in self.d:               # pazhaya sound keys (sound_map, sensitivity...) ignore aagum
                    self.set(k, v, save=False)

    def save(self):
        try:
            with self.lock, open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.d, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print("settings save failed:", e)

    def get(self, k):
        with self.lock:
            return self.d[k]

    def set(self, k, v, save=True):
        """Validate pannitu set. Return True/False."""
        with self.lock:
            if k == "lang" and v in LANGS:
                self.d[k] = v
            elif k == "chatty" and v in CHATTY:
                self.d[k] = v
            elif k == "gesture_enabled":
                self.d[k] = bool(v)
            elif k == "voice" and isinstance(v, str):
                self.d[k] = v[:120]
            else:
                return False
        if save:
            self.save()
        return True

    def snapshot(self):
        with self.lock:
            return json.loads(json.dumps(self.d))
