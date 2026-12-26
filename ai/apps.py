"""Configuração do app ai."""

from django.apps import AppConfig


class AiConfig(AppConfig):
    """Base comum de IA: consentimentos, limites, uso e o cliente do Hermes (§15.10)."""

    name = "ai"
    verbose_name = "inteligência artificial"

    def ready(self) -> None:
        """Diz às seções o que apagar quando a seção IA é desativada."""
        from ai.section_data import AIData
        from sections.purge import register_section_data

        register_section_data("ai", AIData())
