"""CodeBackend: login pelo código SIGP (D-03, CA-01.4, CA-01.4b)."""

from unittest import mock

from django.contrib.auth import authenticate
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.test import TestCase

from accounts.services import create_user_with_code
from base.tests.utils import TEST_PASSWORD, make_user, restart_user_code_sequence


class CodeBackendTests(TestCase):
    def setUp(self) -> None:
        restart_user_code_sequence(3)
        self.user = make_user("ana@example.com")

    def test_the_code_logs_in_ignoring_case_and_spaces(self) -> None:
        self.assertEqual(self.user.code, "SIGP03")
        for code in ("SIGP03", "sigp03", " Sigp03 "):
            with self.subTest(code=code):
                self.assertEqual(authenticate(code=code, password=TEST_PASSWORD), self.user)

    def test_accepts_the_username_argument_used_by_the_admin_form(self) -> None:
        self.assertEqual(authenticate(username="sigp03", password=TEST_PASSWORD), self.user)

    def test_the_email_is_not_a_login_identifier(self) -> None:
        self.assertIsNone(authenticate(code="ana@example.com", password=TEST_PASSWORD))
        self.assertIsNone(authenticate(email="ana@example.com", password=TEST_PASSWORD))

    def test_wrong_password_and_missing_data_are_refused(self) -> None:
        self.assertIsNone(authenticate(code="SIGP03", password="outra-senha-qualquer"))
        self.assertIsNone(authenticate(code="SIGP03"))
        self.assertIsNone(authenticate(password=TEST_PASSWORD))

    def test_inactive_account_is_refused(self) -> None:
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self.assertIsNone(authenticate(code="SIGP03", password=TEST_PASSWORD))

    def test_every_failure_costs_one_password_hash(self) -> None:
        """Contra timing attack: usuário inexistente custa o mesmo que senha errada."""
        create_user_with_code(email="g@example.com", password=None, full_name="G")
        cases = {
            "inexistente": "SIGP999",
            "e-mail": "ana@example.com",
            "senha errada": "SIGP03",
            "sem senha definida": "SIGP04",
        }
        for case, code in cases.items():
            with (
                self.subTest(case=case),
                mock.patch.object(
                    PBKDF2PasswordHasher,
                    "encode",
                    autospec=True,
                    side_effect=PBKDF2PasswordHasher.encode,
                ) as encode,
            ):
                self.assertIsNone(authenticate(code=code, password="senha-errada-000"))
                self.assertEqual(encode.call_count, 1)
