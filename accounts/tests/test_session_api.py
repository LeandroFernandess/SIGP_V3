"""GET session/, logout, expiração de 14 dias (D-12) e CA-01.10."""

from datetime import timedelta

from django.conf import settings
from django.contrib.sessions.models import Session
from django.test import override_settings
from django.utils import timezone

from accounts.tests.api import (
    LOGIN_URL,
    LOGOUT_URL,
    REAUTH_URL,
    SESSION_URL,
    AuthApiTestCase,
    csrf_client,
)
from base.tests.utils import TEST_PASSWORD, make_user

FOURTEEN_DAYS = 1_209_600


class SessionEndpointTests(AuthApiTestCase):
    @override_settings(BUILD_VERSION="abc123")
    def test_anonymous_visitor_gets_200_with_no_user_and_the_csrf_cookie(self) -> None:
        response = self.client.get(SESSION_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "user": None,
                "consent_required": False,
                "has_password": False,
                "reauth_recent": False,
                "show_code": False,
                "build_version": "abc123",
            },
        )
        self.assertIn("csrftoken", response.cookies)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertNotIn("sessionid", response.cookies)

    def test_logged_in_user_data_comes_from_the_session(self) -> None:
        user = make_user("ana@example.com", full_name="Ana Souza")
        self.client.force_login(user)

        body = self.client.get(SESSION_URL).json()

        self.assertEqual(
            body["user"],
            {
                "code": user.code,
                "full_name": "Ana Souza",
                "email": "ana@example.com",
                "onboarding_completed": False,
                "theme": "light",
                "avatar_url": None,
            },
        )

    @override_settings(PRIVACY_POLICY_VERSION="2027-01")
    def test_consent_is_required_when_the_accepted_version_is_not_the_current_one(self) -> None:
        cases = {"sem aceite": "", "versão antiga": "2026-12", "versão atual": "2027-01"}
        for index, (case, version) in enumerate(cases.items()):
            with self.subTest(case=case):
                self.client.force_login(
                    make_user(f"c{index}@example.com", privacy_policy_version=version)
                )
                body = self.client.get(SESSION_URL).json()
                self.assertEqual(body["consent_required"], version != "2027-01")


class SessionLifetimeTests(AuthApiTestCase):
    """D-12: 14 dias sem uso, renovados a cada uso, e ID novo no login."""

    def test_settings(self) -> None:
        self.assertEqual(settings.SESSION_COOKIE_AGE, FOURTEEN_DAYS)
        self.assertTrue(settings.SESSION_SAVE_EVERY_REQUEST)
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        self.assertEqual(settings.SESSION_COOKIE_SAMESITE, "Lax")

    def test_each_use_renews_the_fourteen_days(self) -> None:
        user = make_user("ana@example.com")
        response = self.login(user.code, TEST_PASSWORD)
        self.assertEqual(response.cookies["sessionid"]["max-age"], FOURTEEN_DAYS)
        Session.objects.update(expire_date=timezone.now() + timedelta(days=1))

        renewed = self.client.get(SESSION_URL)

        self.assertEqual(renewed.cookies["sessionid"]["max-age"], FOURTEEN_DAYS)
        remaining = Session.objects.get().expire_date - timezone.now()
        self.assertGreater(remaining, timedelta(days=13, hours=23))

    def test_the_session_id_changes_on_login(self) -> None:
        user = make_user("ana@example.com")
        session = self.client.session
        session["antes"] = 1
        session.save()
        self.client.cookies[settings.SESSION_COOKIE_NAME] = str(session.session_key)

        self.login(user.code, TEST_PASSWORD)

        new_key = self.client.cookies[settings.SESSION_COOKIE_NAME].value
        self.assertNotEqual(new_key, session.session_key)
        self.assertFalse(Session.objects.filter(session_key=session.session_key).exists())


class LogoutTests(AuthApiTestCase):
    """CA-01.10."""

    def setUp(self) -> None:
        self.user = make_user("ana@example.com")
        self.client, token = csrf_client()
        response = self.client.post(
            LOGIN_URL,
            {"username": self.user.code, "password": TEST_PASSWORD},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 200)

    def token(self) -> str:
        return self.client.cookies["csrftoken"].value

    def test_logout_without_csrf_is_refused_and_keeps_the_session(self) -> None:
        response = self.client.post(LOGOUT_URL)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")
        self.assertEqual(self.logged_in_code(), self.user.code)

    def test_logout_with_csrf_ends_the_session_everywhere(self) -> None:
        other_tab = self.client_class()
        other_tab.cookies.load(self.client.cookies.output(header="", sep=";"))

        self.assertEqual(other_tab.get(SESSION_URL).json()["user"]["code"], self.user.code)

        response = self.client.post(LOGOUT_URL, HTTP_X_CSRFTOKEN=self.token())

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Session.objects.exists())
        self.assertIsNone(other_tab.get(SESSION_URL).json()["user"])
        self.assertEqual(other_tab.post(REAUTH_URL, {"password": "x"}).status_code, 401)

    def test_logout_without_a_session_is_401(self) -> None:
        self.assertEqual(self.client_class().post(LOGOUT_URL).status_code, 401)
