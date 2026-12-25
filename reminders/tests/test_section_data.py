"""O que a desativação de Lembretes apaga e informa antes (D-09)."""

from reminders.models import Reminder
from reminders.section_data import ReminderData
from reminders.tests.support import ReminderApiTestCase, make_person


class ReminderDataTests(ReminderApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.handler = ReminderData()

    def test_without_reminders_there_is_nothing_to_lose(self) -> None:
        impact = self.handler.impact(self.user)

        self.assertEqual((impact.records, impact.details), (0, ()))

    def test_the_impact_counts_and_describes_the_reminders(self) -> None:
        self.create("um")

        self.assertEqual(self.handler.impact(self.user).details, ("1 lembrete",))

        self.create("dois")
        impact = self.handler.impact(self.user)

        self.assertEqual((impact.records, impact.details), (2, ("2 lembretes",)))

    def test_the_purge_deletes_only_the_users_reminders(self) -> None:
        other = make_person("bruno@example.com")
        self.create("meu")
        self.create("dele", owner=other)

        result = self.handler.purge(self.user)

        self.assertEqual(result.rows, 1)
        self.assertFalse(Reminder.objects.for_user(self.user).exists())
        self.assertTrue(Reminder.objects.for_user(other).exists())
