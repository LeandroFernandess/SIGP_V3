"""Configuração do app health."""

from django.apps import AppConfig


class HealthConfig(AppConfig):
    """Exames médicos e controles (RF10)."""

    name = "health"
    verbose_name = "exames médicos e controles"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação e ao Início o que mostrar."""
        from dashboard.cards import register_card
        from health.cards import health_card
        from health.section_data import HealthData
        from sections.purge import register_section_data

        register_section_data("health", HealthData())
        register_card("health", health_card)
