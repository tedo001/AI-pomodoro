from django.shortcuts import render
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import ActivityPing, AttentionPing, PomodoroSession
from .serializers import (
    ActivityPingSerializer,
    AttentionPingSerializer,
    PomodoroSessionSerializer,
)


class PomodoroSessionViewSet(viewsets.ModelViewSet):
    queryset = PomodoroSession.objects.all().order_by("-started_at")
    serializer_class = PomodoroSessionSerializer

    @action(detail=True, methods=["post"])
    def end(self, request, pk=None):
        session = self.get_object()
        session.ended_at = timezone.now()
        session.save()
        return Response(self.get_serializer(session).data)

    @action(detail=True, methods=["post"])
    def advance_phase(self, request, pk=None):
        """Move to the next phase following the pomodoro ruleset."""
        session = self.get_object()
        if session.current_phase == PomodoroSession.WORK:
            session.completed_rounds += 1
            if session.completed_rounds % session.rounds_before_long_break == 0:
                session.current_phase = PomodoroSession.LONG_BREAK
            else:
                session.current_phase = PomodoroSession.SHORT_BREAK
        else:
            session.current_phase = PomodoroSession.WORK
        session.save()
        return Response(self.get_serializer(session).data)


class AttentionPingViewSet(viewsets.ModelViewSet):
    queryset = AttentionPing.objects.all()
    serializer_class = AttentionPingSerializer


class ActivityPingViewSet(viewsets.ModelViewSet):
    queryset = ActivityPing.objects.all()
    serializer_class = ActivityPingSerializer


def dashboard(request):
    sessions = PomodoroSession.objects.all().order_by("-started_at")[:25]
    return render(request, "tracker/dashboard.html", {"sessions": sessions})
