"""Regras de negócio das contas."""

from typing import Any

from django.db import DEFAULT_DB_ALIAS, connections, transaction

from accounts.models import User

USER_CODE_SEQUENCE = "accounts_user_code_seq"


def next_user_code(using: str = DEFAULT_DB_ALIAS) -> str:
    """Reserva o próximo código SIGP com ``nextval`` (RF02.2).

    A sequence garante unicidade entre transações simultâneas e nunca reaproveita
    números, inclusive quando a transação é desfeita.
    """
    with connections[using].cursor() as cursor:
        cursor.execute("SELECT nextval(%s)", [USER_CODE_SEQUENCE])
        (number,) = cursor.fetchone()
    return f"SIGP{number:02d}"


def create_user_with_code(
    *,
    email: str,
    password: str | None,
    full_name: str = "",
    using: str = DEFAULT_DB_ALIAS,
    **extra_fields: Any,
) -> User:
    """Único caminho de criação de usuários (RF02.6).

    Sem ``password``, a senha fica inutilizável (contas do Google). Os dados são
    validados antes do ``nextval``, para que um erro não consuma um número.

    Raises:
        ValidationError: e-mail ou nome inválidos, ou e-mail já cadastrado.

    """
    user = User(email=User.objects.normalize_email(email), full_name=full_name, **extra_fields)
    user.set_password(password)
    with transaction.atomic(using=using):
        user.full_clean(exclude=["code", "password"])
        user.code = next_user_code(using)
        user.save(using=using, force_insert=True)
    return user
