"""Views técnicas: healthcheck, página inicial da SPA e erros."""

from pathlib import Path

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views import defaults
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_safe

from base.exceptions import SERVER_ERROR_DETAIL, error_body

MISSING_BUILD_MESSAGE = (
    "Build da interface não encontrado. Em desenvolvimento, acesse o Vite "
    "(http://localhost:5173) ou rode: npm run build --prefix frontend"
)


@require_safe
def health(request: HttpRequest) -> JsonResponse:
    """Healthcheck. Não consulta dados de usuário (CA-RNF.3)."""
    return JsonResponse({"status": "ok"})


@require_safe
@never_cache
def spa_shell(request: HttpRequest) -> HttpResponse:
    """Entrega o ``index.html`` da SPA. Nunca é cacheado (PRD §16.5)."""
    try:
        html = Path(settings.SPA_INDEX_PATH).read_bytes()
    except FileNotFoundError:
        return HttpResponse(
            MISSING_BUILD_MESSAGE, status=503, content_type="text/plain; charset=utf-8"
        )
    return HttpResponse(html, content_type="text/html; charset=utf-8")


@csrf_exempt  # não altera nada: só devolve 404 no formato da API
def api_not_found(request: HttpRequest) -> JsonResponse:
    """Rota inexistente sob ``/api/``."""
    return JsonResponse(error_body("not_found", "Não encontrado."), status=404)


def server_error(request: HttpRequest) -> HttpResponse:
    """``handler500``: nas rotas da API, devolve o envelope sem detalhes técnicos."""
    if request.path.startswith("/api/"):
        return JsonResponse(error_body("server_error", SERVER_ERROR_DETAIL), status=500)
    return defaults.server_error(request)
