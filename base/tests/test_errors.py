"""Formato único de erro da API (PRD §11.2)."""

from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.test import TestCase, override_settings
from django.urls import path
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIClient

from base.tests.utils import make_user


class SampleSerializer(serializers.Serializer):
    name = serializers.CharField()


@api_view(["POST"])
@permission_classes([AllowAny])
def validate_view(request: Request) -> Response:
    SampleSerializer(data=request.data).is_valid(raise_exception=True)
    return Response({})


@api_view(["POST"])
@permission_classes([AllowAny])
def validate_many_view(request: Request) -> Response:
    SampleSerializer(data=request.data, many=True).is_valid(raise_exception=True)
    return Response({})


@api_view(["GET"])
@permission_classes([AllowAny])
def service_error_view(request: Request) -> Response:
    raise DjangoValidationError("Regra de negócio violada.", code="business_rule")


@api_view(["GET"])
@permission_classes([AllowAny])
def service_field_error_view(request: Request) -> Response:
    raise DjangoValidationError({"name": ["Nome repetido."]})


@api_view(["GET"])
@permission_classes([AllowAny])
def crash_view(request: Request) -> Response:
    raise RuntimeError("detalhe técnico interno")


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def write_view(request: Request) -> Response:
    return Response({})


urlpatterns: list[Any] = [
    path("api/validate/", validate_view),
    path("api/validate-many/", validate_many_view),
    path("api/service/", service_error_view),
    path("api/service-field/", service_field_error_view),
    path("api/crash/", crash_view),
    path("api/write/", write_view),
]
handler500 = "base.views.server_error"


@override_settings(ROOT_URLCONF=__name__)
class ErrorEnvelopeTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()

    def test_validation_error_lists_fields_in_portuguese(self) -> None:
        response = self.client.post("/api/validate/", {})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "code": "validation_error",
                "detail": "Verifique os campos informados.",
                "fields": {"name": ["Este campo é obrigatório."]},
            },
        )

    def test_errors_of_a_list_payload_are_indexed_by_position(self) -> None:
        response = self.client.post("/api/validate-many/", [{"name": "ok"}, {}])
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Verifique os campos informados.")
        self.assertEqual(response.json()["fields"], {"1.name": ["Este campo é obrigatório."]})

    def test_django_validation_error_from_service_becomes_400(self) -> None:
        response = self.client.get("/api/service/")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {"code": "business_rule", "detail": "Regra de negócio violada.", "fields": {}},
        )

    def test_django_field_errors_from_service_are_kept_per_field(self) -> None:
        response = self.client.get("/api/service-field/")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["fields"], {"name": ["Nome repetido."]})

    def test_method_not_allowed_uses_envelope(self) -> None:
        response = self.client.get("/api/validate/")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.json()["code"], "method_not_allowed")
        self.assertEqual(response.json()["fields"], {})

    def test_missing_csrf_token_is_403_csrf_failed(self) -> None:
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(make_user("csrf@example.com"))
        response = client.post("/api/write/", {})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")
        self.assertIn("CSRF", response.json()["detail"])

    def test_unhandled_error_hides_technical_details(self) -> None:
        client = APIClient(raise_request_exception=False)
        with self.assertLogs("django.request", level="ERROR"):
            response = client.get("/api/crash/")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["code"], "server_error")
        self.assertNotIn("detalhe técnico", response.content.decode())
