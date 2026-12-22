"""Regras de senha e de duplicidade do único caminho de criação de usuários."""

from unittest import mock

from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User
from accounts.services import create_user_with_code
from base.tests.utils import make_user, restart_user_code_sequence


class PasswordOnCreationTests(TestCase):
    def setUp(self) -> None:
        restart_user_code_sequence()

    def create(self, password: str | None) -> User:
        return create_user_with_code(email="a@example.com", password=password, full_name="Ana")

    def test_empty_or_missing_password_is_unusable(self) -> None:
        for index, password in enumerate(("", None)):
            with self.subTest(password=password):
                user = create_user_with_code(
                    email=f"p{index}@example.com", password=password, full_name="Ana"
                )
                user.refresh_from_db()
                self.assertFalse(user.has_usable_password())
                self.assertFalse(user.check_password(""))

    def test_manager_does_not_store_a_usable_hash_for_an_empty_password(self) -> None:
        user = User.objects.create_user("m@example.com", "", full_name="Ana")
        self.assertFalse(user.has_usable_password())

    def test_weak_password_is_refused_before_a_code_is_consumed(self) -> None:
        with self.assertRaises(ValidationError) as raised:
            self.create("12345678")
        self.assertIn("password", raised.exception.message_dict)
        self.assertEqual(User.objects.count(), 0)
        self.assertEqual(make_user("b@example.com").code, "SIGP01")


class DuplicateEmailRaceTests(TestCase):
    def test_constraint_violation_becomes_a_field_error(self) -> None:
        make_user("ana@example.com")
        # Simula a corrida: a checagem prévia não vê a outra transação.
        with (
            mock.patch.object(User, "validate_constraints"),
            self.assertRaises(ValidationError) as raised,
        ):
            make_user("ANA@example.com")
        self.assertEqual(
            raised.exception.message_dict, {"email": ["Já existe uma conta com este e-mail."]}
        )
        self.assertEqual(User.objects.count(), 1)

    def test_duplicate_found_by_the_model_check_is_also_a_field_error(self) -> None:
        make_user("ana@example.com")
        with self.assertRaises(ValidationError) as raised:
            make_user("ANA@example.com")
        self.assertEqual(list(raised.exception.message_dict), ["email"])
