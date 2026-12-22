"""Configuração do app base."""

from django.apps import AppConfig


class BaseConfig(AppConfig):
    """Infraestrutura compartilhada."""

    name = "base"

    def ready(self) -> None:
        """Registra as extensões do esquema OpenAPI."""
        from base import schema  # noqa: F401 - import registra a extensão
