"""Endpoints de ``/api/v1/wishlist/`` (RF14)."""

from typing import Any, cast

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from accounts.models import User
from base.api import OwnedViewSet
from base.serializers import choice_items, integer_choice_items
from wishlist import services
from wishlist.models import WishlistItem
from wishlist.serializers import (
    WishlistFilterSerializer,
    WishlistItemSerializer,
    WishlistOptionsSerializer,
    WishlistOrdering,
    WishlistSummarySerializer,
)


@extend_schema_view(list=extend_schema(parameters=[WishlistFilterSerializer]))
class WishlistItemViewSet(OwnedViewSet):
    """Desejos do usuário."""

    queryset = WishlistItem.objects.all()
    serializer_class = WishlistItemSerializer
    section_key = services.SECTION_KEY

    @property
    def _user(self) -> User:
        return cast(User, self.request.user)

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        """Ordem da listagem; o detalhe não é afetado."""
        if self.action != "list":
            return queryset
        filters = WishlistFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return services.order_items(queryset, **filters.validated_data)

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        """O dono vem sempre da sessão."""
        serializer.instance = services.create_item(self._user, serializer.validated_data)

    def perform_update(self, serializer: BaseSerializer[Any]) -> None:
        """Grava pela trava da seção."""
        serializer.instance = services.update_item(
            self._user, cast(WishlistItem, serializer.instance).pk, serializer.validated_data
        )

    def perform_destroy(self, instance: WishlistItem) -> None:
        """Exclui pela trava da seção."""
        services.delete_item(self._user, instance.pk)

    @extend_schema(responses=WishlistSummarySerializer)
    @action(detail=False, methods=["get"])
    def summary(self, request: Request) -> Response:
        """Soma dos preços de todos os desejos (CA-14.1)."""
        return Response(WishlistSummarySerializer(services.summary(self._user)).data)

    # ``options`` é o método HTTP OPTIONS do DRF: a ação não pode ter esse nome.
    @extend_schema(responses=WishlistOptionsSerializer)
    @action(detail=False, methods=["get"], url_path="options", url_name="options")
    def choices(self, request: Request) -> Response:
        """Prioridades e ordens com os rótulos."""
        choices = {
            "priorities": integer_choice_items(WishlistItem.Priority),
            "orderings": choice_items(WishlistOrdering),
        }
        return Response(WishlistOptionsSerializer(choices).data)
