"""CA-SEC.1: registro de outra pessoa é 404 em todo método e ação, e não muda."""

from typing import Any

from django.utils import timezone

from todos.models import Todo
from todos.tests.support import URL, TodoApiTestCase, detail, make_person


class OtherUsersTodoTests(TodoApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.owner = make_person("dona@example.com")
        self.pending = self.create("de outra pessoa", description="segredo", owner=self.owner)
        self.done = self.create(
            "feita", is_completed=True, completed_at=timezone.now(), owner=self.owner
        )

    def snapshot(self) -> list[Any]:
        return list(Todo.objects.for_user(self.owner).order_by("pk").values())

    def test_every_method_and_action_answers_404_and_changes_nothing(self) -> None:
        before = self.snapshot()
        requests = [
            ("get", detail(self.pending)),
            ("put", detail(self.pending)),
            ("patch", detail(self.pending)),
            ("delete", detail(self.pending)),
            ("post", detail(self.pending, "complete")),
            ("post", detail(self.done, "reopen")),
        ]
        for method, url in requests:
            with self.subTest(method=method, url=url):
                response = getattr(self.api, method)(url, {"title": "invasão"}, format="json")

                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["code"], "not_found")

        self.assertEqual(self.snapshot(), before)

    def test_the_list_and_counters_never_include_them(self) -> None:
        listed = self.api.get(URL).json()

        self.assertEqual(listed["count"], 0)
        self.assertEqual(self.api.get(f"{URL}counters/").json()["total"], 0)

    def test_an_id_that_is_not_a_number_is_also_404(self) -> None:
        self.assertEqual(self.api.get(f"{URL}abc/").status_code, 404)
