"""Cartão de Compras no Início (RF06)."""

from accounts.models import User
from dashboard.cards import CardContent
from shopping import services


def shopping_card(user: User) -> CardContent:
    """Quantos itens faltam: "2 itens a comprar"."""
    pending = services.counters(user).pending
    noun = "item" if pending == 1 else "itens"
    return CardContent(count=pending, summary=f"{pending} {noun} a comprar")
