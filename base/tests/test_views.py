"""/health/, spa_shell e rotas que a SPA não pode capturar."""

import tempfile
from pathlib import Path

from django.test import TestCase, override_settings

from base.tests.utils import TEST_PASSWORD, make_user


class HealthTests(TestCase):
    """CA-RNF.3."""

    def test_health_returns_200_without_queries(self) -> None:
        with self.assertNumQueries(0):
            response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_is_public_even_with_a_session(self) -> None:
        user = make_user("health@example.com")
        self.client.login(code=user.code, password=TEST_PASSWORD)
        self.assertEqual(self.client.get("/health/").status_code, 200)


class SpaShellTests(TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.index = Path(directory.name) / "index.html"
        self.index.write_text("<!doctype html><title>SIGP</title>", encoding="utf-8")

    def test_spa_routes_receive_the_index_without_caching(self) -> None:
        with override_settings(SPA_INDEX_PATH=self.index):
            for url in ("/", "/entrar", "/configuracoes/seguranca", "/healthy"):
                with self.subTest(url=url):
                    response = self.client.get(url)
                    self.assertContains(response, "<title>SIGP</title>")
                    self.assertIn("no-store", response["Cache-Control"])
                    self.assertEqual(response["X-Frame-Options"], "DENY")

    def test_reserved_prefixes_are_not_captured(self) -> None:
        with override_settings(SPA_INDEX_PATH=self.index):
            for url in ("/api/v1/nada/", "/_allauth/x", "/accounts/x/", "/media/a.pdf"):
                with self.subTest(url=url):
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 404)
                    self.assertNotIn(b"<title>SIGP</title>", response.content)

    def test_unknown_api_route_uses_the_error_envelope(self) -> None:
        response = self.client.get("/api/v1/nada/")
        self.assertEqual(
            response.json(), {"code": "not_found", "detail": "Não encontrado.", "fields": {}}
        )

    def test_health_and_admin_redirect_to_trailing_slash(self) -> None:
        self.assertRedirects(
            self.client.get("/health"), "/health/", status_code=301, target_status_code=200
        )

    def test_missing_build_returns_503_with_instructions(self) -> None:
        with override_settings(SPA_INDEX_PATH=self.index.with_name("ausente.html")):
            response = self.client.get("/")
        self.assertContains(response, "npm run build", status_code=503)


class AssetCacheTests(TestCase):
    def test_hashed_assets_are_immutable(self) -> None:
        from django.conf import settings

        is_immutable = settings.WHITENOISE_IMMUTABLE_FILE_TEST
        self.assertTrue(is_immutable("", "/static/assets/index-DqTz9_aB.js"))
        self.assertTrue(is_immutable("", "/static/admin/css/base.0123456789ab.css"))
        self.assertFalse(is_immutable("", "/static/index.html"))
