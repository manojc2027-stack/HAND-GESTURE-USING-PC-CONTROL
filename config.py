"""NIRA Assistant - ellaa settings inga. (Dashboard-la irundhu Voice / Language settings maathalam -> settings.json)"""

# ---------------- Camera (background-la mattum; screen-la theriyaadhu) ----------------
CAM_INDEX = 0            # 0 = default webcam, external cam na 1
CAM_W, CAM_H = 1280, 720
CAM_FPS = 60
CAM_FOURCC = "MJPG"
MIRROR = True

# ---------------- Dashboard (native desktop window - localhost / browser illa) ----------------
DASHBOARD_ENABLED = True
OPEN_DASHBOARD = True            # start-la dashboard window open aagum
DASHBOARD_TITLE = "NIRA"
DASHBOARD_SIZE = (1380, 880)     # width, height
DASHBOARD_MIN_SIZE = (980, 640)

# ---------------- NIRA assistant (3D girl + voice) ----------------
NIRA_LANG = "tanglish"           # "tanglish" | "en" | "ta"   (dashboard-la maathalam)
NIRA_CHATTY = "full"             # "full" = modes+actions pesum | "actions" = action mattum | "off" = pesaadhu (subtitle mattum)
SPEAK_FEEDBACK = True            # dashboard close pannina pyttsx3 fallback voice

SETTINGS_FILE = "settings.json"

# ====================== GESTURE (camera) SETTINGS ======================
MAX_HANDS = 2
DETECT_CONF = 0.60
TRACK_CONF = 0.60

SMOOTH_LANDMARKS = True
ONEEURO_MIN_CUTOFF = 1.4
ONEEURO_BETA = 0.015

STABLE_FRAMES = 5
STABLE_RATIO = 0.70
HOLD_CONFIRM_SEC = 0.60
ACTION_COOLDOWN = 0.35
HOLD_OVERRIDES = {
    "1H_DESKTOP": 0.90,
    "2H_BOTH_FISTS_SCREENSHOT": 0.80,
    "2H_CLOSE_TAB": 1.00,
    "2H_UNDO": 0.70,
}

FINGER_STRAIGHT_ANGLE = 138.0
FINGER_BEND_ANGLE = 120.0
THUMB_EXT_RATIO = 0.85
THUMB_RELEASE_RATIO = 0.75
THUMB_DIR_THRESH = 0.62
PINCH_ON = 0.30
PINCH_OFF = 0.45
PINCH_MIN_REACH = 1.20

# Cursor: FULL camera zone = full screen
BOX_X = (0.04, 0.96)
BOX_Y = (0.04, 0.96)
SMOOTH_MIN = 0.09
SMOOTH_MAX = 0.70
DEADZONE_PX = 4

DWELL_CLICK = False
DWELL_TIME = 1.2
DWELL_RADIUS = 28

DRAG_HOLD = 0.45
PINCH_CLICK_MIN = 0.10

SCROLL_AMOUNT = 90
SCROLL_INTERVAL = 0.05
SCROLL_RAMP = True
CONTINUOUS_DELAY = 0.35
VOLUME_INTERVAL = 0.22
VOLUME_PRESSES = 2
BRIGHTNESS_STEP = 10
BRIGHTNESS_REPEAT = 0.50
ZOOM_STEP_FRAC = 0.045
ZOOM_MIN_INTERVAL = 0.08
ZOOM_SCROLL = 120

LATENCY_LOG_SEC = 10
