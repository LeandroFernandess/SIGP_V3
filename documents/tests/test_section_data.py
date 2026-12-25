"""Impacto e exclusão dos documentos ao desativar a seção (D-09, CA-03.5)."""

from typing import Any

from documents.models import Document
from documents.section_data import DocumentData
from documents.tests.support import URL, DocumentApiTestCase, make_person
from sections import services as sections
from sections.purge import get_section_data
from shopping.models import ShoppingItem

SECTIONS = "/api/v1/sections/"
IMPACT = "/api/v1/sections/documents/impact/"


class SectionDataTests(DocumentApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.theirs = self.create("segredo de Bruno", owner=self.other, filename="bruno.pdf")
        self.mine = [
            self.create(f"segredo {index}", filename=f"segredo-{index}.pdf") for index in range(2)
        ]

    def disable(self, **data: Any) -> Any:
        return self.api.put(SECTIONS, data, format="json")

    def test_the_app_registers_its_handler(self) -> None:
        self.assertIsInstance(get_section_data("documents"), DocumentData)

    def test_the_impact_counts_files_and_size_and_never_shows_content(self) -> None:
        body = self.api.get(IMPACT).json()

        size = sum(document.size_bytes for document in self.mine)
        self.assertEqual(
            (body["has_data"], body["records"], body["files"], body["size_bytes"]),
            (True, 2, 2, size),
        )
        self.assertEqual(body["details"], ["2 documentos", "2 arquivos, 1 KB"])
        self.assertNotIn("segredo", str(body))

    def test_the_impact_lines_are_singular_for_one_and_absent_for_none(self) -> None:
        self.assertEqual(
            DocumentData().impact(self.other).details, ("1 documento", "1 arquivo, 1 KB")
        )
        empty = DocumentData().impact(make_person("carla@example.com"))
        self.assertEqual(
            (empty.records, empty.files, empty.size_bytes, empty.details), (0, 0, 0, ())
        )

    def test_without_confirmation_nothing_is_deleted(self) -> None:
        response = self.disable(enabled=[])

        self.assertEqual(response.json()["code"], "confirm_delete_required")
        self.assertEqual(Document.objects.count(), 3)
        self.assertEqual(len(self.files()), 3)

    def test_purge_removes_only_this_users_records_and_files_after_the_commit(self) -> None:
        with self.captureOnCommitCallbacks() as callbacks:
            response = self.disable(enabled=[], confirm_delete=["documents"])
        self.assertEqual(response.status_code, 200, response.content)
        # Antes do commit os arquivos continuam no disco.
        self.assertEqual(len(self.files()), 3)

        with self.assertLogs("sections", "INFO") as logs:
            for callback in callbacks:
                callback()

        self.assertEqual(Document.objects.for_user(self.user).count(), 0)
        self.assertEqual(Document.objects.for_user(self.other).count(), 1)
        self.assertEqual(self.files(), [self.theirs.file.name])
        self.assertEqual(
            logs.output,
            [f"INFO:sections:sections.purge user={self.user.pk} section=documents rows=2 files=2"],
        )
        self.assertNotIn("segredo", "".join(logs.output))

    def test_disabling_shopping_and_documents_removes_seven_records_and_two_files(self) -> None:
        """CA-03.5, com as duas seções de verdade."""
        sections.set_enabled_sections(self.user, ["shopping", "documents"])
        for index in range(5):
            ShoppingItem.objects.create(owner=self.user, name=f"item {index}")

        with self.captureOnCommitCallbacks(execute=True):
            response = self.disable(enabled=[], confirm_delete=["shopping", "documents"])

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(ShoppingItem.objects.for_user(self.user).count(), 0)
        self.assertEqual(Document.objects.for_user(self.user).count(), 0)
        self.assertEqual(self.files(), [self.theirs.file.name])

        sections.set_enabled_sections(self.user, ["shopping", "documents"])
        self.assertEqual(self.api.get(URL).json()["count"], 0)
        self.assertEqual(self.api.get("/api/v1/shopping/").json()["count"], 0)
