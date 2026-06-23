from django.contrib import admin

from .models import ActivityPing, AttentionPing, PomodoroSession


@admin.register(PomodoroSession)
class PomodoroSessionAdmin(admin.ModelAdmin):
    list_display = ["id", "label", "current_phase", "completed_rounds", "started_at", "ended_at"]


admin.site.register(AttentionPing)
admin.site.register(ActivityPing)
