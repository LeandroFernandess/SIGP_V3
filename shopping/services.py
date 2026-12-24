"""Regras das compras. Toda escrita passa pela trava da seção e filtra pelo dono."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from django.db.models import Case, Count, IntegerField, Q, QuerySet, Value, When
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404

from accounts.models import User
from sections.services import section_write
from shopping.models import ShoppingItem

SECTION_KEY = "shopping"


@dataclass(frozen=True)
class ShoppingCounters:
    """Totais dos itens do usuário."""

    total: int
    pending: int
    purchased: int


def grouped(queryset: QuerySet[ShoppingItem]) -> QuerySet[ShoppingItem]:
    """Ordena por categoria (na ordem do model), depois por nome.

    O agrupamento é a ordem: a paginação não separa uma categoria além da quebra
    de página, e marcar um item como comprado não o muda de lugar.
    """
    position = Case(
        *(
            When(category=category, then=Value(index))
            for index, category in enumerate(ShoppingItem.Category.values)
        ),
        output_field=IntegerField(),
    )
    return queryset.order_by(position, Lower("name"), "id")


def counters(user: User) -> ShoppingCounters:
    """Total, pendentes e comprados, só do usuário, numa consulta."""
    totals = ShoppingItem.objects.for_user(user).aggregate(
        total=Count("pk"), purchased=Count("pk", filter=Q(is_purchased=True))
    )
    return ShoppingCounters(
        total=totals["total"],
        pending=totals["total"] - totals["purchased"],
        purchased=totals["purchased"],
    )


def create_item(user: User, data: Mapping[str, Any]) -> ShoppingItem:
    """Cria um item do usuário."""
    with section_write(user, SECTION_KEY):
        return ShoppingItem.objects.create(**data, owner=user)


def update_item(user: User, pk: int, data: Mapping[str, Any]) -> ShoppingItem:
    """Grava os campos informados, sobre o item relido dentro da trava."""
    with section_write(user, SECTION_KEY):
        item = _own(user, pk)
        for field, value in data.items():
            setattr(item, field, value)
        item.save()
        return item


def delete_item(user: User, pk: int) -> None:
    """Exclui o item."""
    with section_write(user, SECTION_KEY):
        _own(user, pk).delete()


def set_purchased(user: User, pk: int, purchased: bool) -> ShoppingItem:
    """Marca ou desmarca como comprado; repetir não muda nada."""
    with section_write(user, SECTION_KEY):
        item = _own(user, pk)
        if item.is_purchased != purchased:
            item.is_purchased = purchased
            item.save(update_fields=["is_purchased", "updated_at"])
        return item


def clear_purchased(user: User) -> int:
    """Apaga só os comprados do usuário e diz quantos eram (CA-08.2)."""
    with section_write(user, SECTION_KEY):
        removed, _ = ShoppingItem.objects.for_user(user).filter(is_purchased=True).delete()
        return removed


def _own(user: User, pk: int) -> ShoppingItem:
    """Busca o item do usuário; o de outra pessoa é como se não existisse (404)."""
    return get_object_or_404(ShoppingItem.objects.for_user(user), pk=pk)
