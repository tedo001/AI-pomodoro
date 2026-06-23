from rest_framework import serializers

from .models import ActivityPing, AttentionPing, PomodoroSession


class AttentionPingSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttentionPing
        fields = ["id", "session", "timestamp", "focused", "confidence", "interval_seconds"]
        read_only_fields = ["id"]


class ActivityPingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityPing
        fields = ["id", "session", "timestamp", "kind", "interval_seconds"]
        read_only_fields = ["id"]


class PomodoroSessionSerializer(serializers.ModelSerializer):
    monitor_seconds = serializers.ReadOnlyField()
    writing_seconds = serializers.ReadOnlyField()
    duration_seconds = serializers.ReadOnlyField()
    focus_ratio = serializers.ReadOnlyField()

    class Meta:
        model = PomodoroSession
        fields = [
            "id", "label", "work_minutes", "short_break_minutes",
            "long_break_minutes", "rounds_before_long_break",
            "current_phase", "completed_rounds",
            "started_at", "ended_at",
            "monitor_seconds", "writing_seconds", "duration_seconds", "focus_ratio",
        ]
        read_only_fields = ["id", "started_at"]
