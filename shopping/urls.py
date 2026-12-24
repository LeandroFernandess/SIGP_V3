"""Rotas de ``/api/v1/shopping/``."""

from rest_framework.routers import SimpleRouter

from shopping.views import ShoppingItemViewSet

router = SimpleRouter()
router.register("", ShoppingItemViewSet, basename="shopping")
urlpatterns = router.urls
