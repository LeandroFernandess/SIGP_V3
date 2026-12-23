"""Regras do SIGP sobre o django-allauth (RF01.5, RF01.6, PRD §15.2)."""

import time
from typing import Any, Never, cast

from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.internal.userkit import filter_users_by_email
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.core.internal.httpkit import add_query_params
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.socialaccount.models import SocialAccount, SocialLogin
from allauth.socialaccount.providers.base.constants import AuthProcess
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponseRedirect

from accounts import services
from accounts.google_simulator import SimulatedGoogleSession
from accounts.models import EMAIL_TAKEN_MESSAGE, User
from accounts.providers import REAUTH_STATE_KEY
from accounts.services import create_user_with_code

# Marcadores que a SPA traduz (frontend: features/auth/google.ts).
EMAIL_IN_USE = "email_em_uso"
EMAIL_NOT_VERIFIED = "email_nao_verificado"
OTHER_ACCOUNT = "outra_conta"
STALE_CONFIRMATION = "confirmacao_antiga"
ALREADY_LINKED = "google_ja_vinculado"
REAUTH_REQUIRED = "confirmacao_necessaria"

# Quanto o relógio do Google pode estar adiantado em relação ao daqui.
CLOCK_SKEW_SECONDS = 60


def return_url() -> str:
    """Tela de retorno da SPA."""
    return f"{settings.FRONTEND_BASE_URL.rstrip('/')}/retorno-google"


def _leave(url: str, **params: str) -> Never:
    """Encerra o fluxo do allauth com um redirecionamento, sem tocar na sessão."""
    raise ImmediateHttpResponse(HttpResponseRedirect(add_query_params(url, params)))


def _is_recent_authentication(auth_time: object) -> bool:
    """Se o ``auth_time`` informado pelo Google vale como autenticação de agora."""
    # Vem do ``extra_data``: o tipo se confere antes da conta.
    if isinstance(auth_time, bool) or not isinstance(auth_time, int):
        return False
    now = time.time()
    return now - services.REAUTH_TIMEOUT_SECONDS <= auth_time <= now + CLOCK_SKEW_SECONDS


def _verified_email(sociallogin: SocialLogin) -> str:
    return next((item.email for item in sociallogin.email_addresses if item.verified), "")


def _email_in_use(email: str) -> bool:
    # O allauth também guarda endereços fora do User.
    return User.objects.filter(email__iexact=email).exists() or bool(filter_users_by_email(email))


def _full_name(sociallogin: SocialLogin, email: str) -> str:
    data = sociallogin.account.extra_data
    parts = (data.get("given_name"), data.get("family_name"))
    name = str(data.get("name") or " ".join(str(part) for part in parts if part)).strip()
    limit = cast(int, User._meta.get_field("full_name").max_length)
    return (name or email.partition("@")[0])[:limit]


class SigpAccountAdapter(DefaultAccountAdapter):
    """O cadastro local é só o de ``/api/v1/auth/signup/``."""

    def is_open_for_signup(self, request: HttpRequest) -> bool:
        """Fecha o cadastro por senha do allauth."""
        return False


class SigpSocialAccountAdapter(DefaultSocialAccountAdapter):
    """Cria as contas do Google e impede entradas indevidas."""

    def get_requests_session(self) -> Any:
        """Conexão com o Google; simulada em testes e no E2E."""
        if settings.GOOGLE_OAUTH_SIMULATED:
            return SimulatedGoogleSession()
        return super().get_requests_session()

    def is_open_for_signup(self, request: HttpRequest, sociallogin: SocialLogin) -> bool:
        """Quem entra pelo Google pela primeira vez ganha uma conta."""
        return True

    def is_auto_signup_allowed(self, request: HttpRequest, sociallogin: SocialLogin) -> bool:
        """Sem formulário: o modo headless do SIGP não tem tela de cadastro do allauth."""
        return True

    def pre_social_login(self, request: HttpRequest, sociallogin: SocialLogin) -> None:
        """Decide antes de o allauth abrir, trocar ou criar sessão."""
        process = sociallogin.state.get("process")
        next_url = str(sociallogin.state.get("next") or return_url())
        if request.user.is_authenticated:
            if process == AuthProcess.CONNECT:
                self._authorize_connect(request, sociallogin, next_url)
                return
            self._confirm_identity(request, sociallogin, next_url)
        if process == AuthProcess.CONNECT or sociallogin.is_existing:
            return
        email = _verified_email(sociallogin)
        if not email:
            _leave(return_url(), erro=EMAIL_NOT_VERIFIED)
        if _email_in_use(email):
            # RF01.6: nunca vincula nem entra pelo e-mail.
            _leave(return_url(), erro=EMAIL_IN_USE)

    def _authorize_connect(
        self, request: HttpRequest, sociallogin: SocialLogin, next_url: str
    ) -> None:
        """Vincular o Google numa sessão aberta exige a senha atual (RF01.5b)."""
        self._refuse_second_link(request, sociallogin, next_url)
        # Sem a confirmação, numa sessão esquecida aberta alguém ligaria o próprio
        # Google à conta e passaria a entrar sem a senha. Quem não tem senha não
        # tem o que confirmar: o allauth já recusa o vínculo que sobraria único.
        if cast(User, request.user).has_usable_password() and not services.has_recent_reauth(
            request
        ):
            _leave(next_url, erro=REAUTH_REQUIRED)

    def _refuse_second_link(
        self, request: HttpRequest, sociallogin: SocialLogin, next_url: str
    ) -> None:
        linked = SocialAccount.objects.filter(
            user=cast(User, request.user), provider=sociallogin.account.provider
        )
        if linked.exclude(uid=sociallogin.account.uid).exists():
            _leave(next_url, erro=ALREADY_LINKED)

    def _confirm_identity(
        self, request: HttpRequest, sociallogin: SocialLogin, next_url: str
    ) -> Never:
        """Fluxo com sessão aberta: só confirma que é a mesma conta (§15.2)."""
        if not (sociallogin.is_existing and sociallogin.user.pk == request.user.pk):
            _leave(next_url, erro=OTHER_ACCOUNT)
        # Fluxo aberto antes do login não pediu a autenticação de novo. E quem tem senha
        # confirma com ela (§15.3): o Google aceita a sessão que já está aberta.
        user = cast(User, request.user)
        if sociallogin.state.get(REAUTH_STATE_KEY) != user.pk or user.has_usable_password():
            _leave(next_url)
        auth_time = sociallogin.account.extra_data.get("auth_time")
        if auth_time is not None and not _is_recent_authentication(auth_time):
            _leave(next_url, erro=STALE_CONFIRMATION)
        services.record_reauth(request)
        _leave(next_url, reauth="ok")

    def populate_user(
        self, request: HttpRequest, sociallogin: SocialLogin, data: dict[str, Any]
    ) -> User:
        """Só nome e e-mail: o User não tem ``username`` nem primeiro nome."""
        user = cast(User, sociallogin.user)
        user.email = str(data.get("email") or "")
        user.full_name = _full_name(sociallogin, user.email)
        return user

    def save_user(self, request: HttpRequest, sociallogin: SocialLogin, form: Any = None) -> User:
        """Cria a conta pelo mesmo service dos outros caminhos, sem senha (RF02.6)."""
        email = _verified_email(sociallogin)
        try:
            with transaction.atomic():
                user = create_user_with_code(
                    email=email, password=None, full_name=_full_name(sociallogin, email)
                )
                sociallogin.user = user
                sociallogin.save(request)
        except IntegrityError:
            # Corrida: outra requisição criou a conta depois do pre_social_login.
            _leave(return_url(), erro=EMAIL_IN_USE)
        except ValidationError as error:
            if EMAIL_TAKEN_MESSAGE not in getattr(error, "message_dict", {}).get("email", []):
                raise
            _leave(return_url(), erro=EMAIL_IN_USE)
        services.mark_new_account(request, user)
        return user
