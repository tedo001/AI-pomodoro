"""AI attention monitor: uses the webcam + OpenCV face detection to decide
whether the user is currently looking at the screen.

This is intentionally lightweight (Haar cascade face detection) so it runs on
any machine without extra model downloads, but it's structured so a heavier
model (e.g. a gaze/landmark net) can be dropped in behind the same interface.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

import cv2


@dataclass
class AttentionSample:
    focused: bool
    confidence: float
    timestamp: float


class AttentionMonitor:
    """Background thread that samples the webcam and reports focus state."""

    def __init__(
        self,
        on_sample: Callable[[AttentionSample], None],
        camera_index: int = 0,
        sample_interval: float = 1.0,
        lost_focus_grace: float = 2.0,
    ):
        self.on_sample = on_sample
        self.camera_index = camera_index
        self.sample_interval = sample_interval
        self.lost_focus_grace = lost_focus_grace

        self._face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self._capture: Optional[cv2.VideoCapture] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._last_face_seen: float = 0.0

        self.last_frame = None  # last raw frame, for UI preview
        self.is_running = False

    def start(self):
        if self.is_running:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self.is_running = True

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)
        if self._capture is not None:
            self._capture.release()
            self._capture = None
        self.is_running = False

    def _run(self):
        self._capture = cv2.VideoCapture(self.camera_index)
        while not self._stop_event.is_set():
            start = time.monotonic()
            focused, confidence = self._sample_once()
            self.on_sample(AttentionSample(focused, confidence, time.time()))
            elapsed = time.monotonic() - start
            time.sleep(max(0.0, self.sample_interval - elapsed))

    def _sample_once(self) -> tuple[bool, float]:
        if self._capture is None or not self._capture.isOpened():
            return False, 0.0

        ok, frame = self._capture.read()
        if not ok:
            return False, 0.0

        self.last_frame = frame
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self._face_cascade.detectMultiScale(
            gray, scaleFactor=1.2, minNeighbors=5, minSize=(60, 60)
        )

        now = time.time()
        if len(faces) > 0:
            self._last_face_seen = now
            # crude confidence proxy: larger detected face => closer/more attentive
            largest = max(w * h for (_, _, w, h) in faces)
            confidence = min(1.0, largest / (frame.shape[0] * frame.shape[1] * 0.15))
            return True, round(confidence, 2)

        # short grace period so a brief glance away doesn't register as "unfocused"
        if now - self._last_face_seen <= self.lost_focus_grace:
            return True, 0.3

        return False, 0.0
