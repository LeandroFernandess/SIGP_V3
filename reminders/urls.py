"""Rotas de ``/api/v1/reminders/``."""

from rest_framework.routers import SimpleRouter

from reminders.views import ReminderViewSet

router = SimpleRouter()
router.register("", ReminderViewSet, basename="reminder")
urlpatterns = router.urls
