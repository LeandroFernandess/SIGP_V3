"""CA-RNF.8 (lado do backend): o schema.yml versionado está atualizado."""

import tempfile
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management import call_command
from django.test import SimpleTestCase, override_settings
from django.urls import path
from drf_spectacular.generators import SchemaGenerator
from rest_framework import serializers
from rest_framework.generics import RetrieveAPIView


class ProbeSerializer(serializers.Serializer):
    name = serializers.CharField()


class ProbeView(RetrieveAPIView):
    serializer_class = ProbeSerializer


urlpatterns: list[Any] = [path("api/probe/", ProbeView.as_view())]


@override_settings(ROOT_URLCONF=__name__)
class SchemaAuthTests(SimpleTestCase):
    def test_session_cookie_is_documented_as_the_auth_scheme(self) -> None:
        schema = SchemaGenerator().get_schema(request=None, public=True)
        self.assertEqual(
            schema["components"]["securitySchemes"],
            {"cookieAuth": {"type": "apiKey", "in": "cookie", "name": "sessionid"}},
        )
        self.assertEqual(schema["paths"]["/api/probe/"]["get"]["security"], [{"cookieAuth": []}])


class SchemaDriftTests(SimpleTestCase):
    def test_committed_schema_matches_the_code(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            generated = Path(directory) / "schema.yml"
            call_command("spectacular", file=str(generated), validate=True, fail_on_warn=True)
            self.assertEqual(
                generated.read_text(encoding="utf-8"),
                (Path(settings.BASE_DIR) / "schema.yml").read_text(encoding="utf-8"),
                "Rode: python manage.py spectacular --file schema.yml",
            )
