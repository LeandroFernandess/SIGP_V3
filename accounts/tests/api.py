"""Apoio aos testes dos endpoints de autenticação."""

from typing import Any

from django.test import TestCase
from rest_framework.test import APIClient

SESSION_URL = "/api/v1/auth/session/"
SIGNUP_URL = "/api/v1/auth/signup/"
LOGIN_URL = "/api/v1/auth/login/"
LOGOUT_URL = "/api/v1/auth/logout/"
REAUTH_URL = "/api/v1/auth/reauth/"
RESET_URL = "/api/v1/auth/password/reset/"
CONFIRM_URL = "/api/v1/auth/password/reset/confirm/"


def csrf_client() -> tuple[APIClient, str]:
    """Cliente que exige CSRF como um navegador, com o token obtido em ``session/``."""
    client = APIClient(enforce_csrf_checks=True)
    client.get(SESSION_URL)
    return client, client.cookies["csrftoken"].value


class AuthApiTestCase(TestCase):
    client: APIClient
    client_class = APIClient

    def login(self, username: str, password: str, **extra: Any) -> Any:
        return self.client.post(LOGIN_URL, {"username": username, "password": password}, **extra)

    def logged_in_code(self) -> str | None:
        user = self.client.get(SESSION_URL).json()["user"]
        return user["code"] if user else None
