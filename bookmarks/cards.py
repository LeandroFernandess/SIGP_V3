"""Cartão de Links úteis no Início (RF06)."""

from accounts.models import User
from bookmarks import services
from dashboard.cards import CardContent


def bookmark_card(user: User) -> CardContent:
    """Quantos links: "3 links"."""
    total = services.count_bookmarks(user)
    return CardContent(count=total, summary=f"{total} link{'s' if total != 1 else ''}")
