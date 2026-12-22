"""Login: CA-01.4, CA-01.4b, CA-01.5, CA-01.6 e reauth."""

import time
from typing import Any
from unittest import mock

from accounts.services import create_user_with_code
from accounts.tests.api import LOGIN_URL, REAUTH_URL, AuthApiTestCase, csrf_client
from base.tests.utils import TEST_PASSWORD, make_user, restart_user_code_sequence

GENERIC = {
    "code": "invalid_credentials",
    "detail": "Usuário ou senha incorretos.",
    "fields": {},
}
WRONG = "senha-errada-000"


class LoginTests(AuthApiTestCase):
    def setUp(self) -> None:
        restart_user_code_sequence(3)
        self.user = make_user("ana@example.com")

    def test_code_in_lowercase_logs_in(self) -> None:
        response = self.login("sigp03", TEST_PASSWORD)

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["user"]["code"], "SIGP03")
        self.assertEqual(self.logged_in_code(), "SIGP03")

    def test_every_refusal_answers_exactly_the_same(self) -> None:
        create_user_with_code(email="g@example.com", password=None, full_name="G")
        cases = {
            "e-mail no campo usuário": ("ana@example.com", TEST_PASSWORD),
            "usuário inexistente": ("SIGP999", TEST_PASSWORD),
            "senha errada": ("SIGP03", WRONG),
            "conta sem senha definida": ("SIGP04", TEST_PASSWORD),
        }
        for case, (username, password) in cases.items():
            with self.subTest(case=case):
                response = self.login(username, password)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), GENERIC)
        self.assertIsNone(self.logged_in_code())

    def test_missing_fields_are_reported_per_field(self) -> None:
        response = self.client.post(LOGIN_URL, {"username": ""})
        self.assertEqual(set(response.json()["fields"]), {"username", "password"})

    def test_csrf_is_required_even_without_a_session(self) -> None:
        client, token = csrf_client()
        data = {"username": "SIGP03", "password": TEST_PASSWORD}

        self.assertEqual(client.post(LOGIN_URL, data).json()["code"], "csrf_failed")
        self.assertEqual(client.post(LOGIN_URL, data, HTTP_X_CSRFTOKEN=token).status_code, 200)


class LoginLimitTests(AuthApiTestCase):
    """CA-01.6 e RF01.4."""

    def setUp(self) -> None:
        restart_user_code_sequence(3)
        self.user = make_user("ana@example.com")

    def assert_blocked(self, response: Any) -> None:
        self.assertEqual(response.status_code, 429, response.content)
        self.assertEqual(response.json()["code"], "too_many_attempts")
        self.assertIn("Aguarde 15 minutos", response.json()["detail"])

    def test_the_sixth_attempt_for_a_code_is_blocked_even_with_the_right_password(self) -> None:
        for index in range(5):
            response = self.login("SIGP03", WRONG, REMOTE_ADDR=f"10.0.0.{index}")
            self.assertEqual(response.json(), GENERIC)

        self.assert_blocked(self.login("sigp03", TEST_PASSWORD, REMOTE_ADDR="10.9.9.9"))
        self.assertIsNone(self.logged_in_code())

    def test_the_block_is_temporary(self) -> None:
        for _ in range(5):
            self.login("SIGP03", WRONG)
        later = time.time() + 15 * 60 + 1
        with mock.patch("accounts.attempts.time.time", return_value=later):
            self.assertEqual(self.login("SIGP03", TEST_PASSWORD).status_code, 200)

    def test_five_failures_from_one_address_block_it(self) -> None:
        for index in range(5):
            self.login(f"SIGP5{index}", WRONG)
        self.assert_blocked(self.login("SIGP03", TEST_PASSWORD))

    def test_a_forwarded_header_does_not_change_the_address_by_default(self) -> None:
        for index in range(5):
            self.login(f"SIGP5{index}", WRONG, HTTP_X_FORWARDED_FOR=f"203.0.113.{index}")
        self.assert_blocked(self.login("SIGP03", TEST_PASSWORD))

    def test_successful_logins_are_not_counted(self) -> None:
        for _ in range(8):
            self.assertEqual(self.login("SIGP03", TEST_PASSWORD).status_code, 200)


class ReauthTests(AuthApiTestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com")
        self.client.force_login(self.user)

    def reauth(self, password: str) -> Any:
        return self.client.post(REAUTH_URL, {"password": password})

    def test_the_right_password_is_recorded_in_the_session(self) -> None:
        before = int(time.time())

        response = self.reauth(TEST_PASSWORD)

        self.assertEqual(response.status_code, 204)
        self.assertGreaterEqual(self.client.session["reauth_at"], before)
        self.assertEqual(self.logged_in_code(), self.user.code)

    def test_wrong_password_is_a_field_error_and_keeps_the_session(self) -> None:
        response = self.reauth(WRONG)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["fields"], {"password": ["Senha incorreta."]})
        self.assertNotIn("reauth_at", self.client.session)
        self.assertEqual(self.logged_in_code(), self.user.code)

    def test_guessing_is_limited_like_the_login(self) -> None:
        for _ in range(5):
            self.reauth(WRONG)
        response = self.reauth(TEST_PASSWORD)
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("reauth_at", self.client.session)

    def test_without_a_session_it_is_401(self) -> None:
        self.assertEqual(
            self.client_class().post(REAUTH_URL, {"password": TEST_PASSWORD}).status_code, 401
        )

    def test_csrf_is_required(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)
        response = client.post(REAUTH_URL, {"password": TEST_PASSWORD})
        self.assertEqual(response.json()["code"], "csrf_failed")
