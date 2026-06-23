"""Thin client for the Django tracking backend.

Falls back to silently no-op-ing if the server is unreachable, so the
desktop app keeps working offline (stats just won't be persisted).
"""
from __future__ import annotations

import requests

DEFAULT_BASE_URL = "http://127.0.0.1:8000/api"


class ApiClient:
    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 1.5):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict):
        try:
            resp = requests.post(f"{self.base_url}/{path}/", json=payload, timeout=self.timeout)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            return None

    def _request(self, method: str, path: str, payload: dict | None = None):
        try:
            resp = requests.request(
                method, f"{self.base_url}/{path}/", json=payload, timeout=self.timeout
            )
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            return None

    def create_session(self, work_minutes: int, short_break_minutes: int,
                        long_break_minutes: int, rounds_before_long_break: int,
                        label: str = ""):
        return self._post("sessions", {
            "label": label,
            "work_minutes": work_minutes,
            "short_break_minutes": short_break_minutes,
            "long_break_minutes": long_break_minutes,
            "rounds_before_long_break": rounds_before_long_break,
        })

    def end_session(self, session_id: int):
        return self._request("POST", f"sessions/{session_id}/end")

    def advance_phase(self, session_id: int):
        return self._request("POST", f"sessions/{session_id}/advance_phase")

    def log_attention(self, session_id: int, focused: bool, confidence: float, interval_seconds: float):
        return self._post("attention-pings", {
            "session": session_id,
            "focused": focused,
            "confidence": confidence,
            "interval_seconds": interval_seconds,
        })

    def log_activity(self, session_id: int, typing: bool, interval_seconds: float):
        return self._post("activity-pings", {
            "session": session_id,
            "kind": "typing" if typing else "idle",
            "interval_seconds": interval_seconds,
        })
