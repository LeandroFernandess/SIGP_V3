"""Views técnicas: healthcheck, página inicial da SPA e erros."""

import re
from pathlib import Path

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views import defaults
from django.views.csrf import csrf_failure as django_csrf_failure
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_safe

from base.exceptions import CSRF_DETAIL, SERVER_ERROR_DETAIL, error_body

MISSING_BUILD_MESSAGE = (
    "Build da interface não encontrado. Em desenvolvimento, acesse o Vite "
    "(http://localhost:5173) ou rode: npm run build --prefix frontend"
)

# Cookie gravado pela SPA ao trocar o tema. Só estes valores chegam ao HTML.
THEME_COOKIE = "sigp_theme"
THEMES = ("light", "dark")

_HTML_TAG = re.compile(rb"<html\b([^>]*)>", re.IGNORECASE)
_THEME_ATTRIBUTE = re.compile(rb'\s+data-theme="[^"]*"', re.IGNORECASE)


def resolve_theme(request: HttpRequest) -> str:
    """Tema da página: o salvo no usuário logado; sem sessão, o do cookie (RF04.3).

    O valor devolvido é sempre um dos itens de ``THEMES``; o conteúdo do cookie
    nunca é repassado.
    """
    if request.user.is_authenticated:
        saved = getattr(request.user, "theme", "")
    else:
        saved = request.COOKIES.get(THEME_COOKIE, "")
    return next((theme for theme in THEMES if theme == saved), THEMES[0])


def apply_theme(html: bytes, theme: str) -> bytes:
    """Grava ``data-theme`` na tag ``<html>``, sem script inline."""
    attribute = f' data-theme="{theme}"'.encode()
    return _HTML_TAG.sub(
        lambda match: b"<html" + attribute + _THEME_ATTRIBUTE.sub(b"", match[1]) + b">",
        html,
        count=1,
    )


@require_safe
def health(request: HttpRequest) -> JsonResponse:
    """Healthcheck. Não consulta dados de usuário (CA-RNF.3)."""
    return JsonResponse({"status": "ok"})


@require_safe
@never_cache
def spa_shell(request: HttpRequest) -> HttpResponse:
    """Entrega o ``index.html`` da SPA com o tema. Nunca é cacheado (PRD §16.5)."""
    try:
        html = Path(settings.SPA_INDEX_PATH).read_bytes()
    except FileNotFoundError:
        return HttpResponse(
            MISSING_BUILD_MESSAGE, status=503, content_type="text/plain; charset=utf-8"
        )
    return HttpResponse(
        apply_theme(html, resolve_theme(request)), content_type="text/html; charset=utf-8"
    )


@csrf_exempt  # não altera nada: só devolve 404 no formato da API
def api_not_found(request: HttpRequest) -> JsonResponse:
    """Rota inexistente sob ``/api/``."""
    return JsonResponse(error_body("not_found", "Não encontrado."), status=404)


def csrf_failure(request: HttpRequest, reason: str = "") -> HttpResponse:
    """``CSRF_FAILURE_VIEW``: nas rotas da API e do allauth, devolve o envelope de erro."""
    if request.path.startswith(("/api/", "/_allauth/")):
        return JsonResponse(error_body("csrf_failed", CSRF_DETAIL), status=403)
    return django_csrf_failure(request, reason=reason)


def server_error(request: HttpRequest) -> HttpResponse:
    """``handler500``: nas rotas da API, devolve o envelope sem detalhes técnicos."""
    if request.path.startswith("/api/"):
        return JsonResponse(error_body("server_error", SERVER_ERROR_DETAIL), status=500)
    return defaults.server_error(request)
