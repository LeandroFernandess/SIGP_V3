"""CA-SEC.1: registro de outra pessoa é 404 em todo método e ação, e não muda."""

from typing import Any

from shopping.models import ShoppingItem
from shopping.tests.support import CLEAR, URL, ShoppingApiTestCase, detail, make_person


class OtherUsersItemTests(ShoppingApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.owner = make_person("dona@example.com")
        self.pending = self.create("de outra pessoa", quantity=2, owner=self.owner)
        self.bought = self.create("comprado", is_purchased=True, owner=self.owner)

    def snapshot(self) -> list[Any]:
        return list(ShoppingItem.objects.for_user(self.owner).order_by("pk").values())

    def test_every_method_and_action_answers_404_and_changes_nothing(self) -> None:
        before = self.snapshot()
        requests = [
            ("get", detail(self.pending)),
            ("put", detail(self.pending)),
            ("patch", detail(self.pending)),
            ("delete", detail(self.pending)),
            ("post", detail(self.pending, "purchase")),
            ("post", detail(self.bought, "unpurchase")),
        ]
        for method, url in requests:
            with self.subTest(method=method, url=url):
                response = getattr(self.api, method)(url, {"name": "invasão"}, format="json")

                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["code"], "not_found")

        self.assertEqual(self.snapshot(), before)

    def test_the_list_counters_and_bulk_action_never_touch_them(self) -> None:
        before = self.snapshot()

        self.assertEqual(self.api.get(URL).json()["count"], 0)
        self.assertEqual(self.api.get(f"{URL}counters/").json()["total"], 0)
        self.assertEqual(self.api.post(CLEAR).json(), {"removed": 0})
        self.assertEqual(self.snapshot(), before)
