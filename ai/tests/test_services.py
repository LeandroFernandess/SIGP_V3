"""Limite diário, registro de uso, escolha do modelo e conferência do perfil."""

from datetime import UTC, datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.test import override_settings

from accounts.models import User
from ai import exceptions, services
from ai.models import AILimit, AIModelOption, AIQuotaWindow, AIUsage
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

    def test_the_user_limit_overrides_the_three_windows(self) -> None:
        AILimit.objects.create(
            user=self.user, daily_messages=3, five_hour_messages=2, weekly_messages=7
        )
        self.assertEqual(services.limits_for(self.user, HEALTH), services.Limits(3, 2, 7))
        self.assertEqual(services.limits_for(self.user, CHAT), services.Limits(3, 2, 7))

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

    def test_the_person_may_choose_high(self) -> None:
        self.user.ai_reasoning_effort = "high"
        self.user.save()
        self.assertEqual(services.reasoning_effort(self.user), "high")

    def test_an_unexpected_stored_effort_falls_back_to_medium(self) -> None:
        for value in ("low", "max"):
            with self.subTest(value=value):
                User.objects.filter(pk=self.user.pk).update(ai_reasoning_effort=value)
                self.assertEqual(services.reasoning_effort(self.user), "medium")

    @override_settings(HERMES_SHARED_GO_ENABLED=False, HERMES_SIMULATED=False)
    def test_the_shared_go_plan_is_off_by_default_for_other_people(self) -> None:
        make_model("go", plan="go", available_to_users=True)
        with self.assertRaises(exceptions.SharedGoDisabled):
            services.select_model(self.user)
        owner = make_person("dono@example.com", is_superuser=True)
        with override_settings(FINANCES_OWNER_CODE=owner.code):
            self.assertEqual(services.select_model(owner).key, "go")

    def test_the_simulator_does_not_need_the_shared_plan_gate(self) -> None:
        with override_settings(HERMES_SHARED_GO_ENABLED=False, HERMES_SIMULATED=True):
            make_model("go", plan="go", available_to_users=True)
            self.assertEqual(services.select_model(self.user).key, "go")


class FiveHourWindowTests(AITestCase):
    @override_settings(HEALTH_AI_5H_LIMIT=2, HEALTH_AI_DAILY_LIMIT=10, HEALTH_AI_WEEKLY_LIMIT=100)
    def test_the_window_starts_on_first_use_and_lasts_five_hours(self) -> None:
        now = datetime(2026, 12, 28, 10, 0, tzinfo=SAO_PAULO)
        with patch("django.utils.timezone.now", return_value=now):
            services.reserve_usage(self.user, HEALTH, "m")
            services.reserve_usage(self.user, HEALTH, "m")
            with self.assertRaises(exceptions.FiveHourLimitReached) as caught:
                services.reserve_usage(self.user, HEALTH, "m")
        self.assertIn("15:00", str(caught.exception.detail))
        self.assertEqual(AIUsage.objects.count(), 2)
        # Ainda dentro da janela, continua barrado.
        with patch(
            "django.utils.timezone.now",
            return_value=datetime(2026, 12, 28, 14, 59, tzinfo=SAO_PAULO),
        ):
            with self.assertRaises(exceptions.FiveHourLimitReached):
                services.reserve_usage(self.user, HEALTH, "m")
        # Cinco horas depois do primeiro uso, a janela reabre.
        with patch(
            "django.utils.timezone.now",
            return_value=datetime(2026, 12, 28, 15, 0, tzinfo=SAO_PAULO),
        ):
            services.reserve_usage(self.user, HEALTH, "m")
        self.assertEqual(AIUsage.objects.count(), 3)
        window = AIQuotaWindow.objects.get(user=self.user, feature=HEALTH)
        self.assertEqual(
            window.five_hour_started_at, datetime(2026, 12, 28, 15, 0, tzinfo=SAO_PAULO)
        )

    @override_settings(HEALTH_AI_5H_LIMIT=2, HEALTH_AI_DAILY_LIMIT=10, HEALTH_AI_WEEKLY_LIMIT=100)
    def test_an_unbilled_call_does_not_start_the_window(self) -> None:
        now = datetime(2026, 12, 28, 10, 0, tzinfo=SAO_PAULO)
        with patch("django.utils.timezone.now", return_value=now):
            usage = services.reserve_usage(self.user, HEALTH, "m")
            services.release_usage(usage)
        window = AIQuotaWindow.objects.get(user=self.user, feature=HEALTH)
        self.assertIsNone(window.five_hour_started_at)

    @override_settings(HEALTH_AI_5H_LIMIT=10, HEALTH_AI_DAILY_LIMIT=10, HEALTH_AI_WEEKLY_LIMIT=1)
    def test_the_weekly_limit_resets_on_monday_at_midnight_utc(self) -> None:
        # Segunda-feira, 2026-12-28.
        now = datetime(2026, 12, 28, 3, 0, tzinfo=UTC)
        used_at(self.user, datetime(2026, 12, 27, 23, 59, tzinfo=UTC))
        with patch("django.utils.timezone.now", return_value=now):
            self.assertEqual(services.usage_this_week(self.user, HEALTH), 0)
            services.reserve_usage(self.user, HEALTH, "m")
            usage = AIUsage.objects.order_by("-pk").first()
            with self.assertRaises(exceptions.WeeklyLimitReached) as caught:
                services.reserve_usage(self.user, HEALTH, "m")
        self.assertIsNotNone(usage)
        self.assertIn("03/01, às 21:00", str(caught.exception.detail))

    @override_settings(HEALTH_AI_5H_LIMIT=1, HEALTH_AI_DAILY_LIMIT=10, HEALTH_AI_WEEKLY_LIMIT=100)
    def test_the_owner_has_no_five_hour_limit(self) -> None:
        owner = make_person("dono@example.com", is_superuser=True)
        with override_settings(FINANCES_OWNER_CODE=owner.code):
            now = datetime(2026, 12, 28, 10, 0, tzinfo=SAO_PAULO)
            with patch("django.utils.timezone.now", return_value=now):
                services.reserve_usage(owner, HEALTH, "m")
                services.reserve_usage(owner, HEALTH, "m")
                self.assertEqual(services.usage_this_week(owner, HEALTH), 2)
            self.assertFalse(AIQuotaWindow.objects.filter(user=owner).exists())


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
