"""Regras das tarefas. Toda escrita passa pela trava da seção e filtra pelo dono."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from django.db.models import Count, Q, QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import User
from sections.services import section_write
from todos.models import Todo

SECTION_KEY = "todos"


@dataclass(frozen=True)
class TodoCounters:
    """Totais do usuário, sem considerar os filtros da listagem."""

    total: int
    pending: int
    completed: int


def filter_todos(
    queryset: QuerySet[Todo],
    *,
    status: str = "all",
    category: str | None = None,
    priority: str | None = None,
) -> QuerySet[Todo]:
    """Aplica os filtros da listagem; sem valor, o filtro não entra."""
    if status != "all":
        queryset = queryset.filter(is_completed=status == "completed")
    if category:
        queryset = queryset.filter(category=category)
    if priority:
        queryset = queryset.filter(priority=priority)
    return queryset


def counters(user: User) -> TodoCounters:
    """Todas, pendentes e concluídas, só do usuário, numa consulta."""
    totals = Todo.objects.for_user(user).aggregate(
        total=Count("pk"), completed=Count("pk", filter=Q(is_completed=True))
    )
    return TodoCounters(
        total=totals["total"],
        pending=totals["total"] - totals["completed"],
        completed=totals["completed"],
    )


def create_todo(user: User, data: Mapping[str, Any]) -> Todo:
    """Cria uma tarefa do usuário."""
    with section_write(user, SECTION_KEY):
        return Todo.objects.create(**data, owner=user)


def update_todo(user: User, pk: int, data: Mapping[str, Any]) -> Todo:
    """Grava os campos informados.

    A tarefa é relida dentro da trava: a cópia da view pode estar velha e desfaria
    uma conclusão (ou recriaria um registro excluído) feita em outra aba.
    """
    with section_write(user, SECTION_KEY):
        todo = _own(user, pk)
        for field, value in data.items():
            setattr(todo, field, value)
        todo.save()
        return todo


def delete_todo(user: User, pk: int) -> None:
    """Exclui a tarefa."""
    with section_write(user, SECTION_KEY):
        _own(user, pk).delete()


def complete_todo(user: User, pk: int) -> Todo:
    """Conclui; repetir não troca a data da primeira conclusão (CA-07.1)."""
    with section_write(user, SECTION_KEY):
        todo = _own(user, pk)
        if not todo.is_completed:
            todo.is_completed = True
            todo.completed_at = timezone.now()
            todo.save(update_fields=["is_completed", "completed_at", "updated_at"])
        return todo


def reopen_todo(user: User, pk: int) -> Todo:
    """Volta a pendente e limpa a data de conclusão (CA-07.1)."""
    with section_write(user, SECTION_KEY):
        todo = _own(user, pk)
        if todo.is_completed:
            todo.is_completed = False
            todo.completed_at = None
            todo.save(update_fields=["is_completed", "completed_at", "updated_at"])
        return todo


def _own(user: User, pk: int) -> Todo:
    """Busca a tarefa do usuário; a de outra pessoa é como se não existisse (404)."""
    return get_object_or_404(Todo.objects.for_user(user), pk=pk)
