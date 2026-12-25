"""Regras de ``documents.services``: nome original, ícone e nenhum arquivo órfão."""

from unittest import mock

from django.db import DatabaseError
from django.test import SimpleTestCase

from base import files
from base.tests import samples
from documents import services
from documents.models import Document
from documents.tests.support import PDF, DocumentApiTestCase
from sections.models import SectionPreference
from sections.services import SectionInactive


class OriginalNameTests(SimpleTestCase):
    def test_keeps_only_the_file_name(self) -> None:
        for sent, kept in (
            ("nota.pdf", "nota.pdf"),
            ("C:\\pasta\\nota.pdf", "nota.pdf"),
            ("..\\..\\x.pdf", "x.pdf"),
            ("../../x.pdf", "x.pdf"),
            ("/etc/passwd.pdf", "passwd.pdf"),
            ("a/b\\c.pdf", "c.pdf"),
            ("  nota.pdf  ", "nota.pdf"),
            ("Relatório (2).PDF", "Relatório (2).PDF"),
        ):
            with self.subTest(sent):
                self.assertEqual(services.original_name(sent), kept)

    def test_characters_that_break_a_header_are_dropped(self) -> None:
        self.assertEqual(services.original_name("no\r\nta\x00.pdf"), "nota.pdf")

    def test_an_empty_name_falls_back_to_the_extension(self) -> None:
        for sent in ("pasta/.pdf", "   .pdf", ".pdf", "C:\\.PDF"):
            with self.subTest(sent):
                self.assertEqual(services.original_name(sent), "arquivo.pdf")

    def test_a_name_longer_than_the_column_keeps_the_extension(self) -> None:
        name = services.original_name("a" * 400 + ".pdf")

        self.assertEqual(len(name), 255)
        self.assertTrue(name.endswith(".pdf"))


class FileKindTests(SimpleTestCase):
    def test_every_accepted_extension_has_a_kind(self) -> None:
        kinds = {
            extension: services.file_kind(f"x.{extension}")
            for extension in files.DOCUMENT.extensions
        }

        self.assertEqual(kinds["pdf"], "pdf")
        self.assertEqual(kinds["docx"], "document")
        for extension in files.IMAGE_EXTENSIONS:
            self.assertEqual(kinds[extension], "image", extension)
        for extension in ("xlsx", "xls", "ods", "csv"):
            self.assertEqual(kinds[extension], "spreadsheet", extension)

    def test_the_case_of_the_extension_does_not_matter(self) -> None:
        self.assertEqual(services.file_kind("x.JPG"), "image")


class WriteTests(DocumentApiTestCase):
    def test_nothing_is_written_when_the_section_is_off(self) -> None:
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)

        with self.assertRaises(SectionInactive):
            self.create()

        self.assertEqual(self.files(), [])

    def test_a_failed_creation_leaves_no_file_behind(self) -> None:
        with (
            mock.patch.object(Document, "save", side_effect=DatabaseError("sem banco")),
            self.assertRaises(DatabaseError),
        ):
            self.create()

        self.assertEqual(self.files(), [])

    def test_a_failed_replacement_keeps_the_old_file_only(self) -> None:
        document = self.create()
        old = document.file.name
        data = {"file": samples.upload("novo.pdf", PDF)}

        with (
            mock.patch.object(Document, "save", side_effect=DatabaseError("sem banco")),
            self.captureOnCommitCallbacks(execute=True),
            self.assertRaises(DatabaseError),
        ):
            services.update_document(self.user, document.pk, data)

        self.assertEqual(self.files(), [old])


class ModelTests(DocumentApiTestCase):
    def test_the_name_of_a_record_never_carries_its_content(self) -> None:
        document = self.create("segredo")

        self.assertEqual(str(document), f"{self.user.pk}:{document.pk}")

    def test_the_indexes_by_owner_exist(self) -> None:
        """PRD §10.2."""
        fields = [tuple(index.fields) for index in Document._meta.indexes]

        self.assertIn(("owner", "category"), fields)
        self.assertIn(("owner", "-created_at"), fields)

    def test_private_data_is_not_in_the_admin(self) -> None:
        """RF23."""
        from django.contrib import admin

        self.assertFalse(admin.site.is_registered(Document))
