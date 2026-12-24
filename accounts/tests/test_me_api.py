"""``/api/v1/me/``: perfil (RF05.1, CA-05.2)."""

from typing import Any
from unittest import mock

from allauth.account.models import EmailAddress
from django.core.cache import cache
from django.db import IntegrityError

from accounts.models import EMAIL_CONSTRAINT, EMAIL_TAKEN_MESSAGE, User
from accounts.tests.api import AuthApiTestCase, csrf_client
from accounts.tests.google import GoogleTestCase, identity
from base.tests.utils import TEST_PASSWORD, make_user

URL = "/api/v1/me/"
WRONG = "Senha atual incorreta."


class ProfileTests(AuthApiTestCase):
    def setUp(self) -> None:
        cache.clear()
        self.user = make_user("ana@example.com", full_name="Ana Souza")
        self.client.force_login(self.user)

    def patch(self, **body: Any) -> Any:
        return self.client.patch(URL, body, format="json")

    def reload(self) -> User:
        return User.objects.get(pk=self.user.pk)

    def test_shows_code_name_email_theme_and_photo_only(self) -> None:
        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "code": self.user.code,
                "full_name": "Ana Souza",
                "email": "ana@example.com",
                "theme": "light",
                "avatar_url": None,
            },
        )

    def test_requires_a_session(self) -> None:
        self.client.logout()
        for method in ("get", "patch"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(URL, {}, format="json")
                self.assertEqual(response.status_code, 401)

    def test_the_code_in_the_body_is_ignored(self) -> None:
        response = self.patch(code="SIGP999", full_name="Ana B.")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["code"], self.user.code)
        self.assertEqual(self.reload().code, self.user.code)
        self.assertEqual(self.reload().full_name, "Ana B.")

    def test_the_name_needs_no_password_and_cannot_be_empty(self) -> None:
        self.assertEqual(self.patch(full_name="  Ana Beatriz  ").status_code, 200)
        self.assertEqual(self.reload().full_name, "Ana Beatriz")
        for value in ("", "   ", "x" * 151, None):
            with self.subTest(value=value):
                response = self.patch(full_name=value)
                self.assertEqual(response.status_code, 400)
                self.assertIn("full_name", response.json()["fields"])

    def test_a_new_email_needs_the_current_password(self) -> None:
        for body in ({}, {"current_password": ""}, {"current_password": "errada-123"}):
            with self.subTest(body=body):
                response = self.patch(email="nova@example.com", full_name="Outra", **body)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["fields"], {"current_password": [WRONG]})
                self.assertEqual(self.reload().email, "ana@example.com")
                self.assertEqual(self.reload().full_name, "Ana Souza")

    def test_with_the_right_password_the_email_changes_and_the_session_stays(self) -> None:
        response = self.patch(email="Nova@EXAMPLE.com", current_password=TEST_PASSWORD)

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["email"], "Nova@example.com")
        self.assertEqual(self.reload().email, "Nova@example.com")
        self.assertEqual(self.logged_in_code(), self.user.code)
        self.assertFalse(EmailAddress.objects.exists())

    def test_sending_the_current_email_asks_for_nothing(self) -> None:
        response = self.patch(email="ana@example.com", full_name="Ana")

        self.assertEqual(response.status_code, 200, response.content)

    def test_an_email_of_another_account_is_refused_in_any_case(self) -> None:
        make_user("bruno@example.com")

        response = self.patch(email="BRUNO@Example.com", current_password=TEST_PASSWORD)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["fields"], {"email": [EMAIL_TAKEN_MESSAGE]})
        self.assertEqual(self.reload().email, "ana@example.com")

    def test_the_own_email_in_another_case_is_not_a_duplicate(self) -> None:
        response = self.patch(email="ANA@example.com", current_password=TEST_PASSWORD)

        self.assertEqual(response.status_code, 200, response.content)

    def test_an_invalid_email_is_refused_on_its_field(self) -> None:
        response = self.patch(email="isto-não", current_password=TEST_PASSWORD)

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json()["fields"])

    def test_a_concurrent_signup_with_the_same_email_is_reported_on_the_field(self) -> None:
        class Cause(Exception):
            diag = mock.Mock(constraint_name=EMAIL_CONSTRAINT)

        error = IntegrityError("duplicado")
        error.__cause__ = Cause()
        with mock.patch.object(User, "save", side_effect=error):
            response = self.patch(email="nova@example.com", current_password=TEST_PASSWORD)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["fields"], {"email": [EMAIL_TAKEN_MESSAGE]})

    def test_wrong_passwords_count_on_the_login_limit(self) -> None:
        for _ in range(5):
            self.patch(email="nova@example.com", current_password="errada-123")

        response = self.patch(email="nova@example.com", current_password=TEST_PASSWORD)

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["code"], "too_many_attempts")
        self.assertEqual(self.reload().email, "ana@example.com")

    def test_writing_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.patch(URL, {"full_name": "x"}, format="json")

        self.assertEqual(response.json()["code"], "csrf_failed")

    def test_the_allauth_address_follows_the_new_email(self) -> None:
        EmailAddress.objects.create(
            user=self.user, email="ana@example.com", primary=True, verified=True
        )
        other = make_user("bruno@example.com")
        EmailAddress.objects.create(user=other, email="bruno@example.com", primary=True)

        self.patch(email="Nova@example.com", current_password=TEST_PASSWORD)

        self.assertEqual(
            list(
                EmailAddress.objects.filter(user=self.user).values_list(
                    "email", "primary", "verified"
                )
            ),
            [("nova@example.com", True, False)],
        )
        self.assertEqual(EmailAddress.objects.get(user=other).email, "bruno@example.com")


class GoogleProfileTests(GoogleTestCase):
    def test_an_account_without_password_changes_the_email_and_keeps_google(self) -> None:
        user = self.sign_up_with_google("maria@example.com")

        response = self.client.patch(
            URL, {"email": "maria.nova@example.com"}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(User.objects.get(pk=user.pk).email, "maria.nova@example.com")
        self.assertEqual(
            list(EmailAddress.objects.values_list("email", "verified")),
            [("maria.nova@example.com", False)],
        )
        # O vínculo é pela conta Google, não pelo e-mail: continua entrando na mesma conta.
        self.client.post("/api/v1/auth/logout/")
        self.google(identity("maria@example.com"))
        self.assertEqual(self.current_code(), user.code)
