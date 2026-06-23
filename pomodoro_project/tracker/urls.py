from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"sessions", views.PomodoroSessionViewSet, basename="session")
router.register(r"attention-pings", views.AttentionPingViewSet, basename="attention-ping")
router.register(r"activity-pings", views.ActivityPingViewSet, basename="activity-ping")

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/", include(router.urls)),
]
