"""Configuração do app ai."""

from django.apps import AppConfig


class AiConfig(AppConfig):
    """Base comum de IA: consentimentos, limites, uso e o cliente do Hermes (§15.10)."""

    name = "ai"
    verbose_name = "inteligência artificial"
