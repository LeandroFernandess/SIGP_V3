"""O que a desativação da seção IA apaga (D-09)."""

from datetime import timedelta
from unittest.mock import patch

from django.utils import timezone

from ai import services
from ai.models import AIUsage
from ai.tests.support import AITestCase, consenting, make_person
from sections import services as sections
from sections.purge import get_section_data

HEALTH = AIUsage.Feature.HEALTH_READ


def old_usage(user) -> None:
    """Uso de antes da semana de cota: a desativação apaga."""
    usage = services.record_usage(user, HEALTH, "m")
    AIUsage.objects.filter(pk=usage.pk).update(created_at=timezone.now() - timedelta(days=8))


class AIPurgeTests(AITestCase):
    def setUp(self) -> None:
        super().setUp()
        self.person = consenting("bia@example.com")
        self.other = consenting("caio@example.com")
        sections.set_enabled_sections(self.person, ["ai"])

    def test_the_handler_is_registered(self) -> None:
        self.assertIsNotNone(get_section_data("ai"))

    def test_nothing_to_lose_means_no_confirmation(self) -> None:
        person = make_person("limpa@example.com")
        self.assertFalse(sections.impact_of(person, "ai").has_data)

    def test_the_impact_lists_consent_and_usage_without_content(self) -> None:
        old_usage(self.person)
        impact = sections.impact_of(self.person, "ai")
        self.assertEqual(impact.records, 2)
        self.assertIn("1 registro de uso", impact.details)

    def test_deactivating_revokes_deletes_the_profile_and_old_usage(self) -> None:
        old_usage(self.person)
        old_usage(self.other)
        services.record_usage(self.person, HEALTH, "m")
        with patch("ai.services.profiles.delete_profile") as delete:
            with self.captureOnCommitCallbacks(execute=True):
                sections.set_enabled_sections(self.person, [], confirm_delete=["ai"])
        delete.assert_called_once()
        self.person.refresh_from_db()
        self.assertIsNone(self.person.ai_consented_at)
        self.assertIsNone(self.person.health_ai_consented_at)
        # O da semana fica: sem ele, desativar e reativar zeraria a cota semanal.
        self.assertEqual(AIUsage.objects.for_user(self.person).count(), 1)
        self.assertEqual(AIUsage.objects.for_user(self.other).count(), 1)
        self.other.refresh_from_db()
        self.assertIsNotNone(self.other.ai_consented_at)

    def test_usage_inside_the_weekly_quota_is_kept(self) -> None:
        usage = services.record_usage(self.person, HEALTH, "m")
        # Dentro da semana corrente (e antes do momento atual).
        moment = max(services.weekly_window_start(), timezone.now() - timedelta(minutes=1))
        AIUsage.objects.filter(pk=usage.pk).update(created_at=moment)
        with patch("ai.services.profiles.delete_profile"):
            with self.captureOnCommitCallbacks(execute=True):
                sections.set_enabled_sections(self.person, [], confirm_delete=["ai"])
        self.assertTrue(AIUsage.objects.filter(pk=usage.pk).exists())
