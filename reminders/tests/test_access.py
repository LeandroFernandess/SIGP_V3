"""CA-SEC.1: lembrete de outra pessoa é 404 em todo método e ação, e não muda."""

from typing import Any

from reminders.models import Reminder
from reminders.tests.support import URL, ReminderApiTestCase, detail, make_person


class OtherUsersReminderTests(ReminderApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.owner = make_person("dona@example.com")
        self.theirs = self.create("de outra pessoa", owner=self.owner, interval_value=2)

    def snapshot(self) -> list[Any]:
        return list(Reminder.objects.for_user(self.owner).order_by("pk").values())

    def test_every_method_and_done_answer_404_and_change_nothing(self) -> None:
        before = self.snapshot()
        requests = [
            ("get", detail(self.theirs)),
            ("put", detail(self.theirs)),
            ("patch", detail(self.theirs)),
            ("delete", detail(self.theirs)),
            ("post", detail(self.theirs, "done")),
        ]
        for method, url in requests:
            with self.subTest(method=method, url=url):
                response = getattr(self.api, method)(
                    url,
                    {
                        "title": "invasão",
                        "interval_value": 1,
                        "interval_unit": "days",
                        "last_done_on": "2026-01-01",
                    },
                    format="json",
                )

                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["code"], "not_found")

        self.assertEqual(self.snapshot(), before)

    def test_the_list_never_shows_them(self) -> None:
        listed = self.api.get(URL).json()

        self.assertEqual(listed["count"], 0)
        self.assertEqual(listed["results"], [])

    def test_an_id_that_is_not_a_number_is_also_404(self) -> None:
        self.assertEqual(self.api.get(f"{URL}abc/").status_code, 404)
