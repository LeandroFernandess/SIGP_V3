"""O allauth só atende o que a SPA usa: sem segundo caminho de login (RF01.3, RF01.4)."""

import time

from allauth.socialaccount import app_settings as social_settings
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import authenticate
from django.test import TestCase
from django.urls import URLPattern, URLResolver, get_resolver

from accounts.models import User
from accounts.services import REAUTH_SESSION_KEY
from accounts.tests.google import (
    CALLBACK_PATH,
    PROVIDERS_URL,
    REDIRECT_URL,
    SIMULATOR_PATH,
    GoogleTestCase,
)
from base.exceptions import CSRF_DETAIL
from base.tests.utils import TEST_PASSWORD, make_user

ALLOWED = {REDIRECT_URL, PROVIDERS_URL, CALLBACK_PATH, SIMULATOR_PATH}
BROWSER = "/_allauth/browser/v1"


def allauth_paths() -> set[str]:
    """Todos os caminhos fixos sob ``_allauth/`` e ``accounts/``."""

    def walk(patterns: list, prefix: str = ""):
        for pattern in patterns:
            route = prefix + str(pattern.pattern).lstrip("^").rstrip("$")
            if isinstance(pattern, URLResolver):
                yield from walk(pattern.url_patterns, route)
            elif isinstance(pattern, URLPattern):
                yield "/" + route

    return {
        path
        for path in walk(get_resolver().url_patterns)
        if path.startswith(("/_allauth/", "/accounts/"))
    }


class ClosedEndpointTests(TestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com")

    def assert_closed(self, path: str) -> None:
        for method in ("GET", "POST", "PUT", "PATCH", "DELETE"):
            with self.subTest(path=path, method=method):
                response = self.client.generic(method, path)
                self.assertEqual(response.status_code, 404)

    def test_every_other_allauth_route_answers_404(self) -> None:
        others = allauth_paths() - ALLOWED
        # O allauth realmente publica essas rotas: o bloqueio é o que as fecha.
        self.assertLessEqual(
            {
                f"{BROWSER}/auth/login",
                f"{BROWSER}/auth/signup",
                f"{BROWSER}/auth/password/request",
                f"{BROWSER}/account/password/change",
                f"{BROWSER}/account/email",
                f"{BROWSER}/auth/provider/token",
                f"{BROWSER}/auth/provider/signup",
                "/accounts/google/login/",
                "/accounts/google/login/token/",
            },
            others,
        )
        for path in sorted(others):
            self.assert_closed(path)

    def test_the_app_client_does_not_exist(self) -> None:
        self.assert_closed("/_allauth/app/v1/auth/login")

    def test_allauth_login_does_not_bypass_the_attempt_limit(self) -> None:
        for body in (
            {"username": self.user.code, "password": TEST_PASSWORD},
            {"email": self.user.email, "password": TEST_PASSWORD},
        ):
            with self.subTest(body=list(body)):
                response = self.client.post(
                    f"{BROWSER}/auth/login", body, content_type="application/json"
                )
                self.assertEqual(response.status_code, 404)
                self.assertNotIn("_auth_user_id", self.client.session)

    def test_allauth_signup_creates_no_account(self) -> None:
        response = self.client.post(
            f"{BROWSER}/auth/signup",
            {"email": "x@example.com", "password": "uma senha bem longa"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(User.objects.count(), 1)

    def test_the_email_is_not_a_login_identifier_in_any_backend(self) -> None:
        for credentials in (
            {"username": self.user.email},
            {"email": self.user.email},
            {"code": self.user.email},
        ):
            with self.subTest(credentials=list(credentials)):
                self.assertIsNone(authenticate(None, password=TEST_PASSWORD, **credentials))


class RedirectFormTests(GoogleTestCase):
    def test_the_form_requires_csrf(self) -> None:
        client = self.client_class(enforce_csrf_checks=True)
        data = {"provider": "google", "process": "login", "callback_url": "/retorno-google"}

        self.assertEqual(client.post(REDIRECT_URL, data).status_code, 403)

        client.get("/api/v1/auth/session/")
        data["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        self.assertEqual(client.post(REDIRECT_URL, data).status_code, 302)

    def test_an_external_callback_url_is_refused(self) -> None:
        data = {
            "provider": "google",
            "process": "login",
            "callback_url": "https://outro.example.net/x",
        }

        response = self.client.post(REDIRECT_URL, data)

        self.assertEqual(response.status_code, 302)
        self.assertNotIn("outro.example.net", response["Location"])


class CsrfEnvelopeTests(TestCase):
    """As rotas do allauth recusam CSRF no mesmo formato da API (PRD §11.2)."""

    def setUp(self) -> None:
        self.client = self.client_class(enforce_csrf_checks=True)

    def assert_csrf_failed(self, response) -> None:
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response["Content-Type"], "application/json")
        body = response.json()
        self.assertEqual(body["code"], "csrf_failed")
        self.assertEqual(body["detail"], CSRF_DETAIL)
        self.assertEqual(body["fields"], {})

    def test_unlinking_without_the_token(self) -> None:
        self.client.force_login(make_user("ana@example.com"))
        # Com a confirmação recente (RF01.5b), a recusa que chega é a do CSRF.
        session = self.client.session
        session[REAUTH_SESSION_KEY] = int(time.time())
        session.save()

        response = self.client.delete(
            PROVIDERS_URL,
            {"provider": "google", "account": "1"},
            content_type="application/json",
        )

        self.assert_csrf_failed(response)

    def test_the_redirect_form_without_the_token(self) -> None:
        data = {"provider": "google", "process": "login", "callback_url": "/retorno-google"}

        self.assert_csrf_failed(self.client.post(REDIRECT_URL, data))


class ConfigurationTests(TestCase):
    """PRD §15.2."""

    def test_only_google_with_the_approved_options(self) -> None:
        self.assertEqual(list(settings.SOCIALACCOUNT_PROVIDERS), ["google"])
        google = settings.SOCIALACCOUNT_PROVIDERS["google"]
        self.assertEqual(google["SCOPE"], ["profile", "email"])
        self.assertEqual(google["AUTH_PARAMS"], {"access_type": "online"})
        self.assertTrue(google["OAUTH_PKCE_ENABLED"])
        self.assertFalse(google["EMAIL_AUTHENTICATION"])
        self.assertFalse(social_settings.EMAIL_AUTHENTICATION)
        self.assertFalse(social_settings.EMAIL_AUTHENTICATION_AUTO_CONNECT)
        self.assertFalse(social_settings.STORE_TOKENS)
        self.assertTrue(settings.HEADLESS_ONLY)
        self.assertEqual(settings.HEADLESS_CLIENTS, ("browser",))

    def test_the_admin_registers_no_allauth_model(self) -> None:
        registered = {model._meta.app_label for model in admin.site._registry}

        self.assertFalse(registered & {"account", "socialaccount"})
