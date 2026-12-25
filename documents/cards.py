"""Cartão de Documentos no Início (RF06)."""

from accounts.models import User
from dashboard.cards import CardContent
from documents import services


def document_card(user: User) -> CardContent:
    """Quantos documentos: "3 documentos"."""
    total = services.count_documents(user)
    return CardContent(count=total, summary=f"{total} documento{'s' if total != 1 else ''}")
