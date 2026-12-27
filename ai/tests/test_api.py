"""``/api/v1/ai/``: estado, consentimentos e revogação (PRD §15.10.5)."""

from unittest.mock import MagicMock, patch

from django.test import override_settings
from rest_framework.test import APIClient

from accounts.models import User
from ai.providers import errors
from ai.tests.support import AI_SETTINGS, AITestCase, consenting, make_person

STATUS = "/api/v1/ai/status/"
CONSENTS = "/api/v1/ai/consents/"
PREFERENCES = "/api/v1/ai/preferences/"
EFFORTS = [
    {"value": "medium", "label": "Média"},
    {"value": "high", "label": "Alta"},
]


class StatusTests(AITestCase):
    def test_nothing_consented_yet(self) -> None:
        self.assertEqual(
            self.api.get(STATUS).json(),
            {
                "ai_enabled": True,
                "health_ai_enabled": True,
                "ai_consented": False,
                "health_ai_consented": False,
                "reasoning_effort": "medium",
                "reasoning_efforts": EFFORTS,
            },
        )

    def test_the_owner_uses_the_personal_hermes_and_has_no_choice(self) -> None:
        owner = make_person("dono@example.com", is_superuser=True)
        with override_settings(FINANCES_OWNER_CODE=owner.code):
            self.api.force_authenticate(owner)
            body = self.api.get(STATUS).json()
        self.assertIsNone(body["reasoning_effort"])
        self.assertEqual(body["reasoning_efforts"], [])

    def test_the_health_flag_needs_both_switches(self) -> None:
        for ai, health, expected in (
            (False, True, False),
            (True, False, False),
            (True, True, True),
        ):
            with self.subTest(ai=ai, health=health):
                with override_settings(AI_ENABLED=ai, HEALTH_AI_ENABLED=health):
                    self.assertEqual(self.api.get(STATUS).json()["health_ai_enabled"], expected)

    def test_access(self) -> None:
        self.assertEqual(APIClient().get(STATUS).status_code, 401)
        newcomer = APIClient()
        newcomer.force_authenticate(make_person("novo@example.com", onboarding_completed_at=None))
        self.assertEqual(newcomer.get(STATUS).json()["code"], "onboarding_required")
        self.assertEqual(newcomer.put(CONSENTS, {"ai": True}).status_code, 403)

    def status_calls(self, person: User) -> MagicMock:
        """Os pedidos de exclusão de perfil que uma consulta de estado dispara."""
        self.api.force_authenticate(person)
        with (
            patch("ai.services.profiles.delete_profile") as delete,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.assertEqual(self.api.get(STATUS).status_code, 200)
        return delete

    @override_settings(HERMES_SIMULATED=False)
    def test_a_status_without_ai_consent_tries_the_deletion_again(self) -> None:
        self.status_calls(self.user).assert_called_once_with(self.user)

    @override_settings(HERMES_SIMULATED=False)
    def test_the_deletion_is_not_tried_for_who_uses_ai_or_has_no_profile(self) -> None:
        owner = make_person("dono@example.com", is_superuser=True)
        with override_settings(FINANCES_OWNER_CODE=owner.code):
            for person in (consenting("bia@example.com"), owner):
                with self.subTest(person=person.email):
                    self.status_calls(person).assert_not_called()
        with override_settings(HERMES_SIMULATED=True):
            self.status_calls(self.user).assert_not_called()

    @override_settings(HERMES_SIMULATED=False)
    def test_a_failed_deletion_does_not_break_the_status(self) -> None:
        with (
            patch(
                "ai.services.profiles.delete_profile",
                side_effect=errors.ProviderUnavailable(),
            ),
            self.assertLogs("ai", "WARNING") as logs,
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.api.get(STATUS)
        self.assertEqual(response.status_code, 200)
        self.assertIn(f"ai.profile_failed user={self.user.pk} action=delete", logs.output[0])


class ConsentTests(AITestCase):
    def test_granting_records_date_and_policy_version(self) -> None:
        with self.assertLogs("ai", "INFO") as logs:
            body = self.api.put(CONSENTS, {"ai": True, "health_ai": True}).json()
        self.assertTrue(body["ai_consented"] and body["health_ai_consented"])
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.ai_consented_at)
        self.assertIsNotNone(self.user.health_ai_consented_at)
        self.assertEqual(self.user.ai_consent_version, "2026-12")
        self.assertIn(f"ai.consent user={self.user.pk} scope=ai action=grant", logs.output[0])

    def test_granting_again_keeps_the_first_date(self) -> None:
        self.api.put(CONSENTS, {"ai": True})
        self.user.refresh_from_db()
        first = self.user.ai_consented_at
        self.api.put(CONSENTS, {"ai": True})
        self.user.refresh_from_db()
        self.assertEqual(self.user.ai_consented_at, first)

    def test_the_health_consent_requires_the_ai_consent(self) -> None:
        for body in ({"health_ai": True}, {"ai": False, "health_ai": True}):
            with self.subTest(body=body):
                response = self.api.put(CONSENTS, body)
                self.assertEqual(response.status_code, 400)
                self.assertIn("health_ai", response.json()["fields"])
                self.user.refresh_from_db()
                self.assertIsNone(self.user.health_ai_consented_at)

    def test_revoking_health_keeps_ai(self) -> None:
        self.api.put(CONSENTS, {"ai": True, "health_ai": True})
        body = self.api.put(CONSENTS, {"health_ai": False}).json()
        self.assertEqual((body["ai_consented"], body["health_ai_consented"]), (True, False))

    def test_revoking_ai_revokes_health_and_deletes_the_profile(self) -> None:
        self.api.put(CONSENTS, {"ai": True, "health_ai": True})
        with patch("ai.services.profiles.delete_profile") as delete:
            with self.captureOnCommitCallbacks(execute=True):
                body = self.api.put(CONSENTS, {"ai": False}).json()
        self.assertEqual((body["ai_consented"], body["health_ai_consented"]), (False, False))
        delete.assert_called_once()
        self.user.refresh_from_db()
        self.assertEqual(self.user.ai_consent_version, "")

    def test_revocation_holds_even_if_the_profile_cannot_be_deleted(self) -> None:
        self.api.put(CONSENTS, {"ai": True})
        failure = errors.ProviderUnavailable()
        with patch("ai.services.profiles.delete_profile", side_effect=failure):
            with self.assertLogs("ai", "WARNING"), self.captureOnCommitCallbacks(execute=True):
                response = self.api.put(CONSENTS, {"ai": False})
        self.assertFalse(response.json()["ai_consented"])

    def test_granting_creates_the_profile_and_a_failure_does_not_undo_it(self) -> None:
        with patch(
            "ai.services.profiles.ensure_profile", side_effect=errors.NotConfigured()
        ) as ensure:
            with self.assertLogs("ai", "WARNING"), self.captureOnCommitCallbacks(execute=True):
                response = self.api.put(CONSENTS, {"ai": True})
        self.assertTrue(response.json()["ai_consented"])
        ensure.assert_called_once()

    @override_settings(**{**AI_SETTINGS, "AI_ENABLED": False})
    def test_revoking_works_with_the_feature_off(self) -> None:
        person = consenting("bia@example.com")
        self.api.force_authenticate(person)
        self.assertFalse(self.api.put(CONSENTS, {"ai": False}).json()["ai_consented"])

    def assert_disabled(self, body: dict[str, bool]) -> None:
        response = self.api.put(CONSENTS, body)
        self.assertEqual((response.status_code, response.json()["code"]), (400, "ai_disabled"))

    def test_nothing_can_be_granted_with_the_feature_off(self) -> None:
        both = {"ai": True, "health_ai": True}
        for flags, bodies in (
            ({"AI_ENABLED": False}, ({"ai": True}, {"health_ai": True}, both)),
            ({"HEALTH_AI_ENABLED": False}, ({"health_ai": True}, both)),
        ):
            for body in bodies:
                with self.subTest(flags=flags, body=body), override_settings(**flags):
                    self.assert_disabled(body)
                    self.user.refresh_from_db()
                    self.assertIsNone(self.user.ai_consented_at)
                    self.assertIsNone(self.user.health_ai_consented_at)

    @override_settings(HEALTH_AI_ENABLED=False)
    def test_the_ai_consent_does_not_depend_on_the_health_feature(self) -> None:
        self.assertTrue(self.api.put(CONSENTS, {"ai": True}).json()["ai_consented"])


class PreferenceTests(AITestCase):
    def test_medium_is_the_default_and_high_can_be_chosen(self) -> None:
        self.assertEqual(self.api.get(STATUS).json()["reasoning_effort"], "medium")
        response = self.api.put(PREFERENCES, {"reasoning_effort": "high"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reasoning_effort"], "high")
        self.user.refresh_from_db()
        self.assertEqual(self.user.ai_reasoning_effort, "high")
        # Voltar para a média também é possível.
        self.api.put(PREFERENCES, {"reasoning_effort": "medium"})
        self.user.refresh_from_db()
        self.assertEqual(self.user.ai_reasoning_effort, "medium")

    def test_other_efforts_and_missing_values_are_refused(self) -> None:
        for body in ({"reasoning_effort": "low"}, {"reasoning_effort": "max"}, {}):
            with self.subTest(body=body):
                response = self.api.put(PREFERENCES, body)
                self.assertEqual(response.status_code, 400)
                self.assertIn("reasoning_effort", response.json()["fields"])
        self.user.refresh_from_db()
        self.assertEqual(self.user.ai_reasoning_effort, "medium")

    def test_access(self) -> None:
        self.assertEqual(
            APIClient().put(PREFERENCES, {"reasoning_effort": "high"}).status_code, 401
        )
        newcomer = APIClient()
        newcomer.force_authenticate(make_person("novo@example.com", onboarding_completed_at=None))
        self.assertEqual(newcomer.put(PREFERENCES, {"reasoning_effort": "high"}).status_code, 403)
        self.assertEqual(self.api.get(PREFERENCES).status_code, 405)
