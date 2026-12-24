"""Configuração do app finances."""

from django.apps import AppConfig


class FinancesConfig(AppConfig):
    """Finanças (RF24): só o dono vê a seção."""

    name = "finances"
    verbose_name = "finanças"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação. Não há cartão no Início."""
        from finances.section_data import FinancesData
        from sections.purge import register_section_data

        register_section_data("finances", FinancesData())
