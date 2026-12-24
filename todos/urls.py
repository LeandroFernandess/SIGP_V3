"""Rotas de ``/api/v1/todos/``."""

from rest_framework.routers import SimpleRouter

from todos.views import TodoViewSet

router = SimpleRouter()
router.register("", TodoViewSet, basename="todo")
urlpatterns = router.urls
