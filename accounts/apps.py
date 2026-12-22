"""Configuração do app accounts."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Contas de usuário."""

    name = "accounts"

    def ready(self) -> None:
        """Remove ``Group`` do admin: o SIGP não tem papéis (PRD §15.6)."""
        from django.contrib import admin
        from django.contrib.auth.models import Group

        if admin.site.is_registered(Group):
            admin.site.unregister(Group)
