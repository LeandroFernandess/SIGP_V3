"""Endpoints de ``/api/v1/shopping/`` (RF08)."""

from typing import Any, cast

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from accounts.models import User
from base.api import OwnedViewSet
from base.serializers import choice_items
from shopping import services
from shopping.models import ShoppingItem
from shopping.serializers import (
    ClearPurchasedSerializer,
    ShoppingCountersSerializer,
    ShoppingItemSerializer,
    ShoppingOptionsSerializer,
)


class ShoppingItemViewSet(OwnedViewSet):
    """Itens de compra do usuário."""

    queryset = ShoppingItem.objects.all()
    serializer_class = ShoppingItemSerializer
    section_key = services.SECTION_KEY

    @property
    def _user(self) -> User:
        return cast(User, self.request.user)

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        """Agrupa a listagem por categoria."""
        return services.grouped(queryset) if self.action == "list" else queryset

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        """O dono vem sempre da sessão."""
        serializer.instance = services.create_item(self._user, serializer.validated_data)

    def perform_update(self, serializer: BaseSerializer[Any]) -> None:
        """Grava pela trava da seção."""
        serializer.instance = services.update_item(
            self._user, cast(ShoppingItem, serializer.instance).pk, serializer.validated_data
        )

    def perform_destroy(self, instance: ShoppingItem) -> None:
        """Exclui pela trava da seção."""
        services.delete_item(self._user, instance.pk)

    def _set_purchased(self, purchased: bool) -> Response:
        item = services.set_purchased(self._user, self.get_object().pk, purchased)
        return Response(self.get_serializer(item).data)

    @extend_schema(request=None, responses=ShoppingItemSerializer)
    @action(detail=True, methods=["post"])
    def purchase(self, request: Request, pk: str | None = None) -> Response:
        """Marca como comprado."""
        return self._set_purchased(True)

    @extend_schema(request=None, responses=ShoppingItemSerializer)
    @action(detail=True, methods=["post"])
    def unpurchase(self, request: Request, pk: str | None = None) -> Response:
        """Volta à lista do que falta comprar."""
        return self._set_purchased(False)

    @extend_schema(request=None, responses=ClearPurchasedSerializer)
    @action(detail=False, methods=["post"], url_path="clear-purchased", url_name="clear-purchased")
    def clear_purchased(self, request: Request) -> Response:
        """Apaga os itens comprados do usuário."""
        removed = services.clear_purchased(self._user)
        return Response(ClearPurchasedSerializer({"removed": removed}).data)

    @extend_schema(responses=ShoppingCountersSerializer)
    @action(detail=False, methods=["get"])
    def counters(self, request: Request) -> Response:
        """Total, pendentes e comprados."""
        return Response(ShoppingCountersSerializer(services.counters(self._user)).data)

    # ``options`` é o método HTTP OPTIONS do DRF: a ação não pode ter esse nome.
    @extend_schema(responses=ShoppingOptionsSerializer)
    @action(detail=False, methods=["get"], url_path="options", url_name="options")
    def choices(self, request: Request) -> Response:
        """Categorias com os rótulos."""
        choices = {"categories": choice_items(ShoppingItem.Category)}
        return Response(ShoppingOptionsSerializer(choices).data)
