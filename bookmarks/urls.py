"""Rotas de ``/api/v1/bookmarks/``."""

from rest_framework.routers import SimpleRouter

from bookmarks.views import BookmarkViewSet

router = SimpleRouter()
router.register("", BookmarkViewSet, basename="bookmark")
urlpatterns = router.urls
