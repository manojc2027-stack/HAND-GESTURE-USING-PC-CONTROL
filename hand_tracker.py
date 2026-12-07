"""MediaPipe Tasks API HandLandmarker (2 hands). Camera resolution-la process pannum (screen-ku upscale panna vendaam -> fast)."""
import os
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

import config as C

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
]


def ensure_model():
    if not os.path.exists(MODEL_PATH):
        print("Downloading hand_landmarker.task model (first time only)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)


class HandTracker:
    def __init__(self):
        ensure_model()
        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=MODEL_PATH),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=C.MAX_HANDS,
            min_hand_detection_confidence=C.DETECT_CONF,
            min_hand_presence_confidence=C.DETECT_CONF,
            min_tracking_confidence=C.TRACK_CONF,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.last_ts = 0

    def process(self, frame_bgr, t_sec):
        """Returns hands sorted left->right: [{'pts': [(x, y) camera px], 'label': str}]"""
        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        ts = int(t_sec * 1000)
        if ts <= self.last_ts:                 # VIDEO mode: timestamp strictly increasing
            ts = self.last_ts + 1
        self.last_ts = ts
        res = self.detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)
        if not res.hand_landmarks:
            return []
        hands = []
        for idx, lm in enumerate(res.hand_landmarks):
            label = "Hand"
            if res.handedness and idx < len(res.handedness):
                label = res.handedness[idx][0].category_name
            hands.append({"pts": [(p.x * w, p.y * h) for p in lm], "label": label})
        hands.sort(key=lambda item: item["pts"][0][0])
        return hands

    def close(self):
        self.detector.close()
