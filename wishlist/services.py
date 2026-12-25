"""Regras dos desejos. Toda escrita passa pela trava da seção e filtra pelo dono."""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.db.models import Count, F, QuerySet, Sum
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404

from accounts.models import User
from sections.services import section_write
from wishlist.models import WishlistItem

SECTION_KEY = "wishlist"


@dataclass(frozen=True)
class WishlistSummary:
    """Totais dos desejos do usuário, em ``Decimal`` (CA-14.1)."""

    total: Decimal
    count: int
    priced: int


def order_items(
    queryset: QuerySet[WishlistItem], *, ordering: str = "priority"
) -> QuerySet[WishlistItem]:
    """Ordena a listagem; o desempate por título e ``id`` mantém as páginas estáveis.

    Sem preço vai para o fim nos dois sentidos: não é o mais barato nem o mais caro.
    """
    title = Lower("title")
    if ordering == "price":
        return queryset.order_by(F("estimated_price").asc(nulls_last=True), title, "id")
    if ordering == "-price":
        return queryset.order_by(F("estimated_price").desc(nulls_last=True), title, "id")
    return queryset.order_by("priority", title, "id")


def summary(user: User) -> WishlistSummary:
    """Soma dos preços, quantos desejos há e quantos têm preço, numa consulta."""
    totals = WishlistItem.objects.for_user(user).aggregate(
        total=Sum("estimated_price"), count=Count("pk"), priced=Count("estimated_price")
    )
    return WishlistSummary(
        total=totals["total"] or Decimal("0"), count=totals["count"], priced=totals["priced"]
    )


def create_item(user: User, data: Mapping[str, Any]) -> WishlistItem:
    """Cria um desejo do usuário."""
    with section_write(user, SECTION_KEY):
        return WishlistItem.objects.create(**data, owner=user)


def update_item(user: User, pk: int, data: Mapping[str, Any]) -> WishlistItem:
    """Grava os campos informados, sobre o desejo relido dentro da trava."""
    with section_write(user, SECTION_KEY):
        item = _own(user, pk)
        for field, value in data.items():
            setattr(item, field, value)
        item.save()
        return item


def delete_item(user: User, pk: int) -> None:
    """Exclui o desejo."""
    with section_write(user, SECTION_KEY):
        _own(user, pk).delete()


def _own(user: User, pk: int) -> WishlistItem:
    """Busca o desejo do usuário; o de outra pessoa é como se não existisse (404)."""
    return get_object_or_404(WishlistItem.objects.for_user(user), pk=pk)
