"""Configuração do app dashboard."""

from django.apps import AppConfig


class DashboardConfig(AppConfig):
    """Cartões do Início (RF06). Não tem models."""

    name = "dashboard"
    verbose_name = "início"
