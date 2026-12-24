"""Trava de escrita das seções: quem grava espera a desativação, e vice-versa."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from base.tests.utils import make_user
from sections import services
from sections.models import SectionPreference


class SectionWriteTests(TestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com", onboarding_completed_at=timezone.now())
        services.set_enabled_sections(self.user, ["todos"])

    def refused(self, key: str) -> None:
        with self.assertRaises(services.SectionInactive) as context:
            with services.section_write(self.user, key):
                self.fail("não deveria entrar no bloco")
        self.assertEqual(context.exception.status_code, 403)
        self.assertEqual(context.exception.get_codes(), "section_inactive")

    def test_an_active_section_accepts_the_write_and_locks_the_preference_row(self) -> None:
        with CaptureQueriesContext(connection) as queries:
            with services.section_write(self.user, "todos"):
                pass

        locks = [q["sql"] for q in queries if "FOR UPDATE" in q["sql"]]
        self.assertEqual(len(locks), 1)
        self.assertIn("sections_sectionpreference", locks[0])

    def test_a_disabled_section_refuses(self) -> None:
        services.set_enabled_sections(self.user, [])

        self.refused("todos")

    def test_a_section_never_activated_refuses(self) -> None:
        self.refused("shopping")

    def test_another_users_choice_does_not_count(self) -> None:
        other = make_user("bruno@example.com", onboarding_completed_at=timezone.now())
        services.set_enabled_sections(other, ["shopping"])

        self.refused("shopping")

    def test_an_unavailable_section_refuses_even_if_stored_as_enabled(self) -> None:
        SectionPreference.objects.create(owner=self.user, section_key="future")

        self.refused("future")

    def test_an_error_inside_the_block_rolls_the_write_back(self) -> None:
        with self.assertRaises(RuntimeError), services.section_write(self.user, "todos"):
            SectionPreference.objects.create(owner=self.user, section_key="vault")
            raise RuntimeError

        self.assertFalse(SectionPreference.objects.filter(section_key="vault").exists())
