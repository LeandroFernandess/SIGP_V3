"""Provedor Google do SIGP (PRD §15.2): o do allauth, com três diferenças.

1. Com a sessão aberta, o fluxo de login é uma confirmação de identidade: pede o
   login de novo e marca no estado quem pediu. Vincular não pede nada disso.
2. O perfil vem do endpoint ``userinfo``, na conexão direta com o Google. O
   ``id_token`` só fornece o ``auth_time``, sem precisar do PyJWT.
3. Em testes e no E2E, o lado externo é o Google simulado.
"""

import base64
import json
from typing import Any

from allauth.core.internal.httpkit import add_query_params
from allauth.socialaccount.models import SocialLogin, SocialToken
from allauth.socialaccount.providers.base.constants import AuthProcess
from allauth.socialaccount.providers.google.provider import GoogleProvider
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.views import OAuth2CallbackView
from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.urls import reverse

from accounts.models import User

# Chave, no estado do OAuth, de quem abriu o fluxo já logado.
REAUTH_STATE_KEY = "sigp_reauth_user"
# Marcador para a SPA (frontend: features/auth/google.ts): já há outro vínculo.
ALREADY_LINKED = "google_ja_vinculado"
# Pede ao Google o momento da autenticação. Ele só responde para apps publicados e
# verificados com "Session age claims" ligado.
AUTH_TIME_CLAIMS = json.dumps({"id_token": {"auth_time": {"essential": True}}})


def id_token_auth_time(id_token: object) -> int | None:
    """``auth_time`` do ``id_token``, se houver.

    A assinatura não é conferida: o token chega do próprio Google, na resposta à
    troca do código, por TLS (OpenID Connect Core 3.1.3.7).
    """
    if not isinstance(id_token, str):
        return None
    try:
        payload = id_token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        value = claims["auth_time"]
    except IndexError, KeyError, TypeError, ValueError:
        return None
    # ``bool`` é subclasse de ``int``.
    return value if isinstance(value, int) and not isinstance(value, bool) else None


class SigpGoogleOAuth2Adapter(GoogleOAuth2Adapter):
    """Lê o perfil do ``userinfo``."""

    def complete_login(
        self, request: HttpRequest, app: Any, token: SocialToken, **kwargs: Any
    ) -> SocialLogin:
        """Monta o login social a partir da resposta do ``userinfo``."""
        data = self._fetch_user_info(token.token)
        auth_time = id_token_auth_time(kwargs["response"].get("id_token"))
        if auth_time is not None:
            data["auth_time"] = auth_time
        return self.get_provider().sociallogin_from_response(request, data)


class SigpGoogleProvider(GoogleProvider):
    """Provedor ``google``, o único do SIGP."""

    oauth2_adapter_class = SigpGoogleOAuth2Adapter
    # O allauth.urls inclui o ``urls`` do pacote do provider. Sem isto, o pacote
    # seria ``accounts`` e a API inteira apareceria também sob /accounts/.
    package = GoogleProvider.__module__.rpartition(".")[0]

    def get_oauth2_adapter(self, request: HttpRequest) -> SigpGoogleOAuth2Adapter:
        """Com o simulador ligado, a autorização fica no próprio servidor."""
        adapter: SigpGoogleOAuth2Adapter = super().get_oauth2_adapter(request)
        if settings.GOOGLE_OAUTH_SIMULATED:
            adapter.authorize_url = reverse("google-simulado-autorizar")
        return adapter

    def redirect(
        self,
        request: HttpRequest,
        process: str,
        next_url: str | None = None,
        data: Any = None,
        **kwargs: Any,
    ) -> HttpResponse:
        """Só a confirmação de identidade pede a autenticação de novo ao Google."""
        if request.user.is_authenticated and process == AuthProcess.LOGIN:
            params = kwargs.get("auth_params") or self.get_auth_params()
            kwargs["auth_params"] = params | {"prompt": "login", "claims": AUTH_TIME_CLAIMS}
        response: HttpResponse = super().redirect(request, process, next_url, data, **kwargs)
        return response

    def stash_redirect_state(
        self,
        request: HttpRequest,
        process: str,
        next_url: str | None = None,
        data: Any = None,
        state_id: str | None = None,
        **kwargs: Any,
    ) -> str:
        """Guarda na sessão quem abriu uma confirmação de identidade."""
        if request.user.is_authenticated and process == AuthProcess.LOGIN:
            kwargs[REAUTH_STATE_KEY] = request.user.pk
        state: str = super().stash_redirect_state(
            request, process, next_url, data, state_id, **kwargs
        )
        return state

    def _on_login_processed(self, request: HttpRequest, sociallogin: SocialLogin) -> None:
        """Avisa a SPA de que o vínculo deu certo (o erro vem pelo allauth)."""
        if sociallogin.state.get("process") == AuthProcess.CONNECT:
            sociallogin.state["next"] = add_query_params(
                sociallogin.state["next"], {"google": "vinculado"}
            )


_callback_view = OAuth2CallbackView.adapter_view(SigpGoogleOAuth2Adapter)


def google_callback(request: HttpRequest) -> HttpResponse:
    """``/accounts/google/login/callback/``, o retorno do Google."""
    if not request.user.is_authenticated:
        return _callback_view(request)
    # Dois vínculos simultâneos na mesma sessão passariam juntos pela checagem de
    # vínculo único (caixa e depois grava). Travar a linha de quem está logado até o
    # fim do callback faz o segundo esperar e enxergar o vínculo que o primeiro
    # gravou. O índice único do banco é a rede de segurança se ainda assim escapar.
    with transaction.atomic():
        User.objects.select_for_update().filter(pk=request.user.pk).first()
        try:
            # Ponto de retorno: se a gravação for recusada pelo índice, a transação
            # de fora continua utilizável para montar a resposta.
            with transaction.atomic():
                return _callback_view(request)
        except IntegrityError:
            url = f"{settings.FRONTEND_BASE_URL.rstrip('/')}/retorno-google"
            return HttpResponseRedirect(add_query_params(url, {"erro": ALREADY_LINKED}))


provider_classes = [SigpGoogleProvider]
