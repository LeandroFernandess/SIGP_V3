"""Rotas de ``/api/v1/wishlist/``."""

from rest_framework.routers import SimpleRouter

from wishlist.views import WishlistItemViewSet

router = SimpleRouter()
router.register("", WishlistItemViewSet, basename="wishlist")
urlpatterns = router.urls
