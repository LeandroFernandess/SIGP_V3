"""Middlewares do projeto."""

from collections.abc import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse

from base.exceptions import error_body


class RequestSizeLimitMiddleware:
    """Recusa, sem ler o corpo, um envio maior que ``UPLOAD_MAX_REQUEST_BYTES``.

    O Django não limita o tamanho dos arquivos de um multipart
    (``DATA_UPLOAD_MAX_MEMORY_SIZE`` não os conta). Em produção o Traefik aplica o
    mesmo teto antes (PRD §15.4). Sem ``Content-Length``, o WSGI do Django não lê
    corpo nenhum.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Guarda o próximo da cadeia."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Responde 413 no formato da API quando o envio passa do teto."""
        try:
            length = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        limit = settings.UPLOAD_MAX_REQUEST_BYTES
        if length <= limit:
            return self.get_response(request)
        detail = f"O envio é grande demais. O máximo por vez é {limit // (1024 * 1024)} MB."
        if request.path.startswith(("/api/", "/_allauth/")):
            return JsonResponse(error_body("request_too_large", detail), status=413)
        return HttpResponse(detail, status=413, content_type="text/plain; charset=utf-8")
