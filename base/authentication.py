"""Autenticação da API."""

from rest_framework import authentication
from rest_framework.request import Request


class SessionAuthentication(authentication.SessionAuthentication):
    """Sessão do Django que responde 401 (e não 403) sem login (CA-RNF.9)."""

    def authenticate_header(self, request: Request) -> str:
        """Valor de ``WWW-Authenticate``; sem ele o DRF converte 401 em 403."""
        return "Session"
