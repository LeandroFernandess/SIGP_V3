"""Impacto e exclusão das compras ao desativar a seção (D-09, CA-03.5 e CA-03.8)."""

from sections import services as sections
from sections.purge import get_section_data
from shopping.models import ShoppingItem
from shopping.section_data import ShoppingData
from shopping.tests.support import URL, ShoppingApiTestCase, make_person

IMPACT = "/api/v1/sections/shopping/impact/"
SECTIONS = "/api/v1/sections/"


class SectionDataTests(ShoppingApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.create("segredo de Bruno", owner=self.other)
        for index in range(5):
            self.create(f"segredo {index}", is_purchased=index == 0)

    def test_the_app_registers_its_handler(self) -> None:
        self.assertIsInstance(get_section_data("shopping"), ShoppingData)

    def test_the_impact_counts_only_the_users_items_and_never_shows_content(self) -> None:
        body = self.api.get(IMPACT).json()

        self.assertEqual((body["has_data"], body["records"], body["files"]), (True, 5, 0))
        self.assertEqual(body["details"], ["5 itens"])
        self.assertNotIn("segredo", str(body))

    def test_the_impact_line_is_singular_for_one_and_absent_for_none(self) -> None:
        self.assertEqual(ShoppingData().impact(self.other).details, ("1 item",))
        impact = ShoppingData().impact(make_person("carla@example.com"))
        self.assertEqual((impact.records, impact.details), (0, ()))

    def test_disabling_purges_only_this_users_items_and_reactivating_starts_empty(self) -> None:
        """CA-03.5, na parte de Compras, e CA-03.8."""
        refused = self.api.put(SECTIONS, {"enabled": []}, format="json")
        self.assertEqual(refused.json()["code"], "confirm_delete_required")
        self.assertEqual(ShoppingItem.objects.count(), 6)

        with (
            self.assertLogs("sections", "INFO") as logs,
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.api.put(
                SECTIONS, {"enabled": [], "confirm_delete": ["shopping"]}, format="json"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ShoppingItem.objects.for_user(self.user).count(), 0)
        self.assertEqual(ShoppingItem.objects.for_user(self.other).count(), 1)
        self.assertEqual(
            logs.output,
            [f"INFO:sections:sections.purge user={self.user.pk} section=shopping rows=5 files=0"],
        )
        sections.set_enabled_sections(self.user, ["shopping"])
        self.assertEqual(self.api.get(URL).json()["count"], 0)
