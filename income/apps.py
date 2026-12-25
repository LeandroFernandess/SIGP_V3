"""Configuração do app income."""

from django.apps import AppConfig


class IncomeConfig(AppConfig):
    """Renda mensal (RF09)."""

    name = "income"
    verbose_name = "renda mensal"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação e ao Início o que mostrar."""
        from dashboard.cards import register_card
        from income.cards import income_card
        from income.section_data import IncomeData
        from sections.purge import register_section_data

        register_section_data("income", IncomeData())
        register_card("income", income_card)
