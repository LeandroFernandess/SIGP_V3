"""Regras de vencimento e situação dos lembretes (RF15, CA-15.1 a CA-15.3)."""

from datetime import UTC, date, datetime
from unittest import mock

from django.test import SimpleTestCase

from reminders import services
from reminders.models import Reminder
from reminders.services import (
    ReminderStatus,
    add_months,
    compute_next_due,
    compute_status,
)

TODAY = date(2026, 12, 25)


class NextDueTests(SimpleTestCase):
    def test_days_and_weeks(self) -> None:
        self.assertEqual(compute_next_due(date(2026, 12, 25), 10, "days"), date(2027, 1, 4))
        self.assertEqual(compute_next_due(date(2026, 12, 25), 2, "weeks"), date(2027, 1, 8))

    def test_ca_15_1_one_month_from_january_31_is_february_28(self) -> None:
        self.assertEqual(compute_next_due(date(2027, 1, 31), 1, "months"), date(2027, 2, 28))

    def test_month_end_and_leap_year(self) -> None:
        self.assertEqual(compute_next_due(date(2028, 1, 31), 1, "months"), date(2028, 2, 29))
        self.assertEqual(compute_next_due(date(2026, 8, 31), 1, "months"), date(2026, 9, 30))
        self.assertEqual(compute_next_due(date(2026, 12, 31), 1, "months"), date(2027, 1, 31))
        self.assertEqual(compute_next_due(date(2026, 11, 30), 3, "months"), date(2027, 2, 28))
        self.assertEqual(compute_next_due(date(2026, 1, 31), 13, "months"), date(2027, 2, 28))

    def test_years_respect_the_leap_day(self) -> None:
        self.assertEqual(compute_next_due(date(2028, 2, 29), 1, "years"), date(2029, 2, 28))
        self.assertEqual(compute_next_due(date(2028, 2, 29), 4, "years"), date(2032, 2, 29))

    def test_the_longest_interval_still_fits_the_calendar(self) -> None:
        self.assertEqual(compute_next_due(date(2026, 12, 25), 1000, "years"), date(3026, 12, 25))

    def test_an_unknown_unit_is_an_error(self) -> None:
        with self.assertRaises(ValueError):
            compute_next_due(date(2026, 1, 1), 1, "fortnights")

    def test_add_months_keeps_the_day_when_it_exists(self) -> None:
        self.assertEqual(add_months(date(2026, 3, 15), 2), date(2026, 5, 15))
        self.assertEqual(add_months(date(2026, 3, 15), 0), date(2026, 3, 15))


class StatusTests(SimpleTestCase):
    def status(self, next_due_on: date) -> str:
        return compute_status(next_due_on, TODAY)

    def test_before_today_is_overdue(self) -> None:
        self.assertEqual(self.status(date(2026, 12, 24)), ReminderStatus.OVERDUE)

    def test_today_and_the_next_seven_days_are_upcoming(self) -> None:
        for day in (date(2026, 12, 25), date(2026, 12, 26), date(2027, 1, 1)):
            with self.subTest(day=day):
                self.assertEqual(self.status(day), ReminderStatus.UPCOMING)

    def test_eight_days_ahead_is_on_time(self) -> None:
        self.assertEqual(self.status(date(2027, 1, 2)), ReminderStatus.ON_TIME)

    def test_labels(self) -> None:
        self.assertEqual(str(ReminderStatus.OVERDUE.label), "Vencido")
        self.assertEqual(str(ReminderStatus.UPCOMING.label), "Próximo")
        self.assertEqual(str(ReminderStatus.ON_TIME.label), "Em dia")

    def test_without_a_reference_today_is_the_day_in_sao_paulo(self) -> None:
        # 02:00 UTC do dia 26 ainda é 23:00 do dia 25 em São Paulo (UTC-3).
        moment = datetime(2026, 12, 26, 2, 0, tzinfo=UTC)

        with mock.patch("django.utils.timezone.now", return_value=moment):
            self.assertEqual(services.today(), date(2026, 12, 25))
            self.assertEqual(compute_status(date(2026, 12, 25)), ReminderStatus.UPCOMING)
            self.assertEqual(compute_status(date(2026, 12, 24)), ReminderStatus.OVERDUE)


class SummarizeTests(SimpleTestCase):
    def test_interval_label_in_the_singular_and_the_plural(self) -> None:
        self.assertEqual(services.interval_label(1, "days"), "a cada 1 dia")
        self.assertEqual(services.interval_label(3, "days"), "a cada 3 dias")
        self.assertEqual(services.interval_label(1, "weeks"), "a cada 1 semana")
        self.assertEqual(services.interval_label(2, "weeks"), "a cada 2 semanas")
        self.assertEqual(services.interval_label(1, "months"), "a cada 1 mês")
        self.assertEqual(services.interval_label(2, "months"), "a cada 2 meses")
        self.assertEqual(services.interval_label(1, "years"), "a cada 1 ano")
        self.assertEqual(services.interval_label(2, "years"), "a cada 2 anos")

    def test_the_summary_has_the_due_date_the_status_and_the_label(self) -> None:
        reminder = Reminder(
            last_done_on=date(2027, 1, 31), interval_value=1, interval_unit="months"
        )

        summary = services.summarize(reminder, reference=date(2027, 2, 21))

        self.assertEqual(summary.next_due_on, date(2027, 2, 28))
        self.assertEqual(summary.status, ReminderStatus.UPCOMING)
        self.assertEqual(summary.status_label, "Próximo")

    def test_a_one_time_reminder_is_due_on_its_own_date(self) -> None:
        reminder = Reminder(repeat=False, last_done_on=date(2026, 12, 28))

        summary = services.summarize(reminder, reference=date(2026, 12, 20))

        self.assertEqual(summary.next_due_on, date(2026, 12, 28))
        self.assertEqual(summary.status, ReminderStatus.ON_TIME)

    def test_a_done_one_time_reminder_is_done(self) -> None:
        reminder = Reminder(repeat=False, last_done_on=date(2026, 1, 1), done_on=date(2026, 12, 25))

        summary = services.summarize(reminder, reference=date(2026, 12, 25))

        self.assertEqual((summary.status, summary.status_label), (ReminderStatus.DONE, "Feito"))

    def test_the_one_time_label(self) -> None:
        self.assertEqual(services.interval_label(None, None), "única vez")
        self.assertEqual(str(ReminderStatus.DONE.label), "Feito")

    def test_a_recurring_reminder_without_an_interval_is_an_error(self) -> None:
        reminder = Reminder(last_done_on=date(2026, 1, 1))

        with self.assertRaises(ValueError):
            services.summarize(reminder, reference=date(2026, 1, 1))
