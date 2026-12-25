"""Rotas de ``/api/v1/documents/``."""

from rest_framework.routers import SimpleRouter

from documents.views import DocumentViewSet

router = SimpleRouter()
router.register("", DocumentViewSet, basename="document")
urlpatterns = router.urls
