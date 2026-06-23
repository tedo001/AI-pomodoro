# AI Pomodoro

An attention-aware Pomodoro study tool:

- **`pomodoro_project/`** — Django backend. Stores Pomodoro sessions and
  exposes a REST API (`/api/sessions/`, `/api/attention-pings/`,
  `/api/activity-pings/`) plus a dashboard (`/`) showing, per session: total
  duration, **time the screen was monitored** (face detected by the AI
  attention monitor), **time spent writing** (keyboard activity), and the
  resulting focus ratio.
- **`desktop_app/`** — Tkinter desktop client used to actually run a
  Pomodoro session and test the AI attention monitor on your machine. It
  shows a live clock, a Pomodoro timer following the standard ruleset (work
  → short break, every Nth round → long break), and live attention/writing
  stats. It pushes activity to the Django backend over HTTP (and keeps
  working offline if the backend isn't reachable).

## Pomodoro ruleset

Configurable in the desktop app, defaults to the classic schedule:

- Work: 25 minutes
- Short break: 5 minutes
- Long break: 15 minutes, taken after every 4th work round

## How attention is measured

- **Time monitored**: the webcam is sampled (~1x/sec) and a face-detection
  model (OpenCV Haar cascade) reports whether the user is in front of the
  screen. A short grace period avoids false negatives for brief glances away.
- **Time writing**: a global keyboard listener (`pynput`) reports whether
  keys were pressed recently. Counted only while a session is running.

## Running the backend

```bash
pip install -r requirements.txt
cd pomodoro_project
python manage.py migrate
python manage.py runserver
```

Dashboard: http://127.0.0.1:8000/
API: http://127.0.0.1:8000/api/

## Running the desktop app

```bash
pip install -r requirements.txt
cd desktop_app
python app.py
```

Requires a display, a webcam, and (on Linux) X11 access for the global
keyboard listener. Set `ApiClient(base_url=...)` in `desktop_app/api_client.py`
if the backend runs elsewhere.
