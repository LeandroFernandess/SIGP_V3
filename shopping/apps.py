"""Configuração do app shopping."""

from django.apps import AppConfig


class ShoppingConfig(AppConfig):
    """Lista de compras (RF08)."""

    name = "shopping"
    verbose_name = "compras"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação e ao Início o que mostrar."""
        from dashboard.cards import register_card
        from sections.purge import register_section_data
        from shopping.cards import shopping_card
        from shopping.section_data import ShoppingData

        register_section_data("shopping", ShoppingData())
        register_card("shopping", shopping_card)
