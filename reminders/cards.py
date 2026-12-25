"""Cartão de Lembretes no Início (RF06)."""

from accounts.models import User
from dashboard.cards import CardContent
from reminders import services


def reminders_card(user: User) -> CardContent:
    """Quantos vencidos e, havendo, quantos próximos: ``1 vencido, 2 próximos``."""
    counts = services.counts(user)
    summary = f"{counts.overdue} vencido{'s' if counts.overdue != 1 else ''}"
    if counts.upcoming:
        summary += f", {counts.upcoming} próximo{'s' if counts.upcoming != 1 else ''}"
    return CardContent(count=counts.overdue, summary=summary)
