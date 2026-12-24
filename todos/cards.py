"""Cartão de Tarefas no Início (RF06)."""

from accounts.models import User
from dashboard.cards import CardContent
from todos import services


def todo_card(user: User) -> CardContent:
    """Quantas tarefas faltam: "3 pendentes" (CA-06.1)."""
    pending = services.counters(user).pending
    return CardContent(count=pending, summary=f"{pending} pendente{'s' if pending != 1 else ''}")
