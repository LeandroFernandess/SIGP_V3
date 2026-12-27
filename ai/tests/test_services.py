"""Limite diário, registro de uso, escolha do modelo e conferência do perfil."""

from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.test import override_settings

from ai import exceptions, services
from ai.models import AILimit, AIModelOption, AIUsage
from ai.providers.simulated import SimulatedHermes
from ai.tests.support import AITestCase, make_model, make_person

HEALTH = AIUsage.Feature.HEALTH_READ
CHAT = AIUsage.Feature.CHAT
SAO_PAULO = ZoneInfo("America/Sao_Paulo")


def used_at(user, moment: datetime, feature: str = HEALTH) -> None:
    usage = services.record_usage(user, feature, "m")
    AIUsage.objects.filter(pk=usage.pk).update(created_at=moment)


class DailyLimitTests(AITestCase):
    def test_the_defaults_per_feature(self) -> None:
        self.assertEqual(services.daily_limit(self.user, HEALTH), 20)
        self.assertEqual(services.daily_limit(self.user, CHAT), 100)

    def test_the_user_limit_overrides_both(self) -> None:
        AILimit.objects.create(daily_messages=7)
        AILimit.objects.create(user=self.user, daily_messages=3)
        self.assertEqual(services.daily_limit(self.user, HEALTH), 3)
        self.assertEqual(services.daily_limit(self.user, CHAT), 3)

    def test_the_general_limit_is_about_messages(self) -> None:
        AILimit.objects.create(daily_messages=7)
        self.assertEqual(services.daily_limit(self.user, CHAT), 7)
        self.assertEqual(services.daily_limit(self.user, HEALTH), 20)

    def test_the_day_is_the_one_in_sao_paulo(self) -> None:
        now = datetime(2026, 12, 26, 0, 30, tzinfo=SAO_PAULO)
        used_at(self.user, datetime(2026, 12, 25, 23, 59, tzinfo=SAO_PAULO))
        used_at(self.user, datetime(2026, 12, 26, 0, 1, tzinfo=SAO_PAULO))
        used_at(make_person("bia@example.com"), now)
        used_at(self.user, now, CHAT)
        with patch("django.utils.timezone.now", return_value=now):
            self.assertEqual(services.usage_today(self.user, HEALTH), 1)

    @override_settings(HEALTH_AI_DAILY_LIMIT=2)
    def test_reserving_stops_at_the_limit_and_says_when_it_returns(self) -> None:
        now = datetime(2026, 12, 31, 22, 0, tzinfo=SAO_PAULO)
        with patch("django.utils.timezone.now", return_value=now):
            services.reserve_usage(self.user, HEALTH, "m")
            services.reserve_usage(self.user, HEALTH, "m")
            with self.assertRaises(exceptions.DailyLimitReached) as caught:
                services.reserve_usage(self.user, HEALTH, "m")
        self.assertIn("01/01", str(caught.exception.detail))
        self.assertEqual(AIUsage.objects.count(), 2)

    def test_tokens_are_filled_or_the_reservation_released(self) -> None:
        usage = services.reserve_usage(self.user, HEALTH, "m")
        services.finish_usage(usage, 10, 2)
        usage.refresh_from_db()
        self.assertEqual((usage.tokens_in, usage.tokens_out), (10, 2))
        services.release_usage(usage)
        self.assertEqual(AIUsage.objects.count(), 0)


class ModelSelectionTests(AITestCase):
    def test_only_active_zero_retention_models_that_read_the_report(self) -> None:
        make_model("bom", available_to_users=True)
        self.assertEqual(
            services.select_model(self.user, needs_pdf=True, needs_image=True).key, "bom"
        )

    def test_a_disqualified_shared_model_is_not_used(self) -> None:
        cases: tuple[dict[str, bool], ...] = (
            {"active": False},
            {"zero_retention": False},
            {"accepts_image": False},
            {"accepts_pdf": False},
        )
        for index, fields in enumerate(cases):
            with self.subTest(fields=fields):
                AIModelOption.objects.all().delete()
                make_model(f"m{index}", available_to_users=True, **fields)
                with self.assertRaises(exceptions.ModelUnavailable):
                    services.select_model(self.user, needs_pdf=True, needs_image=True)

    def test_users_only_get_the_go_model_released_to_all(self) -> None:
        make_model("zen", plan="zen")
        make_model("go-privado", plan="go")
        with self.assertRaises(exceptions.ModelUnavailable):
            services.select_model(self.user)
        make_model("go-de-todos", plan="go", available_to_users=True)
        self.assertEqual(services.select_model(self.user).key, "go-de-todos")

    def test_the_default_wins(self) -> None:
        make_model("a", label="A")
        make_model("b", label="B", is_default=True)
        owner = make_person("dono@example.com", is_superuser=True)
        with override_settings(FINANCES_OWNER_CODE=owner.code):
            self.assertEqual(services.select_model(owner, needs_pdf=True).key, "b")

    def test_a_default_that_cannot_read_it_is_passed_over(self) -> None:
        make_model("padrao", accepts_image=False, is_default=True)
        make_model("outro")
        owner = make_person("dono@example.com", is_superuser=True)
        with override_settings(FINANCES_OWNER_CODE=owner.code):
            self.assertEqual(services.select_model(owner, needs_image=True).key, "outro")

    def test_nothing_suitable(self) -> None:
        make_model("so-pdf", accepts_image=False, available_to_users=True)
        with self.assertRaises(exceptions.ModelUnavailable):
            services.select_model(self.user, needs_image=True)

    def test_the_owner_may_use_any_model(self) -> None:
        make_model("go", plan="go")
        make_model("zen", plan="zen")
        owner = make_person("dono@example.com", is_superuser=True)
        with override_settings(FINANCES_OWNER_CODE=owner.code):
            self.assertEqual(services.select_model(owner, needs_pdf=True).key, "go")
            self.assertIsNone(services.reasoning_effort(owner))

    def test_the_reasoning_effort_does_not_change_for_users(self) -> None:
        self.assertEqual(services.reasoning_effort(self.user), "medium")


class ProfileCheckTests(AITestCase):
    def test_a_clean_profile(self) -> None:
        check = services.check_profile(self.user)
        self.assertEqual((check.problems, check.forbidden), ([], False))

    def test_an_unexpected_skill_alone_is_forbidden(self) -> None:
        client = SimulatedHermes(skills=["hermes-agent", "outra"])
        check = services.check_profile(self.user, client)
        self.assertEqual((check.toolsets, check.forbidden), ([], True))

    def test_an_enabled_tool_is_forbidden(self) -> None:
        client = SimulatedHermes(toolsets=["terminal", "web"], skills=["hermes-agent", "outra"])
        check = services.check_profile(self.user, client)
        self.assertTrue(check.forbidden)
        text = " ".join(check.problems)
        for name in ("terminal", "web", "outra"):
            self.assertIn(name, text)
