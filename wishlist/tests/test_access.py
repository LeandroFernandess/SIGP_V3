"""CA-SEC.1: registro de outra pessoa é 404 em todo método, e não muda."""

from decimal import Decimal
from typing import Any

from wishlist.models import WishlistItem
from wishlist.tests.support import SUMMARY, URL, WishlistApiTestCase, detail, make_person


class OtherUsersItemTests(WishlistApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.owner = make_person("dona@example.com")
        self.theirs = self.create(
            "de outra pessoa", owner=self.owner, estimated_price=Decimal("500")
        )

    def snapshot(self) -> list[Any]:
        return list(WishlistItem.objects.for_user(self.owner).order_by("pk").values())

    def test_every_method_answers_404_and_changes_nothing(self) -> None:
        before = self.snapshot()
        for method in ("get", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.api, method)(
                    detail(self.theirs), {"title": "invasão"}, format="json"
                )

                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["code"], "not_found")

        self.assertEqual(self.snapshot(), before)

    def test_the_list_and_the_sum_never_include_them(self) -> None:
        self.assertEqual(self.api.get(URL).json()["count"], 0)
        self.assertEqual(self.api.get(SUMMARY).json()["total"], "0.00")
