"""Regras de negócio das contas."""

import time
from typing import Any, cast

from django.conf import settings
from django.contrib.auth import authenticate, login
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import DEFAULT_DB_ALIAS, IntegrityError, connections, transaction
from django.http import HttpRequest
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode

from accounts.attempts import client_ip, start_attempt
from accounts.backends import normalize_code
from accounts.models import EMAIL_CONSTRAINT, EMAIL_TAKEN_MESSAGE, User

USER_CODE_SEQUENCE = "accounts_user_code_seq"
# Momento da última confirmação de senha, em segundos desde 1970 (§15.3).
REAUTH_SESSION_KEY = "reauth_at"
INVALID_CREDENTIALS_MESSAGE = "Usuário ou senha incorretos."
INVALID_LINK_MESSAGE = "Este link é inválido ou expirou. Peça um novo."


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


def register_account(*, full_name: str, email: str, password: str) -> User:
    """Cadastro local com o aceite da versão atual da política (RF01.1, RF17.1)."""
    return create_user_with_code(
        email=email,
        password=password,
        full_name=full_name,
        privacy_policy_version=settings.PRIVACY_POLICY_VERSION,
        privacy_consented_at=timezone.now(),
    )


def log_in(request: HttpRequest, *, username: str, password: str) -> User:
    """Login por código com limite de tentativas (RF01.3, RF01.4).

    Raises:
        ValidationError: credenciais recusadas, sempre com a mesma mensagem.
        TooManyAttempts: código ou endereço bloqueado.

    """
    attempt = start_attempt("login", identifier=normalize_code(username), ip=client_ip(request))
    user = authenticate(request, code=username, password=password)
    if user is None:
        attempt.commit()
        raise ValidationError(INVALID_CREDENTIALS_MESSAGE, code="invalid_credentials")
    attempt.release()
    login(request, user)
    return user


def reauthenticate(request: HttpRequest, *, password: str) -> None:
    """Confirma a senha de quem está logado e marca o momento na sessão.

    Conta no mesmo limite do login: sem isso, uma sessão aberta permitiria
    adivinhar a senha sem freio.

    Raises:
        ValidationError: senha incorreta (inclusive conta sem senha definida).
        TooManyAttempts: código ou endereço bloqueado.

    """
    code = cast(User, request.user).code
    attempt = start_attempt("login", identifier=code, ip=client_ip(request))
    if authenticate(request, code=code, password=password) is None:
        attempt.commit()
        raise ValidationError({"password": ["Senha incorreta."]})
    attempt.release()
    request.session[REAUTH_SESSION_KEY] = int(time.time())


def request_password_reset(request: HttpRequest, *, identifier: str) -> None:
    """Envia o link de redefinição, se a conta existir e tiver senha (RF01.7).

    Quem chama responde sempre igual. Toda chamada conta no limite (§15.1).

    Raises:
        TooManyAttempts: identificador ou endereço bloqueado.

    """
    identifier = identifier.strip()
    start_attempt("reset", identifier=identifier.upper(), ip=client_ip(request)).commit()
    if "@" in identifier:
        email: str | None = identifier
    else:
        accounts = User.objects.filter(code=normalize_code(identifier))
        email = accounts.values_list("email", flat=True).first()
    if not email:
        return
    form = PasswordResetForm({"email": email})
    if form.is_valid():
        base_url = settings.FRONTEND_BASE_URL.rstrip("/")
        form.save(
            # Sem ``django.contrib.sites``: o link usa FRONTEND_BASE_URL.
            domain_override="SIGP",
            subject_template_name="accounts/email/password_reset_subject.txt",
            email_template_name="accounts/email/password_reset_body.txt",
            extra_email_context={"reset_url": f"{base_url}/redefinir-senha"},
        )


def reset_password(*, uid: str, token: str, new_password: str, new_password_confirm: str) -> None:
    """Grava a senha nova a partir do link do e-mail (``SetPasswordForm``).

    Raises:
        ValidationError: link inválido ou expirado, ou senha recusada, por campo.

    """
    user = _user_from_reset_link(uid, token)
    if user is None:
        raise ValidationError({"token": [INVALID_LINK_MESSAGE]})
    form: SetPasswordForm[User] = SetPasswordForm(
        user, {"new_password1": new_password, "new_password2": new_password_confirm}
    )
    if not form.is_valid():
        errors: dict[str, list[str]] = {}
        for field_errors in form.errors.as_data().values():
            for error in field_errors:
                # O form põe as regras de senha no campo de confirmação.
                mismatch = error.code == "password_mismatch"
                field = "new_password_confirm" if mismatch else "new_password"
                errors.setdefault(field, []).extend(error.messages)
        raise ValidationError(errors)
    form.save()


def _user_from_reset_link(uid: str, token: str) -> User | None:
    """Usuário do link, ou ``None`` se o link não vale (mais)."""
    try:
        user = User.objects.get(pk=urlsafe_base64_decode(uid).decode())
    except ValueError, OverflowError, User.DoesNotExist:
        return None
    return user if default_token_generator.check_token(user, token) else None
