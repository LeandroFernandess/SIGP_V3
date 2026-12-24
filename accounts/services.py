"""Regras de negócio das contas."""

import time
from typing import Any, cast

from django.conf import settings
from django.contrib.auth import authenticate, login, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm, SetPasswordForm
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.core.files.base import File
from django.db import DEFAULT_DB_ALIAS, IntegrityError, connections, transaction
from django.db.models import Q
from django.http import HttpRequest
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from rest_framework.exceptions import APIException

from accounts.attempts import client_ip, start_attempt
from accounts.backends import normalize_code
from accounts.models import EMAIL_CONSTRAINT, EMAIL_TAKEN_MESSAGE, User
from base.files import delete_on_commit

USER_CODE_SEQUENCE = "accounts_user_code_seq"
# Momento da última confirmação de identidade (senha ou Google), em segundos desde
# 1970. O login de outra conta esvazia a sessão, e a confirmação junto.
REAUTH_SESSION_KEY = "reauth_at"
# Por quanto tempo a confirmação vale (PRD §15.3, [A VALIDAR]).
REAUTH_TIMEOUT_SECONDS = 5 * 60
# Conta criada pelo Google cujo código a pessoa ainda não confirmou ter visto.
NEW_ACCOUNT_SESSION_KEY = "sigp_new_account"
INVALID_CREDENTIALS_MESSAGE = "Usuário ou senha incorretos."
WRONG_PASSWORD_MESSAGE = "Senha atual incorreta."  # noqa: S105 - mensagem de erro
NO_PASSWORD_MESSAGE = "Esta conta ainda não tem senha. Use “Definir senha”."  # noqa: S105
SAME_PASSWORD_MESSAGE = "A nova senha deve ser diferente da senha atual."  # noqa: S105
INVALID_LINK_MESSAGE = "Este link é inválido ou expirou. Peça um novo."


class ReauthRequired(APIException):
    """A ação exige confirmação recente de identidade (RF01.10)."""

    status_code = 403
    default_code = "reauth_required"
    default_detail = "Confirme a sua identidade para continuar."


def record_reauth(request: HttpRequest) -> None:
    """Marca que a pessoa acabou de confirmar a identidade."""
    request.session[REAUTH_SESSION_KEY] = int(time.time())


def has_recent_reauth(request: HttpRequest) -> bool:
    """Se a confirmação ainda vale."""
    at = request.session.get(REAUTH_SESSION_KEY)
    # Um momento no futuro não vale: senão duraria mais que o prazo.
    return isinstance(at, int) and 0 <= time.time() - at < REAUTH_TIMEOUT_SECONDS


def clear_reauth(request: HttpRequest) -> None:
    """Esquece a confirmação: ela valia para antes desta mudança."""
    request.session.pop(REAUTH_SESSION_KEY, None)


def mark_new_account(request: HttpRequest, user: User) -> None:
    """Pede que a SPA mostre o código desta conta recém-criada."""
    request.session[NEW_ACCOUNT_SESSION_KEY] = user.pk


def is_new_account(request: HttpRequest, user: User) -> bool:
    """Se o código de ``user`` ainda não foi visto nesta sessão."""
    return bool(request.session.get(NEW_ACCOUNT_SESSION_KEY) == user.pk)


def clear_new_account(request: HttpRequest) -> None:
    """Esquece a marca: a pessoa viu o código."""
    request.session.pop(NEW_ACCOUNT_SESSION_KEY, None)


def accept_privacy(user: User) -> None:
    """Grava o aceite da versão atual da política (RF17.1).

    Aceitar de novo a mesma versão mantém a data do primeiro aceite.
    """
    if user.privacy_policy_version == settings.PRIVACY_POLICY_VERSION:
        return
    user.privacy_policy_version = settings.PRIVACY_POLICY_VERSION
    user.privacy_consented_at = timezone.now()
    user.save(update_fields=["privacy_policy_version", "privacy_consented_at", "updated_at"])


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
    _check_password(request, password, field="password", message="Senha incorreta.")
    record_reauth(request)


def _check_password(request: HttpRequest, password: str, *, field: str, message: str) -> None:
    """Confere a senha de quem está logado, contando no limite de tentativas."""
    code = cast(User, request.user).code
    attempt = start_attempt("login", identifier=code, ip=client_ip(request))
    if authenticate(request, code=code, password=password) is None:
        attempt.commit()
        raise ValidationError({field: [message]})
    attempt.release()


def update_profile(
    request: HttpRequest,
    *,
    full_name: str | None = None,
    email: str | None = None,
    theme: str | None = None,
    current_password: str = "",
) -> User:
    """Altera nome, e-mail e tema de quem está logado (RF05.1, RF04.3).

    ``None`` mantém o valor. Só as colunas informadas são gravadas.

    Trocar o e-mail de uma conta com senha exige a senha atual. A conta criada
    pelo Google, sem senha, não tem o que confirmar.

    Raises:
        ValidationError: senha atual incorreta ou e-mail de outra conta, por campo.
        TooManyAttempts: senhas erradas demais.

    """
    user = cast(User, request.user)
    old_email = user.email
    new_email = old_email if email is None else User.objects.normalize_email(email)
    changes_email = new_email != old_email
    if changes_email:
        if user.has_usable_password():
            if not current_password:
                raise ValidationError({"current_password": [WRONG_PASSWORD_MESSAGE]})
            _check_password(
                request,
                current_password,
                field="current_password",
                message=WRONG_PASSWORD_MESSAGE,
            )
        if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
            raise ValidationError({"email": [EMAIL_TAKEN_MESSAGE]})
    changed = []
    if email is not None:
        user.email = new_email
        changed.append("email")
    if full_name is not None:
        user.full_name = full_name
        changed.append("full_name")
    if theme is not None:
        user.theme = theme
        changed.append("theme")
    if not changed:
        return user
    try:
        with transaction.atomic():
            user.save(update_fields=[*changed, "updated_at"])
            if changes_email:
                _move_email_address(user, old_email)
    except IntegrityError as error:
        # Corrida: outra conta gravou o mesmo e-mail depois da checagem acima.
        if _violated_constraint(error) != EMAIL_CONSTRAINT:
            raise
        raise ValidationError({"email": [EMAIL_TAKEN_MESSAGE]}) from error
    return user


def _move_email_address(user: User, old_email: str) -> None:
    """Leva o ``EmailAddress`` do allauth, se houver, para o e-mail novo.

    Ele só existe em contas criadas pelo Google. O endereço novo fica **não
    verificado**: quem o confirmou foi o Google, e era o antigo.
    """
    from allauth.account.models import EmailAddress

    # O allauth guarda e compara em minúsculas.
    old, new = old_email.lower(), user.email.lower()
    own = EmailAddress.objects.filter(user=user)
    if old == new or not own.exists():
        return
    own.filter(Q(email__iexact=old) | Q(email__iexact=new) | Q(primary=True)).delete()
    EmailAddress.objects.create(user=user, email=new, primary=True, verified=False)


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
    _save_new_password(user, new_password, new_password_confirm)


def set_password(request: HttpRequest, *, new_password: str, new_password_confirm: str) -> None:
    """Define a primeira senha de uma conta do Google (RF01.5a).

    Raises:
        ValidationError: a conta já tem senha, ou a senha foi recusada, por campo.
        ReauthRequired: sem confirmação recente de identidade.

    """
    user = cast(User, request.user)
    if user.has_usable_password():
        raise ValidationError("Esta conta já tem uma senha.", code="password_already_set")
    if not has_recent_reauth(request):
        raise ReauthRequired
    _save_new_password(user, new_password, new_password_confirm)
    # Trocar a senha muda o hash da sessão: sem isto, a pessoa sairia.
    update_session_auth_hash(request, user)
    # A confirmação no Google que permitiu definir a senha não vale como
    # confirmação da senha nova (RF01.5b, RF01.10).
    clear_reauth(request)


def change_password(
    request: HttpRequest,
    *,
    current_password: str,
    new_password: str,
    new_password_confirm: str,
) -> None:
    """Troca a senha de quem está logado (RF05.4, ``PasswordChangeForm``).

    A sessão atual continua (CA-05.1); as demais sessões da conta caem, porque o
    hash de sessão muda com a senha. A senha nova precisa ser diferente da atual
    (CA-05.3). A senha atual errada conta no limite do login.

    Raises:
        ValidationError: conta sem senha, senha atual errada ou nova recusada.
        TooManyAttempts: senhas erradas demais.

    """
    user = cast(User, request.user)
    if not user.has_usable_password():
        raise ValidationError(NO_PASSWORD_MESSAGE, code="password_not_set")
    attempt = start_attempt("login", identifier=user.code, ip=client_ip(request))
    form = PasswordChangeForm(
        user,
        {
            "old_password": current_password,
            "new_password1": new_password,
            "new_password2": new_password_confirm,
        },
    )
    valid = form.is_valid()
    if "old_password" in form.errors:
        attempt.commit()
    else:
        attempt.release()
    if not valid:
        raise ValidationError(_password_errors(form))
    if user.check_password(new_password):
        raise ValidationError({"new_password": [SAME_PASSWORD_MESSAGE]})
    form.save(commit=False)
    # Só a senha: a instância da requisição não pode regravar o resto da conta.
    user.save(update_fields=["password", "updated_at"])
    update_session_auth_hash(request, user)
    # A confirmação feita com a senha antiga não vale para a nova.
    clear_reauth(request)


def _save_new_password(user: User, new_password: str, new_password_confirm: str) -> None:
    """``SetPasswordForm`` com os erros nos campos da API."""
    form: SetPasswordForm[User] = SetPasswordForm(
        user, {"new_password1": new_password, "new_password2": new_password_confirm}
    )
    if not form.is_valid():
        raise ValidationError(_password_errors(form))
    form.save()


def _password_errors(form: SetPasswordForm[User]) -> dict[str, list[str]]:
    """Erros dos formulários de senha do Django nos campos da API."""
    errors: dict[str, list[str]] = {}
    for name, field_errors in form.errors.as_data().items():
        for error in field_errors:
            if name == "old_password":
                field, messages = "current_password", [WRONG_PASSWORD_MESSAGE]
            else:
                # O form põe as regras de senha no campo de confirmação.
                mismatch = error.code == "password_mismatch"
                field = "new_password_confirm" if mismatch else "new_password"
                messages = error.messages
            errors.setdefault(field, []).extend(messages)
    return errors


def set_avatar(user: User, content: File[Any]) -> User:
    """Grava a foto, já regravada; a anterior sai do disco no commit (RF04.2).

    A linha da conta fica travada: dois envios ao mesmo tempo não deixam arquivo
    sem dono. Se a gravação falhar, o arquivo novo é apagado na hora.
    """
    written = ""
    try:
        with transaction.atomic():
            locked = _locked(user)
            previous = locked.avatar.name or ""
            locked.avatar.save(content.name or "", content, save=False)
            written = locked.avatar.name or ""
            locked.save(update_fields=["avatar", "updated_at"])
            delete_on_commit(locked.avatar.storage, previous)
    except Exception:
        if written:
            user.avatar.storage.delete(written)
        raise
    user.avatar = locked.avatar.name
    return user


def remove_avatar(user: User) -> User:
    """Tira a foto; o arquivo sai do disco no commit (CA-04.3). Sem foto, nada muda."""
    with transaction.atomic():
        locked = _locked(user)
        previous, storage = locked.avatar.name or "", locked.avatar.storage
        if previous:
            locked.avatar = None
            locked.save(update_fields=["avatar", "updated_at"])
            delete_on_commit(storage, previous)
    user.avatar = None
    return user


def delete_avatar_file(sender: type[User], instance: User, **kwargs: Any) -> None:
    """Sinal ``post_delete`` do ``User``: a foto some junto com a conta."""
    delete_on_commit(instance.avatar.storage, instance.avatar.name or "")


def _locked(user: User) -> User:
    """Trava a linha da conta até o fim da transação e a devolve."""
    return User.objects.select_for_update(no_key=True).get(pk=user.pk)


def _user_from_reset_link(uid: str, token: str) -> User | None:
    """Usuário do link, ou ``None`` se o link não vale (mais)."""
    try:
        user = User.objects.get(pk=urlsafe_base64_decode(uid).decode())
    except ValueError, OverflowError, User.DoesNotExist:
        return None
    return user if default_token_generator.check_token(user, token) else None
