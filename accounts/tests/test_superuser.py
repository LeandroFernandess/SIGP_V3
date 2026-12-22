"""CA-02.7: o primeiro usuário é o superusuário SIGP01."""

import os
from io import StringIO
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase

from accounts.models import User
from base.tests.utils import make_user, restart_user_code_sequence

COMMAND = "accounts.management.commands.createsuperuser"
PASSWORD = "uma-Senha-bem-longa-42"  # gitleaks:allow - senha fictícia de teste


class CreateSuperuserTests(TestCase):
    def setUp(self) -> None:
        restart_user_code_sequence()

    def test_noinput_creates_sigp01_and_check_first_user_passes(self) -> None:
        output = StringIO()
        with mock.patch.dict(os.environ, {"DJANGO_SUPERUSER_PASSWORD": PASSWORD}):
            call_command(
                "createsuperuser",
                "--noinput",
                "--email=autor@example.com",
                "--full-name=Autor",
                stdout=output,
            )
        user = User.objects.get()
        self.assertEqual(user.code, "SIGP01")
        self.assertTrue(user.is_superuser and user.is_staff)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertIn("SIGP01", output.getvalue())

        check = StringIO()
        call_command("check_first_user", stdout=check)
        self.assertIn("SIGP01", check.getvalue())

    def test_interactive_asks_for_email_name_and_password_but_not_code(self) -> None:
        with (
            mock.patch("builtins.input", side_effect=["autor@example.com", "Autor"]) as ask,
            mock.patch(f"{COMMAND}.getpass.getpass", side_effect=[PASSWORD, PASSWORD]),
        ):
            call_command("createsuperuser", stdout=StringIO())
        self.assertEqual(ask.call_count, 2)
        self.assertEqual(User.objects.get().code, "SIGP01")

    def test_interactive_repeats_after_mismatched_or_weak_password(self) -> None:
        errors = StringIO()
        with (
            mock.patch("builtins.input", side_effect=["autor@example.com", "Autor"]),
            mock.patch(
                f"{COMMAND}.getpass.getpass",
                side_effect=[PASSWORD, "outra", "123", "123", PASSWORD, PASSWORD],
            ),
        ):
            call_command("createsuperuser", stdout=StringIO(), stderr=errors)
        self.assertIn("não conferem", errors.getvalue())
        self.assertIn("curta", errors.getvalue())
        self.assertTrue(User.objects.get().check_password(PASSWORD))

    def noinput(self, password: str) -> None:
        with mock.patch.dict(os.environ, {"DJANGO_SUPERUSER_PASSWORD": password}):
            call_command(
                "createsuperuser",
                "--noinput",
                "--email=autor@example.com",
                "--full-name=Autor",
                stdout=StringIO(),
            )

    def test_noinput_with_an_empty_password_fails_and_creates_nothing(self) -> None:
        with self.assertRaisesMessage(CommandError, "DJANGO_SUPERUSER_PASSWORD está vazia"):
            self.noinput("")
        self.assertFalse(User.objects.exists())
        self.assertEqual(make_user("a@example.com").code, "SIGP01")

    def test_noinput_with_a_weak_password_fails_and_creates_nothing(self) -> None:
        with self.assertRaisesMessage(CommandError, "curta"):
            self.noinput("123")
        self.assertFalse(User.objects.exists())

    def test_noinput_without_the_variable_creates_an_account_without_password(self) -> None:
        with mock.patch.dict(os.environ):
            os.environ.pop("DJANGO_SUPERUSER_PASSWORD", None)
            call_command(
                "createsuperuser",
                "--noinput",
                "--email=autor@example.com",
                "--full-name=Autor",
                stdout=StringIO(),
            )
        self.assertFalse(User.objects.get().has_usable_password())

    def test_noinput_without_email_fails_without_consuming_a_code(self) -> None:
        with self.assertRaises(CommandError):
            call_command("createsuperuser", "--noinput", "--full-name=Autor", stdout=StringIO())
        self.assertEqual(make_user("a@example.com").code, "SIGP01")

    def test_check_first_user_fails_without_sigp01(self) -> None:
        with self.assertRaisesMessage(CommandError, "SIGP01"):
            call_command("check_first_user", stdout=StringIO())

    def test_check_first_user_fails_when_sigp01_is_not_superuser(self) -> None:
        make_user("comum@example.com")
        with self.assertRaisesMessage(CommandError, "não é superusuário"):
            call_command("check_first_user", stdout=StringIO())
