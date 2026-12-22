"""Formato único de erro da API (PRD §11.2): ``{"code", "detail", "fields"}``."""

from collections.abc import Mapping
from typing import Any, TypedDict

from django.core.exceptions import NON_FIELD_ERRORS
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import exception_handler as drf_exception_handler

VALIDATION_DETAIL = "Verifique os campos informados."
CSRF_DETAIL = "Falha na verificação de segurança (CSRF). Recarregue a página e tente novamente."
SERVER_ERROR_DETAIL = "Erro interno. Tente novamente em instantes."


class ErrorBody(TypedDict):
    """Corpo de erro devolvido pela API."""

    code: str
    detail: str
    fields: dict[str, list[str]]


def error_body(code: str, detail: str, fields: dict[str, list[str]] | None = None) -> ErrorBody:
    """Monta o envelope de erro."""
    return {"code": code, "detail": detail, "fields": fields or {}}


def _flatten(detail: Any, prefix: str = "") -> dict[str, list[str]]:
    """Achata erros aninhados em chaves como ``items.0.name``."""
    if isinstance(detail, Mapping):
        items = list(detail.items())
    elif isinstance(detail, list) and any(isinstance(item, (Mapping, list)) for item in detail):
        items = list(enumerate(detail))
    else:
        messages = detail if isinstance(detail, list) else [detail]
        return {prefix: [str(message) for message in messages]} if messages else {}
    fields: dict[str, list[str]] = {}
    for key, value in items:
        fields.update(_flatten(value, f"{prefix}.{key}" if prefix else str(key)))
    return fields


def _validation_body(exc: exceptions.ValidationError) -> ErrorBody:
    detail = exc.detail
    if not isinstance(detail, Mapping):
        messages = " ".join(str(message) for message in detail)
        return error_body("validation_error", messages or VALIDATION_DETAIL)
    fields = _flatten(detail)
    general = fields.pop(api_settings.NON_FIELD_ERRORS_KEY, [])
    return error_body("validation_error", " ".join(general) or VALIDATION_DETAIL, fields)


def _service_validation_body(exc: DjangoValidationError) -> ErrorBody:
    """Monta o corpo de um ``ValidationError`` do Django levantado por um service."""
    if not hasattr(exc, "error_dict"):
        code = getattr(exc, "code", None) or "validation_error"
        return error_body(code, " ".join(exc.messages))
    fields = dict(exc.message_dict)
    general = fields.pop(NON_FIELD_ERRORS, [])
    return error_body("validation_error", " ".join(general) or VALIDATION_DETAIL, fields)


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """``EXCEPTION_HANDLER`` do DRF. Erros inesperados seguem para o ``handler500``."""
    if isinstance(exc, DjangoValidationError):
        return Response(_service_validation_body(exc), status=400)
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    response = drf_exception_handler(exc, context)
    if response is None or not isinstance(exc, exceptions.APIException):
        return response

    if isinstance(exc, exceptions.ValidationError):
        response.data = _validation_body(exc)
    elif str(exc.detail).startswith("CSRF Failed"):
        response.data = error_body("csrf_failed", CSRF_DETAIL)
    else:
        codes = exc.get_codes()
        code = codes if isinstance(codes, str) else exc.default_code
        response.data = error_body(code, str(exc.detail))
    return response
