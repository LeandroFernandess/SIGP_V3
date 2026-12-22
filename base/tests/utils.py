"""Utilitários compartilhados pelos testes."""

from typing import Any

from django.db import connection

from accounts.models import User
from accounts.services import USER_CODE_SEQUENCE, create_user_with_code

TEST_PASSWORD = "senha-de-teste-123"


def make_user(email: str, **extra: Any) -> User:
    """Cria um usuário pelo mesmo service usado em produção."""
    extra.setdefault("full_name", "Pessoa de Teste")
    return create_user_with_code(email=email, password=TEST_PASSWORD, **extra)


def restart_user_code_sequence(start: int = 1) -> None:
    """Simula um banco novo: o próximo código usa o número ``start``."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT setval(%s, %s, false)", [USER_CODE_SEQUENCE, start])
