"""Campos e restrições do User."""

from django.contrib import admin
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import User
from accounts.services import create_user_with_code
from base.tests.utils import make_user


class UserModelTests(TestCase):
    def test_defaults_and_identifiers(self) -> None:
        user = make_user("Ana@Example.COM", full_name="Ana Souza")
        self.assertEqual(User.USERNAME_FIELD, "code")
        self.assertEqual(user.email, "Ana@example.com")
        self.assertEqual(user.theme, User.Theme.LIGHT)
        self.assertIsNotNone(user.user_uuid)
        self.assertIsNone(user.onboarding_completed_at)
        self.assertIsNone(user.privacy_consented_at)
        self.assertEqual(user.get_full_name(), "Ana Souza")
        self.assertEqual(user.get_short_name(), "Ana")
        self.assertEqual(str(user), user.code)
        self.assertTrue(user.check_password("senha-de-teste-123"))

    def test_username_and_split_name_fields_do_not_exist(self) -> None:
        for name in ("username", "first_name", "last_name"):
            with self.subTest(name=name), self.assertRaises(FieldDoesNotExist):
                User._meta.get_field(name)

    def test_email_is_unique_ignoring_case(self) -> None:
        make_user("ana@example.com")
        with self.assertRaises(ValidationError):
            make_user("ANA@example.com")
        self.assertEqual(User.objects.count(), 1)

    def test_email_and_name_are_required(self) -> None:
        for email, name in (("", "Ana"), ("ana@example.com", "")):
            with self.subTest(email=email, name=name), self.assertRaises(ValidationError):
                create_user_with_code(email=email, password=None, full_name=name)

    def test_without_password_the_account_cannot_log_in_locally(self) -> None:
        user = create_user_with_code(email="g@example.com", password=None, full_name="G")
        self.assertFalse(user.has_usable_password())

    def test_database_rejects_a_user_created_without_a_code(self) -> None:
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create(email="x@example.com", full_name="X")

    def test_password_similar_to_the_name_or_email_is_rejected(self) -> None:
        user = User(email="contato@example.com", full_name="Mariana Albuquerque")
        for password in ("Albuquerque1", "contato@example.com"):
            with self.subTest(password=password), self.assertRaises(ValidationError):
                validate_password(password, user)

    def test_group_is_not_exposed_in_the_admin(self) -> None:
        self.assertFalse(admin.site.is_registered(Group))
