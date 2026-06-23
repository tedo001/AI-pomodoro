"""AI Pomodoro desktop client (Tkinter).

Implements:
  - a live clock
  - a Pomodoro timer following the classic ruleset (work -> short break,
    every Nth round -> long break)
  - an AI attention monitor (webcam face presence) measuring how much time
    the user actually spent looking at the screen
  - a keyboard activity monitor measuring how much time was spent writing
  - stats sent to the Django backend and shown live in the UI
"""
from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk

from activity_monitor import ActivityMonitor, ActivitySample
from api_client import ApiClient
from attention_monitor import AttentionMonitor, AttentionSample

PHASE_LABELS = {
    "work": "Focus",
    "short_break": "Short Break",
    "long_break": "Long Break",
}


class PomodoroApp(ttk.Frame):
    def __init__(self, master: tk.Tk):
        super().__init__(master, padding=16)
        self.master = master
        self.master.title("AI Pomodoro - Attention Monitor")
        self.master.geometry("460x560")
        self.pack(fill="both", expand=True)

        self.api = ApiClient()
        self.session_id: int | None = None

        # ruleset state
        self.work_minutes = tk.IntVar(value=25)
        self.short_break_minutes = tk.IntVar(value=5)
        self.long_break_minutes = tk.IntVar(value=15)
        self.rounds_before_long_break = tk.IntVar(value=4)

        self.phase = "work"
        self.completed_rounds = 0
        self.remaining_seconds = self.work_minutes.get() * 60
        self.timer_running = False

        # stats
        self.monitor_seconds = 0.0
        self.writing_seconds = 0.0

        self.attention_monitor: AttentionMonitor | None = None
        self.activity_monitor: ActivityMonitor | None = None

        self._build_ui()
        self._tick_clock()

    # ---------------------------------------------------------------- UI ---
    def _build_ui(self):
        self.clock_label = ttk.Label(self, font=("Helvetica", 18))
        self.clock_label.pack(pady=(0, 10))

        settings_frame = ttk.LabelFrame(self, text="Pomodoro ruleset", padding=10)
        settings_frame.pack(fill="x", pady=(0, 10))
        self._add_setting_row(settings_frame, "Work (min)", self.work_minutes, 0)
        self._add_setting_row(settings_frame, "Short break (min)", self.short_break_minutes, 1)
        self._add_setting_row(settings_frame, "Long break (min)", self.long_break_minutes, 2)
        self._add_setting_row(settings_frame, "Rounds before long break", self.rounds_before_long_break, 3)

        self.phase_label = ttk.Label(self, text="FOCUS", font=("Helvetica", 16, "bold"))
        self.phase_label.pack(pady=(8, 0))

        self.timer_label = ttk.Label(self, font=("Helvetica", 48))
        self.timer_label.pack(pady=4)
        self._refresh_timer_label()

        self.round_label = ttk.Label(self, text="Round 0")
        self.round_label.pack()

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        self.start_btn = ttk.Button(btn_frame, text="Start", command=self.start)
        self.start_btn.grid(row=0, column=0, padx=4)
        self.pause_btn = ttk.Button(btn_frame, text="Pause", command=self.pause)
        self.pause_btn.grid(row=0, column=1, padx=4)
        self.reset_btn = ttk.Button(btn_frame, text="Reset", command=self.reset)
        self.reset_btn.grid(row=0, column=2, padx=4)

        stats_frame = ttk.LabelFrame(self, text="Attention stats (this session)", padding=10)
        stats_frame.pack(fill="x", pady=(10, 0))

        self.monitor_stat_label = ttk.Label(stats_frame, text="Time monitored (screen): 0s")
        self.monitor_stat_label.pack(anchor="w")
        self.writing_stat_label = ttk.Label(stats_frame, text="Time writing (keyboard): 0s")
        self.writing_stat_label.pack(anchor="w")
        self.focus_stat_label = ttk.Label(stats_frame, text="Focus ratio: 0%")
        self.focus_stat_label.pack(anchor="w")
        self.status_label = ttk.Label(stats_frame, text="AI status: idle", foreground="gray")
        self.status_label.pack(anchor="w", pady=(4, 0))

    def _add_setting_row(self, parent, text, var, row):
        ttk.Label(parent, text=text).grid(row=row, column=0, sticky="w", pady=2)
        ttk.Spinbox(parent, from_=1, to=120, width=6, textvariable=var).grid(
            row=row, column=1, sticky="e", pady=2
        )
        parent.columnconfigure(1, weight=1)

    # ------------------------------------------------------------- clock ---
    def _tick_clock(self):
        self.clock_label.config(text=time.strftime("%A, %d %b %Y  %H:%M:%S"))
        self.master.after(1000, self._tick_clock)

    # ------------------------------------------------------------ timer ----
    def start(self):
        if self.session_id is None:
            result = self.api.create_session(
                self.work_minutes.get(),
                self.short_break_minutes.get(),
                self.long_break_minutes.get(),
                self.rounds_before_long_break.get(),
            )
            self.session_id = result["id"] if result else -1
            self._start_monitors()

        if not self.timer_running:
            self.timer_running = True
            self._countdown()

    def pause(self):
        self.timer_running = False

    def reset(self):
        self.timer_running = False
        self.phase = "work"
        self.completed_rounds = 0
        self.remaining_seconds = self.work_minutes.get() * 60
        self._refresh_timer_label()
        self._refresh_phase_label()
        self.round_label.config(text="Round 0")
        if self.session_id and self.session_id != -1:
            self.api.end_session(self.session_id)
        self.session_id = None
        self._stop_monitors()

    def _countdown(self):
        if not self.timer_running:
            return
        if self.remaining_seconds <= 0:
            self._advance_phase()
        else:
            self.remaining_seconds -= 1
            self._refresh_timer_label()
            self.master.after(1000, self._countdown)
            return
        self.master.after(1000, self._countdown)

    def _advance_phase(self):
        if self.session_id and self.session_id != -1:
            self.api.advance_phase(self.session_id)

        if self.phase == "work":
            self.completed_rounds += 1
            self.round_label.config(text=f"Round {self.completed_rounds}")
            if self.completed_rounds % self.rounds_before_long_break.get() == 0:
                self.phase = "long_break"
                self.remaining_seconds = self.long_break_minutes.get() * 60
            else:
                self.phase = "short_break"
                self.remaining_seconds = self.short_break_minutes.get() * 60
        else:
            self.phase = "work"
            self.remaining_seconds = self.work_minutes.get() * 60

        self._refresh_phase_label()

    def _refresh_timer_label(self):
        mins, secs = divmod(max(0, self.remaining_seconds), 60)
        self.timer_label.config(text=f"{mins:02d}:{secs:02d}")

    def _refresh_phase_label(self):
        self.phase_label.config(text=PHASE_LABELS[self.phase].upper())

    # --------------------------------------------------------- monitors ----
    def _start_monitors(self):
        self.monitor_seconds = 0.0
        self.writing_seconds = 0.0

        self.attention_monitor = AttentionMonitor(on_sample=self._on_attention_sample)
        self.activity_monitor = ActivityMonitor(on_sample=self._on_activity_sample)
        try:
            self.attention_monitor.start()
            self.status_label.config(text="AI status: watching webcam", foreground="green")
        except Exception as exc:  # camera may be unavailable in this environment
            self.status_label.config(text=f"AI status: camera unavailable ({exc})", foreground="red")
        self.activity_monitor.start()

    def _stop_monitors(self):
        if self.attention_monitor:
            self.attention_monitor.stop()
            self.attention_monitor = None
        if self.activity_monitor:
            self.activity_monitor.stop()
            self.activity_monitor = None
        self.status_label.config(text="AI status: idle", foreground="gray")

    def _on_attention_sample(self, sample: AttentionSample):
        if sample.focused:
            self.monitor_seconds += self.attention_monitor.sample_interval
        if self.session_id and self.session_id != -1:
            self.api.log_attention(
                self.session_id, sample.focused, sample.confidence,
                self.attention_monitor.sample_interval,
            )
        self.master.after(0, self._refresh_stats)

    def _on_activity_sample(self, sample: ActivitySample):
        if sample.typing:
            self.writing_seconds += self.activity_monitor.sample_interval
        if self.session_id and self.session_id != -1:
            self.api.log_activity(
                self.session_id, sample.typing, self.activity_monitor.sample_interval,
            )
        self.master.after(0, self._refresh_stats)

    def _refresh_stats(self):
        self.monitor_stat_label.config(text=f"Time monitored (screen): {int(self.monitor_seconds)}s")
        self.writing_stat_label.config(text=f"Time writing (keyboard): {int(self.writing_seconds)}s")
        ratio = (self.monitor_seconds / max(1.0, self.monitor_seconds + 1)) if self.monitor_seconds else 0
        elapsed = (self.work_minutes.get() * 60) - self.remaining_seconds if self.phase == "work" else 1
        ratio = self.monitor_seconds / max(1, elapsed) * 100
        self.focus_stat_label.config(text=f"Focus ratio: {min(100, ratio):.0f}%")

    def on_close(self):
        self._stop_monitors()
        if self.session_id and self.session_id != -1:
            self.api.end_session(self.session_id)
        self.master.destroy()


def main():
    root = tk.Tk()
    app = PomodoroApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
