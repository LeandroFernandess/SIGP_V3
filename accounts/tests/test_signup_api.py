"""Cadastro local: CA-01.1, CA-01.2, CA-01.3 e CA-17.1."""

from typing import Any
from unittest import mock

from django.test import override_settings

from accounts.models import User
from accounts.tests.api import SIGNUP_URL, AuthApiTestCase, csrf_client
from base.tests.utils import make_user, restart_user_code_sequence

PASSWORD = "  uma Senha bem longa 42 "  # gitleaks:allow - senha fictícia de teste
TAKEN = "Já existe uma conta com este e-mail."


def payload(**changes: Any) -> dict[str, Any]:
    data = {
        "full_name": "Ana Souza",
        "email": "ana@example.com",
        "password": PASSWORD,
        "password_confirm": PASSWORD,
        "accept_privacy": True,
    }
    return {**data, **changes}


@override_settings(PRIVACY_POLICY_VERSION="2026-12")
class SignupTests(AuthApiTestCase):
    def setUp(self) -> None:
        restart_user_code_sequence(1)

    def signup(self, **changes: Any) -> Any:
        return self.client.post(SIGNUP_URL, payload(**changes))

    def assert_refused(self, field: str, message: str, **changes: Any) -> None:
        response = self.signup(**changes)
        self.assertEqual(response.status_code, 400, response.content)
        body = response.json()
        self.assertEqual(body["code"], "validation_error")
        self.assertIn(message, " ".join(body["fields"][field]))
        self.assertIsNone(self.logged_in_code())

    def test_creates_the_account_with_a_code_and_opens_the_session(self) -> None:
        response = self.signup()

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["user"]["code"], "SIGP01")
        self.assertFalse(response.json()["consent_required"])
        self.assertEqual(self.logged_in_code(), "SIGP01")
        user = User.objects.get()
        # A senha é guardada como foi digitada, com os espaços.
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_stores_the_accepted_policy_version_and_date(self) -> None:
        self.signup()
        user = User.objects.get()
        self.assertEqual(user.privacy_policy_version, "2026-12")
        self.assertIsNotNone(user.privacy_consented_at)

    def test_without_consent_it_is_refused(self) -> None:
        message = "Aceite a política de privacidade"
        self.assert_refused("accept_privacy", message, accept_privacy=False)
        data = payload()
        del data["accept_privacy"]
        response = self.client.post(SIGNUP_URL, data)
        self.assertIn(message, response.json()["fields"]["accept_privacy"][0])
        self.assertFalse(User.objects.exists())

    def test_email_already_used_in_any_case_is_a_field_error(self) -> None:
        make_user("ana@example.com")
        for email in ("ana@example.com", "ANA@Example.COM"):
            with self.subTest(email=email):
                self.assert_refused("email", TAKEN, email=email)
        self.assertEqual(User.objects.count(), 1)

    def test_email_taken_by_a_concurrent_signup_is_not_a_500(self) -> None:
        make_user("ana@example.com")
        with (
            mock.patch("accounts.serializers.email_is_taken", return_value=False),
            mock.patch.object(User, "validate_constraints"),
        ):
            self.assert_refused("email", TAKEN)
        self.assertEqual(User.objects.count(), 1)

    def test_weak_passwords_are_refused_by_the_native_validators(self) -> None:
        for password, message in (
            ("12345678", "comum"),
            ("abc", "curta"),
            ("Ana Souza 1", "parecida"),
        ):
            with self.subTest(password=password):
                self.assert_refused(
                    "password", message, password=password, password_confirm=password
                )
        self.assertFalse(User.objects.exists())

    def test_confirmation_must_match(self) -> None:
        self.assert_refused("password_confirm", "não conferem", password_confirm="outra")

    def test_every_required_field_is_reported(self) -> None:
        response = self.client.post(SIGNUP_URL, {})
        self.assertEqual(
            set(response.json()["fields"]),
            {"full_name", "email", "password", "password_confirm", "accept_privacy"},
        )

    def test_the_client_cannot_choose_code_or_privileges(self) -> None:
        self.signup(code="SIGP99", is_staff=True, is_superuser=True)
        user = User.objects.get()
        self.assertEqual((user.code, user.is_staff, user.is_superuser), ("SIGP01", False, False))

    def test_csrf_is_required_even_without_a_session(self) -> None:
        client, token = csrf_client()

        refused = client.post(SIGNUP_URL, payload())
        self.assertEqual(refused.status_code, 403)
        self.assertEqual(refused.json()["code"], "csrf_failed")
        self.assertFalse(User.objects.exists())

        accepted = client.post(SIGNUP_URL, payload(), HTTP_X_CSRFTOKEN=token)
        self.assertEqual(accepted.status_code, 201)
