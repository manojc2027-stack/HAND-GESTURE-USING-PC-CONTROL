# NIRA — Assistive PC Control (Gesture + 3D Assistant Dashboard)

Camera **background-la mattum** run aagum (screen-la theriyaadhu). Dashboard = **native desktop window** (localhost illa, browser illa) — adhula 3D NIRA girl pesuvaa.
Libraries: opencv, mediapipe (Tasks API), numpy, pyautogui, screen-brightness-control, pyttsx3, **pywebview** (dashboard window-ku).
**Sound control (clap / whistle / microphone) full-a remove pannitten** — ippo gesture mattum.

## Run (Windows 11)
    pip install -r requirements.txt
    python main.py            # camera(bg) + dashboard window
    run_background.bat        # console illaama background  |  stop.bat / Ctrl+Shift+Q = stop
Dashboard ippo oru normal Windows app window (Edge WebView2 use pannum — Windows 11-la already irukkum; illana
https://developer.microsoft.com/microsoft-edge/webview2/ -la install pannunga). **HTTP server / localhost / port edhuvum open aagaadhu** — Python-um window-um direct-a pesikkum.
Window-oda X button podhaa NIRA background-la run aagitte irukkum (window hide aagum). Thirumba open panna `Ctrl+Shift+D`. Full-a stop panna `Ctrl+Shift+Q` or Dashboard-la power button.
Options: `--no-open` (window hidden-a start) `--no-gesture` `--no-dashboard`

## Dashboard (full colour)
- **Dashboard**: 3D NIRA + live gesture + last action + FPS/latency/camera/actions + activity timeline
- **Gestures**: ellaa gestures-um colour icons-oda, hold pannina progress bar
- **Settings**: NIRA language (Tanglish / English / தமிழ்), pesura alavu, voice select, gesture on/off, pause

## NIRA (3D girl)
Gesture action nadandha NIRA pesuvaa — e.g. thumb up -> "Mouse scroll aaguthu, mela."
Language: Tanglish / English / தமிழ் (Settings). Pesura alavu: Everything / Actions only / Silent.
Voice window-oda (Edge) voices use pannum — **Edge "Natural" voices** nalla irukkum (Settings -> Voice-la select pannalam). Voice block aanaa "Click to enable NIRA's voice" varum, oru click podhum.

## Gestures (camera, background)
1-hand: 1 finger cursor | pinch click / drag&drop | 2F click | 3F double | 4F right click | palm pause | fist desktop | thumbs scroll/volume | I+Pinky enter | thumb+pinky back | OK play/pause | pinky search
2-hands: fists screenshot | V+V task view | 1F+1F zoom | thumbs up/down brightness | palm+fist alt-tab | thumbs L/R tabs | 3F+3F copy | 4F+4F paste | pinky+pinky undo | OK+OK select all | call+call close tab | rock+rock new tab

## Global keys
Ctrl+Shift+Q quit | Ctrl+Shift+P pause gestures | Ctrl+Shift+D dashboard

## Tips
- Camera: `config.py` -> `CAM_INDEX`. Latency log: nira.log / console-la "[latency] ..."
- Window size: `config.py` -> `DASHBOARD_SIZE`
- pywebview illana / WebView2 illana NIRA dashboard illaama gesture-oda run aagum (console-la message varum).
- Pazhaya `settings.json`-la sound keys irundhaalum problem illa (ignore aagum).

## Tests (camera / browser / pywebview illaama)
    python test_gestures.py   python test_dashboard.py
