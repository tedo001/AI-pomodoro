from django.db import models
from django.utils import timezone


class PomodoroSession(models.Model):
    """One Pomodoro run: a sequence of work/break cycles."""

    WORK = "work"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"
    PHASE_CHOICES = [
        (WORK, "Work"),
        (SHORT_BREAK, "Short break"),
        (LONG_BREAK, "Long break"),
    ]

    label = models.CharField(max_length=120, blank=True, default="")
    work_minutes = models.PositiveIntegerField(default=25)
    short_break_minutes = models.PositiveIntegerField(default=5)
    long_break_minutes = models.PositiveIntegerField(default=15)
    rounds_before_long_break = models.PositiveIntegerField(default=4)

    current_phase = models.CharField(max_length=20, choices=PHASE_CHOICES, default=WORK)
    completed_rounds = models.PositiveIntegerField(default=0)

    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Session {self.id} ({self.started_at:%Y-%m-%d %H:%M})"

    @property
    def duration_seconds(self):
        end = self.ended_at or timezone.now()
        return (end - self.started_at).total_seconds()

    @property
    def monitor_seconds(self):
        """Total time the user was looking at the screen (face detected)."""
        return sum(
            p.duration_seconds for p in self.attention_pings.filter(focused=True)
        )

    @property
    def writing_seconds(self):
        """Total time spent actively typing."""
        return sum(p.duration_seconds for p in self.activity_pings.filter(kind="typing"))

    @property
    def focus_ratio(self):
        total = self.duration_seconds
        if not total:
            return 0.0
        return round(self.monitor_seconds / total, 3)


class AttentionPing(models.Model):
    """A sample from the AI attention monitor: was the user's face/gaze on screen?"""

    session = models.ForeignKey(
        PomodoroSession, related_name="attention_pings", on_delete=models.CASCADE
    )
    timestamp = models.DateTimeField(default=timezone.now)
    focused = models.BooleanField(default=False)
    confidence = models.FloatField(default=0.0)
    interval_seconds = models.FloatField(default=1.0)

    class Meta:
        ordering = ["timestamp"]

    @property
    def duration_seconds(self):
        return self.interval_seconds


class ActivityPing(models.Model):
    """A sample of user input activity: typing/writing vs idle."""

    TYPING = "typing"
    IDLE = "idle"
    KIND_CHOICES = [(TYPING, "Typing"), (IDLE, "Idle")]

    session = models.ForeignKey(
        PomodoroSession, related_name="activity_pings", on_delete=models.CASCADE
    )
    timestamp = models.DateTimeField(default=timezone.now)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default=IDLE)
    interval_seconds = models.FloatField(default=1.0)

    class Meta:
        ordering = ["timestamp"]

    @property
    def duration_seconds(self):
        return self.interval_seconds
