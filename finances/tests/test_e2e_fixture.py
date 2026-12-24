"""A conta do dono que o E2E carrega (``frontend/e2e/finances-owner.json``)."""

import re

from django.conf import settings
from django.contrib.auth import authenticate
from django.db import connection
from django.test import RequestFactory, TestCase, override_settings

from accounts.models import User
from accounts.services import USER_CODE_SEQUENCE
from sections.registry import is_section_owner

FIXTURE = settings.BASE_DIR / "frontend" / "e2e" / "finances-owner.json"


def e2e_password() -> str:
    """A senha que os testes do navegador digitam (``e2e/support.ts``)."""
    support = (settings.BASE_DIR / "frontend" / "e2e" / "support.ts").read_text(encoding="utf-8")
    found = re.search(r'export const PASSWORD = "([^"]+)"', support)
    if not found:
        raise AssertionError("PASSWORD não encontrada em e2e/support.ts")
    return found[1]


@override_settings(FINANCES_OWNER_CODE="SIGP9999")
class E2EOwnerFixtureTests(TestCase):
    fixtures = [str(FIXTURE)]

    def test_the_account_is_the_section_owner_and_logs_in_with_the_e2e_password(self) -> None:
        owner = User.objects.get(code="SIGP9999")

        self.assertTrue(is_section_owner(owner))
        self.assertTrue(owner.is_staff and owner.is_active)
        self.assertTrue(owner.email.endswith("@example.com"))
        self.assertEqual(
            authenticate(RequestFactory().post("/"), username="SIGP9999", password=e2e_password()),
            owner,
        )

    def test_it_has_accepted_the_policy_and_still_has_to_choose_sections(self) -> None:
        owner = User.objects.get(code="SIGP9999")

        self.assertEqual(owner.privacy_policy_version, settings.PRIVACY_POLICY_VERSION)
        self.assertIsNotNone(owner.privacy_consented_at)
        self.assertIsNone(owner.onboarding_completed_at)
        self.assertFalse(owner.avatar)

    def test_the_signups_of_a_whole_e2e_run_do_not_collide_with_it(self) -> None:
        # A suíte cria mais de cem contas, com os códigos saindo da sequence. O valor
        # dela não volta com o rollback do teste: é restaurado à mão.
        with connection.cursor() as cursor:
            cursor.execute("SELECT last_value, is_called FROM accounts_user_code_seq")
            before = cursor.fetchone()
            cursor.execute("SELECT setval(%s, %s)", [USER_CODE_SEQUENCE, 98])
        self.addCleanup(self._restore_sequence, *before)

        codes = [
            User.objects.create_user(
                f"nova{i}@example.com", "outra-senha-ficticia-123", full_name="Nova Conta"
            ).code
            for i in range(2)
        ]

        self.assertEqual(codes, ["SIGP99", "SIGP100"])

    def _restore_sequence(self, value: int, called: bool) -> None:
        with connection.cursor() as cursor:
            cursor.execute("SELECT setval(%s, %s, %s)", [USER_CODE_SEQUENCE, value, called])
