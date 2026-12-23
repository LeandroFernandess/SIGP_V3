"""Superfície do django-allauth: só o que a SPA usa fica aberto."""

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse, JsonResponse

from accounts.services import has_recent_reauth
from base.exceptions import error_body

# Negar por padrão. O allauth publica também login, cadastro, redefinição e troca
# de senha e login por token, que seriam um segundo caminho sem o limite de
# tentativas (RF01.4), sem os validadores e o aceite do SIGP e sem a confirmação
# de identidade (§15.2). Um endpoint novo do allauth nasce fechado.
ALLAUTH_PATHS = frozenset(
    {
        "/_allauth/browser/v1/auth/provider/redirect",
        "/_allauth/browser/v1/account/providers",
        "/accounts/google/login/callback/",
        # Google simulado: a própria view responde 404 quando está desligado.
        "/accounts/google/simulado/autorizar/",
    }
)
ALLAUTH_PREFIXES = ("/_allauth/", "/accounts/")


class AllauthSurfaceMiddleware:
    """Responde 404 às rotas do allauth fora de :data:`ALLAUTH_PATHS`."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Guarda o próximo passo da requisição."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Confere o caminho antes de qualquer view."""
        path = request.path_info
        if path.startswith(ALLAUTH_PREFIXES) and path not in ALLAUTH_PATHS:
            return JsonResponse(error_body("not_found", "Não encontrado."), status=404)
        return self.get_response(request)


# Desvincular usa este caminho do allauth (RF01.5b, §15.2).
UNLINK_PATH = "/_allauth/browser/v1/account/providers"
REAUTH_REQUIRED_CODE = "reauth_required"
REAUTH_REQUIRED_DETAIL = "Confirme a sua identidade para continuar."


class ReauthGuardMiddleware:
    """Desvincular o Google exige a senha atual confirmada há pouco (RF01.5b).

    O vínculo é conferido no adapter, antes de o allauth gravar qualquer coisa; o
    desvínculo é uma rota do próprio allauth, e esta barreira o segura antes dela.
    Responde no envelope do allauth headless para a SPA traduzir o código.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Guarda o próximo passo da requisição."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Recusa o desvínculo sem a confirmação recente."""
        if (
            request.method == "DELETE"
            and request.path_info == UNLINK_PATH
            and request.user.is_authenticated
            # Sem senha, o allauth já recusa o desvínculo ("no_password").
            and request.user.has_usable_password()
            and not has_recent_reauth(request)
        ):
            return JsonResponse(
                {
                    "status": 403,
                    "errors": [{"code": REAUTH_REQUIRED_CODE, "message": REAUTH_REQUIRED_DETAIL}],
                },
                status=403,
            )
        return self.get_response(request)
