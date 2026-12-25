"""Regras dos links. Toda escrita passa pela trava da seção e filtra pelo dono."""

from collections.abc import Mapping
from typing import Any

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404

from accounts.models import User
from bookmarks.models import Bookmark
from sections.services import section_write

SECTION_KEY = "bookmarks"


def filter_bookmarks(
    queryset: QuerySet[Bookmark], *, category: str | None = None
) -> QuerySet[Bookmark]:
    """Aplica os filtros da listagem; sem valor, o filtro não entra."""
    return queryset.filter(category=category) if category else queryset


def count_bookmarks(user: User) -> int:
    """Quantos links a pessoa tem."""
    return Bookmark.objects.for_user(user).count()


def create_bookmark(user: User, data: Mapping[str, Any]) -> Bookmark:
    """Cria um link do usuário."""
    with section_write(user, SECTION_KEY):
        return Bookmark.objects.create(**data, owner=user)


def update_bookmark(user: User, pk: int, data: Mapping[str, Any]) -> Bookmark:
    """Grava os campos informados, sobre o link relido dentro da trava."""
    with section_write(user, SECTION_KEY):
        bookmark = _own(user, pk)
        for field, value in data.items():
            setattr(bookmark, field, value)
        bookmark.save()
        return bookmark


def delete_bookmark(user: User, pk: int) -> None:
    """Exclui o link."""
    with section_write(user, SECTION_KEY):
        _own(user, pk).delete()


def _own(user: User, pk: int) -> Bookmark:
    """Busca o link do usuário; o de outra pessoa é como se não existisse (404)."""
    return get_object_or_404(Bookmark.objects.for_user(user), pk=pk)
