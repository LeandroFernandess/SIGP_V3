"""RF02: código sequencial e imutável."""

from django.test import TestCase

from accounts.models import User
from base.tests.utils import make_user, restart_user_code_sequence


class UserCodeTests(TestCase):
    def setUp(self) -> None:
        restart_user_code_sequence()

    def test_first_and_second_codes(self) -> None:
        """CA-02.1."""
        self.assertEqual(make_user("a@example.com").code, "SIGP01")
        self.assertEqual(make_user("b@example.com").code, "SIGP02")

    def test_code_after_99_keeps_counting(self) -> None:
        """CA-02.2."""
        restart_user_code_sequence(99)
        self.assertEqual(make_user("a@example.com").code, "SIGP99")
        self.assertEqual(make_user("b@example.com").code, "SIGP100")

    def test_manager_uses_the_same_sequence(self) -> None:
        user = User.objects.create_user(email="a@example.com", full_name="A")
        admin_user = User.objects.create_superuser(email="b@example.com", full_name="B")
        self.assertEqual((user.code, admin_user.code), ("SIGP01", "SIGP02"))
        self.assertTrue(admin_user.is_staff and admin_user.is_superuser)

    def test_save_does_not_change_the_code(self) -> None:
        """CA-02.4."""
        created = make_user("a@example.com")
        for user in (created, User.objects.get(pk=created.pk)):
            user.code = "SIGP77"
            user.full_name = "Novo Nome"
            user.save()
            self.assertEqual(user.code, "SIGP01")
            user.refresh_from_db()
            self.assertEqual((user.code, user.full_name), ("SIGP01", "Novo Nome"))

    def test_update_and_update_fields_do_not_change_the_code(self) -> None:
        """CA-02.4: caminhos do ORM que não passam pelo save() completo."""
        user = make_user("a@example.com")
        User.objects.filter(pk=user.pk).update(code="SIGP77")
        self.assertEqual(User.objects.get(pk=user.pk).code, "SIGP01", "update()")

        user.code = "SIGP88"
        user.save(update_fields=["code"])
        self.assertEqual(User.objects.get(pk=user.pk).code, "SIGP01", "update_fields")

    def test_deleted_numbers_are_not_reused(self) -> None:
        """CA-02.5."""
        make_user("a@example.com")
        make_user("b@example.com").delete()
        self.assertEqual(make_user("c@example.com").code, "SIGP03")

    def test_invalid_data_does_not_consume_a_number(self) -> None:
        with self.assertRaises(Exception):  # noqa: B017 - o tipo é testado em test_user_model
            make_user("sem-arroba")
        self.assertEqual(make_user("a@example.com").code, "SIGP01")
