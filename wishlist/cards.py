"""Cartão da Lista de desejos no Início (RF06)."""

from accounts.models import User
from dashboard.cards import CardContent
from wishlist.models import WishlistItem


def wishlist_card(user: User) -> CardContent:
    """Quantos desejos: "3 itens"."""
    total = WishlistItem.objects.for_user(user).count()
    noun = "item" if total == 1 else "itens"
    return CardContent(count=total, summary=f"{total} {noun}")
