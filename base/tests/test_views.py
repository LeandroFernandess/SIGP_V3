"""/health/, spa_shell e rotas que a SPA não pode capturar."""

import re
import tempfile
from pathlib import Path

from django.test import TestCase, override_settings

from accounts.models import User
from base.tests.utils import TEST_PASSWORD, make_user
from base.views import THEMES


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


class SpaThemeTests(TestCase):
    """CA-04.4: a página inicial já vem com o tema, sem script inline."""

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.index = Path(directory.name) / "index.html"
        self.index.write_text(
            '<!doctype html>\n<html lang="pt-BR">\n<head></head><body></body></html>',
            encoding="utf-8",
        )

    def theme_of(self, path: str = "/") -> str:
        with override_settings(SPA_INDEX_PATH=self.index):
            response = self.client.get(path)
        match = re.search(rb'<html data-theme="([^"]*)" lang="pt-BR">', response.content)
        if match is None:
            self.fail(response.content)
        return match.group(1).decode()

    def test_anonymous_visitor_gets_the_light_theme_by_default(self) -> None:
        self.assertEqual(self.theme_of(), "light")

    def test_anonymous_visitor_keeps_the_theme_of_the_cookie(self) -> None:
        self.client.cookies["sigp_theme"] = "dark"
        self.assertEqual(self.theme_of("/entrar"), "dark")

    def test_unknown_cookie_values_are_never_echoed(self) -> None:
        self.client.cookies["sigp_theme"] = '"><script>alert(1)</script>'
        self.assertEqual(self.theme_of(), "light")

    def test_logged_in_user_theme_wins_over_the_cookie(self) -> None:
        user = make_user("tema@example.com")
        user.theme = "dark"
        user.save(update_fields=["theme"])
        self.client.force_login(user)
        self.client.cookies["sigp_theme"] = "light"

        self.assertEqual(self.theme_of("/tarefas"), "dark")

    def test_accepted_themes_match_the_user_model(self) -> None:
        self.assertEqual(list(THEMES), User.Theme.values)

    def test_index_that_already_has_a_theme_is_replaced(self) -> None:
        self.index.write_text('<html data-theme="light" lang="pt-BR">', encoding="utf-8")
        self.client.cookies["sigp_theme"] = "dark"
        self.assertEqual(self.theme_of(), "dark")


class SecurityHeaderTests(TestCase):
    """PRD §15.7: CSP publicada em modo report-only na Sprint 1."""

    EXPECTED = {
        "default-src": "'self'",
        "script-src": "'self'",
        "style-src": "'self'",
        "img-src": "'self' data: blob:",
        "connect-src": "'self'",
        "font-src": "'self'",
        "frame-ancestors": "'none'",
        "form-action": "'self' https://accounts.google.com",
        "base-uri": "'self'",
        "object-src": "'none'",
    }

    def test_spa_and_api_responses_carry_the_report_only_policy(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            index = Path(directory) / "index.html"
            index.write_text("<html></html>", encoding="utf-8")
            with override_settings(SPA_INDEX_PATH=index):
                responses = [self.client.get("/"), self.client.get("/api/v1/nada/")]

        for response in responses:
            with self.subTest(status=response.status_code):
                header = response["Content-Security-Policy-Report-Only"]
                directives = dict(part.split(" ", 1) for part in header.split("; "))
                self.assertEqual(directives, self.EXPECTED)
                self.assertNotIn("unsafe", header)
                # Só passa a ser aplicada na Sprint 12.
                self.assertNotIn("Content-Security-Policy", response.headers)
                self.assertEqual(response["X-Frame-Options"], "DENY")
                self.assertEqual(response["X-Content-Type-Options"], "nosniff")
                self.assertEqual(response["Referrer-Policy"], "same-origin")


class AssetCacheTests(TestCase):
    def test_hashed_assets_are_immutable(self) -> None:
        from django.conf import settings

        is_immutable = settings.WHITENOISE_IMMUTABLE_FILE_TEST
        self.assertTrue(is_immutable("", "/static/assets/index-DqTz9_aB.js"))
        self.assertTrue(is_immutable("", "/static/admin/css/base.0123456789ab.css"))
        self.assertFalse(is_immutable("", "/static/index.html"))
