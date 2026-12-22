"""Regras de negócio das contas."""

from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import DEFAULT_DB_ALIAS, IntegrityError, connections, transaction

from accounts.models import EMAIL_CONSTRAINT, EMAIL_TAKEN_MESSAGE, User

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

    Sem ``password`` (``None`` ou vazia), a senha fica inutilizável (contas do
    Google). Uma senha informada passa pelos validadores nativos. Tudo é
    validado antes do ``nextval``, para que um erro não consuma um número.

    Raises:
        ValidationError: e-mail, nome ou senha inválidos, ou e-mail já cadastrado.
            Os erros vêm por campo.

    """
    user = User(email=User.objects.normalize_email(email), full_name=full_name, **extra_fields)
    if password:
        try:
            validate_password(password, user)
        except ValidationError as error:
            raise ValidationError({"password": error.messages}) from error
        user.set_password(password)
    else:
        user.set_unusable_password()
    try:
        with transaction.atomic(using=using):
            user.full_clean(exclude=["code", "password"])
            user.code = next_user_code(using)
            user.save(using=using, force_insert=True)
    except ValidationError as error:
        raise _email_error_on_its_field(error) from error
    except IntegrityError as error:
        # Corrida: outro cadastro gravou o mesmo e-mail depois da checagem acima.
        if _violated_constraint(error) != EMAIL_CONSTRAINT:
            raise
        raise ValidationError({"email": [EMAIL_TAKEN_MESSAGE]}) from error
    return user


def _email_error_on_its_field(error: ValidationError) -> ValidationError:
    """Leva o erro de e-mail repetido de ``__all__`` para o campo ``email``.

    O Django não atribui campo a uma ``UniqueConstraint`` com expressão.
    """
    fields = error.message_dict
    general = fields.pop(NON_FIELD_ERRORS, [])
    if EMAIL_TAKEN_MESSAGE in general:
        general.remove(EMAIL_TAKEN_MESSAGE)
        fields.setdefault("email", []).append(EMAIL_TAKEN_MESSAGE)
    if general:
        fields[NON_FIELD_ERRORS] = general
    return ValidationError(fields)


def _violated_constraint(error: IntegrityError) -> str | None:
    """Nome da restrição violada, quando o driver informa."""
    diagnostics = getattr(error.__cause__, "diag", None)
    return getattr(diagnostics, "constraint_name", None)
