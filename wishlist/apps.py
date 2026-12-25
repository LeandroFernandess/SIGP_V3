"""Configuração do app wishlist."""

from django.apps import AppConfig


class WishlistConfig(AppConfig):
    """Lista de desejos (RF14)."""

    name = "wishlist"
    verbose_name = "lista de desejos"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação e ao Início o que mostrar."""
        from dashboard.cards import register_card
        from sections.purge import register_section_data
        from wishlist.cards import wishlist_card
        from wishlist.section_data import WishlistData

        register_section_data("wishlist", WishlistData())
        register_card("wishlist", wishlist_card)
