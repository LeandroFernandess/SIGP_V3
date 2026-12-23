"""Configuração do app accounts."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Contas de usuário."""

    name = "accounts"

    def ready(self) -> None:
        """Tira do admin o que o PRD §15.6 não permite.

        ``Group``, porque o SIGP não tem papéis, e as models do allauth, que têm
        dados pessoais ou, no caso do ``SocialApp``, quebrariam o login.
        """
        from allauth.account.models import EmailAddress
        from allauth.socialaccount.models import SocialAccount, SocialApp, SocialToken
        from django.contrib import admin
        from django.contrib.auth.models import Group

        for model in (Group, EmailAddress, SocialAccount, SocialApp, SocialToken):
            if admin.site.is_registered(model):
                admin.site.unregister(model)
