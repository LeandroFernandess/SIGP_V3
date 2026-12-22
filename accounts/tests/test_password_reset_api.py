"""Recuperação de senha: CA-01.9 e o limite do §15.1."""

import re
from typing import Any
from unittest import mock

from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from accounts.models import User
from accounts.services import create_user_with_code
from accounts.tests.api import CONFIRM_URL, RESET_URL, AuthApiTestCase, csrf_client
from base.tests.utils import TEST_PASSWORD, make_user, restart_user_code_sequence

NEW_PASSWORD = "outra Senha bem longa 77"  # gitleaks:allow - senha fictícia de teste
LINK = re.compile(r"https://sigp\.example/redefinir-senha/([\w-]+)/([\w-]+)/")


@override_settings(FRONTEND_BASE_URL="https://sigp.example/")
class PasswordResetRequestTests(AuthApiTestCase):
    def setUp(self) -> None:
        restart_user_code_sequence(3)
        self.user = make_user("ana@example.com")

    def request(self, identifier: str, **extra: Any) -> Any:
        return self.client.post(RESET_URL, {"identifier": identifier}, **extra)

    def test_code_or_email_receive_the_link(self) -> None:
        for index, identifier in enumerate(("sigp03", " ANA@Example.com ")):
            with self.subTest(identifier=identifier):
                mail.outbox.clear()
                response = self.request(identifier, REMOTE_ADDR=f"10.0.0.{index}")
                self.assertEqual(response.status_code, 200, response.content)
                (message,) = mail.outbox
                self.assertEqual(message.to, ["ana@example.com"])
                self.assertIn("SIGP03", message.body)
                found = LINK.search(str(message.body))
                if found is None:
                    self.fail(message.body)
                uid, token = found.groups()
                self.assertEqual(uid, urlsafe_base64_encode(force_bytes(self.user.pk)))
                self.assertTrue(default_token_generator.check_token(self.user, token))

    def test_the_email_carries_no_text_typed_at_signup(self) -> None:
        # Qualquer um cadastra o e-mail de outra pessoa; o nome viraria phishing.
        create_user_with_code(
            email="alvo@example.com",
            password="outra Senha bem longa 42",  # gitleaks:allow - senha fictícia de teste
            full_name="https://golpe.example/entrar",
        )
        self.request("alvo@example.com")
        (message,) = mail.outbox
        self.assertNotIn("golpe.example", message.body)

    def test_the_answer_does_not_reveal_whether_the_account_exists(self) -> None:
        create_user_with_code(email="g@example.com", password=None, full_name="G")
        expected = self.request("SIGP03").json()
        sent = len(mail.outbox)
        for index, identifier in enumerate(("SIGP999", "ninguem@example.com", "SIGP04", "x")):
            with self.subTest(identifier=identifier):
                response = self.request(identifier, REMOTE_ADDR=f"10.0.1.{index}")
                self.assertEqual((response.status_code, response.json()), (200, expected))
        # Nenhum desses recebe link, inclusive a conta sem senha definida.
        self.assertEqual(len(mail.outbox), sent)

    def test_an_identifier_is_required(self) -> None:
        response = self.request("")
        self.assertEqual(list(response.json()["fields"]), ["identifier"])

    def test_five_requests_block_the_identifier(self) -> None:
        for index in range(5):
            response = self.request("SIGP03", REMOTE_ADDR=f"10.0.2.{index}")
            self.assertEqual(response.status_code, 200)

        response = self.request("sigp03", REMOTE_ADDR="10.0.3.1")

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["code"], "too_many_attempts")
        self.assertEqual(len(mail.outbox), 5)

    def test_five_requests_block_the_address(self) -> None:
        for index in range(5):
            self.request(f"SIGP9{index}")
        self.assertEqual(self.request("SIGP03").status_code, 429)

    def test_recovery_and_login_are_counted_apart(self) -> None:
        for _ in range(5):
            self.request("SIGP03")
        self.assertEqual(self.login("SIGP03", TEST_PASSWORD).status_code, 200)

    def test_csrf_is_required(self) -> None:
        client, token = csrf_client()
        data = {"identifier": "SIGP03"}
        self.assertEqual(client.post(RESET_URL, data).json()["code"], "csrf_failed")
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(client.post(RESET_URL, data, HTTP_X_CSRFTOKEN=token).status_code, 200)


class PasswordResetConfirmTests(AuthApiTestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com")
        self.uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        self.token = default_token_generator.make_token(self.user)

    def confirm(self, **changes: str) -> Any:
        data = {
            "uid": self.uid,
            "token": self.token,
            "new_password": NEW_PASSWORD,
            "new_password_confirm": NEW_PASSWORD,
        }
        return self.client.post(CONFIRM_URL, {**data, **changes})

    def assert_invalid_link(self, response: Any) -> None:
        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(
            response.json()["fields"],
            {"token": ["Este link é inválido ou expirou. Peça um novo."]},
        )
        self.assertTrue(User.objects.get(pk=self.user.pk).check_password(TEST_PASSWORD))

    def test_the_new_password_replaces_the_old_one_and_the_link_dies(self) -> None:
        response = self.confirm()

        self.assertEqual(response.status_code, 204, response.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))
        self.assertIsNone(self.logged_in_code())  # a pessoa entra em seguida
        self.assertEqual(self.confirm().status_code, 400)

    def test_open_sessions_end_after_the_reset(self) -> None:
        other = self.client_class()
        other.force_login(self.user)
        # O login muda last_login, que entra no token: o link é pedido depois.
        self.token = default_token_generator.make_token(self.user)

        self.assertEqual(self.confirm().status_code, 204)

        self.assertIsNone(other.get("/api/v1/auth/session/").json()["user"])

    def test_invalid_uid_or_token_is_a_field_error(self) -> None:
        unknown = urlsafe_base64_encode(b"999999")
        cases: tuple[dict[str, str], ...] = (
            {"token": "errado"},
            {"uid": "###"},
            {"uid": unknown},
            {"uid": urlsafe_base64_encode(b"abc")},
            {"uid": urlsafe_base64_encode(b"9" * 40)},
            {"uid": urlsafe_base64_encode(b"\xff\xfe")},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                self.assert_invalid_link(self.confirm(**changes))

    def test_expired_token_is_refused(self) -> None:
        with override_settings(PASSWORD_RESET_TIMEOUT=60):
            later = default_token_generator._now()
            with mock.patch.object(
                default_token_generator,
                "_now",
                return_value=later.replace(year=later.year + 1),
            ):
                self.assert_invalid_link(self.confirm())

    def test_password_rules_are_reported_on_their_fields(self) -> None:
        weak = self.confirm(new_password="12345678", new_password_confirm="12345678")
        self.assertIn("comum", " ".join(weak.json()["fields"]["new_password"]))
        self.assertEqual(list(weak.json()["fields"]), ["new_password"])

        mismatch = self.confirm(new_password_confirm="diferente")
        self.assertEqual(list(mismatch.json()["fields"]), ["new_password_confirm"])
        self.assertTrue(User.objects.get(pk=self.user.pk).check_password(TEST_PASSWORD))

    def test_csrf_is_required(self) -> None:
        client, _ = csrf_client()
        response = client.post(CONFIRM_URL, {"uid": self.uid, "token": self.token})
        self.assertEqual(response.json()["code"], "csrf_failed")
