"""NIRA = assistant personality. Ethai epdi pesanum nu mudivu pannum (language, chatty level, cooldown), dashboard-ku 'speak' event anuppum."""
import threading
import time

import phrases
import system_actions as S

MODE_COOLDOWN = 8.0
ACTION_COOLDOWN = 0.4


class Nira:
    def __init__(self, bus, state, settings):
        self.bus, self.state, self.settings = bus, state, settings
        self.seq = 0
        self.cool = {}
        self.lock = threading.Lock()

    def _gate(self, kind):
        chatty = self.settings.get("chatty")
        if kind == "mode":
            return chatty == "full"          # mode chatter 'full' level-la mattum
        return True                           # action/system: subtitle eppovum; voice 'speak' flag-la

    def say(self, key, emotion=None, cooldown=None, **fmt):
        kind = key.split(".")[0]
        if not self._gate(kind):
            return None
        lang = self.settings.get("lang")
        text = phrases.phrase(lang, key, **fmt)
        if not text:
            return None
        now = time.time()
        cd = cooldown if cooldown is not None else (MODE_COOLDOWN if kind == "mode" else ACTION_COOLDOWN)
        with self.lock:
            if now - self.cool.get(key, -100) < cd:
                return None
            self.cool[key] = now
            self.seq += 1
            sid = self.seq
        chatty = self.settings.get("chatty")
        speak = chatty == "full" or (chatty == "actions" and kind in ("action", "system"))
        if emotion is None:
            emotion = {"mode": "neutral", "action": "happy", "system": "happy"}.get(kind, "neutral")
        payload = {"id": sid, "key": key, "text": text, "lang": lang, "bcp47": phrases.LANG_BCP47.get(lang, "en-IN"),
                   "emotion": emotion, "speak": speak, "voice": self.settings.get("voice")}
        self.bus.emit("speak", payload)
        self.state.set("nira_text", text)
        if speak and self.bus.clients() == 0:     # dashboard close aanaa local voice
            S.speak_local(text)
        return payload

    # ---- helpers used by the gesture pipeline ----
    def event_mode(self, mode_id):
        return self.say("mode." + mode_id)

    def event_action(self, action_id, ok=True):
        if not ok:
            return self.say("action.failed", emotion="sad")
        key = "action." + action_id
        if phrases.phrase("en", key) is None:
            meta = S.ACTIONS.get(action_id, {})
            return self.say("action.custom", label=meta.get("label", action_id).replace("Open ", ""))
        return self.say(key)

    def event_system(self, name, **fmt):
        emotion = "sad" if name.endswith("missing") else None
        return self.say("system." + name, emotion=emotion, cooldown=1.0, **fmt)
