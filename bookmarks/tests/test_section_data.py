"""Impacto e exclusão dos links ao desativar a seção (D-09)."""

from bookmarks.models import Bookmark
from bookmarks.section_data import BookmarkData
from bookmarks.tests.support import URL, BookmarkApiTestCase, make_person
from sections import services as sections
from sections.purge import get_section_data

IMPACT = "/api/v1/sections/bookmarks/impact/"
SECTIONS = "/api/v1/sections/"


class SectionDataTests(BookmarkApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.create("segredo de Bruno", owner=self.other)
        for index in range(3):
            self.create(f"segredo {index}", url=f"https://segredo{index}.example.com")

    def test_the_app_registers_its_handler(self) -> None:
        self.assertIsInstance(get_section_data("bookmarks"), BookmarkData)

    def test_the_impact_counts_only_the_users_links_and_never_shows_content(self) -> None:
        body = self.api.get(IMPACT).json()

        self.assertEqual((body["has_data"], body["records"], body["files"]), (True, 3, 0))
        self.assertEqual(body["details"], ["3 links"])
        self.assertNotIn("segredo", str(body))

    def test_the_impact_line_is_singular_for_one_and_absent_for_none(self) -> None:
        self.assertEqual(BookmarkData().impact(self.other).details, ("1 link",))
        impact = BookmarkData().impact(make_person("carla@example.com"))
        self.assertEqual((impact.records, impact.details), (0, ()))

    def test_disabling_purges_only_this_users_links_and_reactivating_starts_empty(self) -> None:
        refused = self.api.put(SECTIONS, {"enabled": []}, format="json")
        self.assertEqual(refused.json()["code"], "confirm_delete_required")
        self.assertEqual(Bookmark.objects.count(), 4)

        with (
            self.assertLogs("sections", "INFO") as logs,
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.api.put(
                SECTIONS, {"enabled": [], "confirm_delete": ["bookmarks"]}, format="json"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Bookmark.objects.for_user(self.user).count(), 0)
        self.assertEqual(Bookmark.objects.for_user(self.other).count(), 1)
        self.assertEqual(
            logs.output,
            [f"INFO:sections:sections.purge user={self.user.pk} section=bookmarks rows=3 files=0"],
        )
        sections.set_enabled_sections(self.user, ["bookmarks"])
        self.assertEqual(self.api.get(URL).json()["count"], 0)
