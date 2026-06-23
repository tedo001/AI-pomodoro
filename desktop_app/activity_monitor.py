"""Keyboard activity monitor: detects whether the user is actively typing
(writing) versus idle, to measure time spent writing during a session.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

from pynput import keyboard


@dataclass
class ActivitySample:
    typing: bool
    timestamp: float


class ActivityMonitor:
    """Background thread reporting typing/idle state on a fixed interval."""

    def __init__(
        self,
        on_sample: Callable[[ActivitySample], None],
        sample_interval: float = 1.0,
        idle_after: float = 2.0,
    ):
        self.on_sample = on_sample
        self.sample_interval = sample_interval
        self.idle_after = idle_after

        self._listener: Optional[keyboard.Listener] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._last_keypress: float = 0.0
        self.is_running = False

    def _on_key(self, _key):
        self._last_keypress = time.monotonic()

    def start(self):
        if self.is_running:
            return
        self._stop_event.clear()
        self._listener = keyboard.Listener(on_press=self._on_key)
        self._listener.start()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self.is_running = True

    def stop(self):
        self._stop_event.set()
        if self._listener:
            self._listener.stop()
            self._listener = None
        if self._thread:
            self._thread.join(timeout=2)
        self.is_running = False

    def _run(self):
        while not self._stop_event.is_set():
            typing = (time.monotonic() - self._last_keypress) <= self.idle_after
            self.on_sample(ActivitySample(typing, time.time()))
            time.sleep(self.sample_interval)
