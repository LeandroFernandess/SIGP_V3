"""Envio, edição, substituição, exclusão, filtros e download de ``/api/v1/documents/`` (RF11)."""

import re
from typing import Any
from urllib.parse import quote

from django.db import models, transaction
from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests import samples
from documents.models import Document
from documents.tests.support import (
    PDF,
    URL,
    DocumentApiTestCase,
    detail,
    download,
    make_person,
)

MEGABYTE = 1024 * 1024

#: Extensão aceita → (tipo gravado, ícone da tela).
EXPECTED_TYPES = {
    "pdf": ("application/pdf", "pdf"),
    "jpg": ("image/jpeg", "image"),
    "jpeg": ("image/jpeg", "image"),
    "png": ("image/png", "image"),
    "webp": ("image/webp", "image"),
    "gif": ("image/gif", "image"),
    "avif": ("image/avif", "image"),
    "heic": ("image/heic", "image"),
    "heif": ("image/heif", "image"),
    "docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "document",
    ),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "spreadsheet"),
    "xls": ("application/vnd.ms-excel", "spreadsheet"),
    "ods": ("application/vnd.oasis.opendocument.spreadsheet", "spreadsheet"),
    "csv": ("text/csv; charset=utf-8", "spreadsheet"),
}
KIND_LABELS = {"pdf": "PDF", "image": "Imagem", "document": "Documento", "spreadsheet": "Planilha"}


def streamed(response: Any) -> bytes:
    """Os bytes de uma resposta em fluxo (o cliente de teste não os tipa)."""
    return b"".join(response.streaming_content)


CATEGORIES = [
    ("personal", "Pessoal"),
    ("professional", "Profissional"),
    ("government", "Governo"),
    ("property", "Imóvel"),
    ("vehicle", "Veículo"),
    ("financial", "Financeiro"),
    ("health", "Saúde"),
    ("education", "Educação"),
    ("other", "Outros"),
]

FIELDS = {
    "id",
    "name",
    "category",
    "category_label",
    "description",
    "original_filename",
    "content_type",
    "size_bytes",
    "file_kind",
    "file_kind_label",
    "created_at",
    "updated_at",
}


class CreateTests(DocumentApiTestCase):
    def test_stores_the_file_privately_and_describes_it(self) -> None:
        response = self.send(description="assinado")

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(set(body), FIELDS)
        self.assertEqual(
            (body["name"], body["category"], body["category_label"], body["description"]),
            ("Contrato", "other", "Outros", "assinado"),
        )
        self.assertEqual(
            (body["original_filename"], body["size_bytes"], body["file_kind"]),
            ("contrato.pdf", len(PDF), "pdf"),
        )
        # CA-SEC.3
        self.assertTrue(body["created_at"])
        self.assertTrue(body["updated_at"])
        document = Document.objects.get(pk=body["id"])
        self.assertRegex(
            document.file.name,
            rf"^users/{self.user.user_uuid}/documents/[0-9a-f-]{{36}}\.pdf$",
        )
        self.assertEqual(self.files(), [document.file.name])
        self.assertEqual(self.bytes_of(document), PDF)
        # Nada do caminho de armazenamento sai na resposta.
        self.assertNotIn("users/", response.content.decode())

    def test_the_browser_content_type_is_never_trusted(self) -> None:
        body = self.send().json()

        self.assertEqual(body["content_type"], "application/pdf")

    def test_the_client_cannot_choose_the_metadata(self) -> None:
        body = self.send(
            original_filename="outro.exe", content_type="text/html", size_bytes=1, file_kind="image"
        ).json()

        self.assertEqual(
            (body["original_filename"], body["content_type"], body["size_bytes"]),
            ("contrato.pdf", "application/pdf", len(PDF)),
        )

    def test_the_record_points_to_its_owner_by_the_foreign_key(self) -> None:
        """CA-02.6."""
        created = self.send().json()

        document = Document.objects.get(pk=created["id"])
        field = Document._meta.get_field("owner")
        self.assertIsInstance(field, models.ForeignKey)
        self.assertIs(field.related_model, type(self.user))
        self.assertEqual(document.owner_id, self.user.pk)

    def test_an_owner_sent_by_the_client_is_ignored(self) -> None:
        """CA-SEC.4."""
        other = make_person("bruno@example.com")

        response = self.send(owner=other.pk, owner_id=other.pk)

        self.assertEqual(response.status_code, 201)
        document = Document.objects.get(pk=response.json()["id"])
        self.assertEqual(document.owner, self.user)
        self.assertIn(str(self.user.user_uuid), document.file.name)
        self.assertFalse(Document.objects.for_user(other).exists())

    def test_only_the_name_of_the_original_file_is_kept(self) -> None:
        for sent, kept in (
            ("C:\\pasta\\nota.pdf", "nota.pdf"),
            ("../../x.pdf", "x.pdf"),
            ("Relatório anual 2026.pdf", "Relatório anual 2026.pdf"),
        ):
            with self.subTest(sent):
                body = self.send(sent).json()

                self.assertEqual(body["original_filename"], kept)

    def test_a_long_original_name_is_accepted(self) -> None:
        """O limite do caminho gravado (150) não vale para o nome que a pessoa deu."""
        name = "a" * 200 + ".pdf"

        response = self.send(name)

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["original_filename"], name)

    def test_invalid_payloads_answer_400_on_the_field(self) -> None:
        """CA-SEC.2."""
        cases: dict[str, tuple[dict[str, Any], str]] = {
            "nome vazio": ({"name": ""}, "name"),
            "nome só com espaços": ({"name": "    "}, "name"),
            "nome longo demais": ({"name": "a" * 201}, "name"),
            "categoria inventada": ({"category": "lazer"}, "category"),
            "descrição longa demais": ({"description": "a" * 2001}, "description"),
        }
        for label, (fields, field) in cases.items():
            with self.subTest(label):
                response = self.send(**fields)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(set(response.json()["fields"]), {field})

        self.assertFalse(Document.objects.exists())
        self.assertEqual(self.files(), [])

    def test_name_and_file_are_required(self) -> None:
        for data, format_, fields in (
            ({"file": samples.upload("a.pdf", PDF)}, "multipart", {"name"}),
            ({"name": "Sem arquivo"}, "multipart", {"file"}),
            ({"name": "Sem arquivo", "file": "texto"}, "json", {"file"}),
            ({}, "multipart", {"name", "file"}),
        ):
            with self.subTest(fields=fields, format=format_):
                response = self.api.post(URL, data, format=format_)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), fields)

        self.assertFalse(Document.objects.exists())

    def test_an_empty_file_is_refused(self) -> None:
        response = self.send(content=b"")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"file"})

    def test_the_longest_accepted_values_and_the_trimmed_ones(self) -> None:
        response = self.send(name="a" * 200, description="b" * 2000)
        self.assertEqual(response.status_code, 201, response.content)

        trimmed = self.send(name="  Contrato  ").json()
        self.assertEqual(trimmed["name"], "Contrato")

    def test_every_write_requires_csrf(self) -> None:
        document = self.create()
        client, _ = csrf_client()
        client.force_login(self.user)
        data = {"name": "x", "file": samples.upload("a.pdf", PDF)}

        for method, url in (
            ("post", URL),
            ("patch", detail(document)),
            ("delete", detail(document)),
        ):
            with self.subTest(method=method):
                response = getattr(client, method)(url, data, format="multipart")

                self.assertEqual(response.json()["code"], "csrf_failed")

        self.assertEqual(Document.objects.count(), 1)


class AcceptedAndRefusedTypeTests(DocumentApiTestCase):
    """CA-11.4 e a matriz de testes obrigatórios do §15.4."""

    def test_a_valid_file_of_each_type_is_accepted(self) -> None:
        samples_by_extension = samples.valid_samples()
        self.assertEqual(set(samples_by_extension), set(EXPECTED_TYPES))
        for extension, content in samples_by_extension.items():
            content_type, kind = EXPECTED_TYPES[extension]
            with self.subTest(extension):
                response = self.send(f"arquivo.{extension.upper()}", content)

                self.assertEqual(response.status_code, 201, response.content)
                body = response.json()
                self.assertEqual(
                    (body["content_type"], body["file_kind"], body["file_kind_label"]),
                    (content_type, kind, KIND_LABELS[kind]),
                )
                self.assertTrue(
                    Document.objects.get(pk=body["id"]).file.name.endswith(f".{extension}")
                )

    def test_dangerous_or_disguised_files_are_refused(self) -> None:
        cases = {
            "DOCX com macro": ("a.docx", samples.docx_bytes(**{"word/vbaProject.bin": b"x"})),
            "XLSX com macro": ("a.xlsx", samples.xlsx_bytes(**{"xl/vbaProject.bin": b"x"})),
            "docm": ("a.docm", samples.docx_bytes()),
            "xlsm": ("a.xlsm", samples.xlsx_bytes()),
            "svg": ("a.svg", b'<svg xmlns="http://www.w3.org/2000/svg"/>'),
            "html": ("a.html", b"<html></html>"),
            "texto como png": ("a.png", b"apenas texto"),
            "exe renomeado": ("a.pdf", b"MZ\x90\x00" + b"\x00" * 100),
            "zip renomeado": ("a.docx", samples.zip_bytes({"leia-me.txt": b"oi"})),
            "svg como csv": ("a.csv", b"<svg/>"),
            "sem extensão": ("arquivo", PDF),
        }
        for label, (filename, content) in cases.items():
            with self.subTest(label):
                response = self.send(filename, content)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {"file"})

        self.assertFalse(Document.objects.exists())
        self.assertEqual(self.files(), [])


class SizeTests(DocumentApiTestCase):
    def test_a_pdf_of_11_mb_is_refused_on_the_file_field(self) -> None:
        """CA-11.1."""
        content = b"%PDF-1.7\n" + b"0" * (11 * MEGABYTE)

        response = self.send("grande.pdf", content)

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(
            response.json()["fields"], {"file": ["O arquivo deve ter no máximo 10 MB."]}
        )
        self.assertEqual(self.files(), [])

    def test_exactly_10_mb_is_accepted(self) -> None:
        content = b"%PDF-" + b"0" * (10 * MEGABYTE - 5)

        response = self.send("limite.pdf", content)

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["size_bytes"], 10 * MEGABYTE)


class EditTests(DocumentApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.document = self.create(
            "antes", filename="antigo.pdf", category="health", description="nota"
        )
        self.old_file = self.document.file.name

    def test_edits_only_the_metadata_and_keeps_the_file(self) -> None:
        for format_ in ("json", "multipart"):
            with self.subTest(format_):
                response = self.api.patch(
                    detail(self.document), {"name": f"depois {format_}"}, format=format_
                )

                self.assertEqual(response.status_code, 200, response.content)
                self.document.refresh_from_db()
                self.assertEqual(
                    (self.document.name, self.document.category, self.document.description),
                    (f"depois {format_}", "health", "nota"),
                )
                self.assertEqual(self.document.file.name, self.old_file)
                self.assertEqual(response.json()["original_filename"], "antigo.pdf")
                self.assertEqual(self.files(), [self.old_file])

    def test_put_without_a_file_keeps_it(self) -> None:
        response = self.api.put(
            detail(self.document),
            {"name": "novo", "category": "vehicle", "description": ""},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["category_label"], "Veículo")
        self.assertEqual(self.files(), [self.old_file])

    def test_the_metadata_of_the_file_cannot_be_written(self) -> None:
        response = self.api.patch(
            detail(self.document),
            {"original_filename": "x.exe", "content_type": "text/html", "size_bytes": 1},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["original_filename"], "antigo.pdf")
        self.assertEqual(response.json()["content_type"], "application/pdf")

    def test_replacing_the_file_updates_the_metadata_and_removes_the_old_one(self) -> None:
        image = samples.image_bytes("PNG")
        for method in ("patch", "put"):
            with self.subTest(method):
                previous = Document.objects.get(pk=self.document.pk).file.name
                with self.captureOnCommitCallbacks(execute=True):
                    response = getattr(self.api, method)(
                        detail(self.document),
                        {"name": "foto", "file": samples.upload(f"{method}.PNG", image)},
                        format="multipart",
                    )

                self.assertEqual(response.status_code, 200, response.content)
                body = response.json()
                self.assertEqual(
                    (body["original_filename"], body["content_type"], body["size_bytes"]),
                    (f"{method}.PNG", "image/png", len(image)),
                )
                self.assertEqual(body["file_kind"], "image")
                self.document.refresh_from_db()
                self.assertNotEqual(self.document.file.name, previous)
                self.assertEqual(self.files(), [self.document.file.name])
                self.assertEqual(self.bytes_of(self.document), image)
                self.assertEqual(self.document.owner_id, self.user.pk)

    def test_the_old_file_is_only_removed_after_the_commit(self) -> None:
        with self.captureOnCommitCallbacks() as callbacks:
            self.api.patch(
                detail(self.document),
                {"file": samples.upload("novo.pdf", PDF)},
                format="multipart",
            )

        self.assertIn(self.old_file, self.files())
        self.assertEqual(len(self.files()), 2)
        for callback in callbacks:
            callback()
        self.assertEqual(len(self.files()), 1)
        self.assertNotIn(self.old_file, self.files())

    def test_a_rollback_keeps_the_old_file(self) -> None:
        with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
            self.api.patch(
                detail(self.document),
                {"file": samples.upload("novo.pdf", PDF)},
                format="multipart",
            )
            transaction.set_rollback(True)

        self.assertIn(self.old_file, self.files())
        self.document.refresh_from_db()
        self.assertEqual(self.document.file.name, self.old_file)

    def test_a_refused_replacement_changes_nothing(self) -> None:
        with self.captureOnCommitCallbacks(execute=True):
            response = self.api.patch(
                detail(self.document),
                {"name": "outro", "file": samples.upload("a.svg", b"<svg/>")},
                format="multipart",
            )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"file"})
        self.document.refresh_from_db()
        self.assertEqual((self.document.name, self.document.file.name), ("antes", self.old_file))
        self.assertEqual(self.files(), [self.old_file])

    def test_updated_at_moves_with_a_change(self) -> None:
        before = self.document.updated_at

        self.api.patch(detail(self.document), {"name": "depois"}, format="json")

        self.document.refresh_from_db()
        self.assertGreater(self.document.updated_at, before)


class DeleteTests(DocumentApiTestCase):
    """CA-11.2."""

    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.theirs = self.create("de Bruno", owner=self.other)
        self.keep = self.create("fica")
        self.document = self.create("sai")

    def test_removes_the_record_and_its_file_only(self) -> None:
        with self.captureOnCommitCallbacks(execute=True):
            response = self.api.delete(detail(self.document))

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Document.objects.filter(pk=self.document.pk).exists())
        self.assertFalse(self.document.file.storage.exists(self.document.file.name))
        self.assertEqual(self.files(), sorted([self.keep.file.name, self.theirs.file.name]))

    def test_the_file_goes_only_after_the_commit(self) -> None:
        with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
            self.api.delete(detail(self.document))
            transaction.set_rollback(True)

        self.assertTrue(Document.objects.filter(pk=self.document.pk).exists())
        self.assertTrue(self.document.file.storage.exists(self.document.file.name))

    def test_a_file_already_gone_does_not_stop_the_deletion(self) -> None:
        self.document.file.storage.delete(self.document.file.name)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.api.delete(detail(self.document))

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Document.objects.filter(pk=self.document.pk).exists())


class DownloadTests(DocumentApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.content = samples.image_bytes("PNG")
        self.document = self.create(
            "Foto", filename="Declaração de Imóvel 2026.png", content=self.content
        )

    def test_sends_the_bytes_as_an_attachment_with_the_original_name(self) -> None:
        response = self.api.get(download(self.document))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(streamed(response), self.content)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Cache-Control"], "private, no-store")
        disposition = response["Content-Disposition"]
        self.assertTrue(disposition.startswith("attachment;"), disposition)
        self.assertIn(f"filename*=utf-8''{quote('Declaração de Imóvel 2026.png')}", disposition)

    def test_a_plain_name_goes_quoted(self) -> None:
        document = self.create(filename="nota fiscal.pdf")

        response = self.api.get(download(document))
        streamed(response)  # consumir fecha o arquivo

        self.assertEqual(response["Content-Disposition"], 'attachment; filename="nota fiscal.pdf"')

    def test_the_type_follows_the_stored_extension(self) -> None:
        Document.objects.filter(pk=self.document.pk).update(content_type="text/html")

        response = self.api.get(download(self.document))
        streamed(response)  # consumir fecha o arquivo

        self.assertEqual(response["Content-Type"], "image/png")

    def test_a_browser_navigation_gets_the_file(self) -> None:
        response = self.api.get(
            download(self.document),
            HTTP_ACCEPT="text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        )
        streamed(response)  # consumir fecha o arquivo

        self.assertEqual(response.status_code, 200)

    def test_a_file_missing_from_disk_is_404(self) -> None:
        self.document.file.storage.delete(self.document.file.name)

        response = self.api.get(download(self.document))

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["code"], "not_found")

    def test_without_a_session_401_and_no_bytes(self) -> None:
        response = APIClient().get(download(self.document))

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["code"], "not_authenticated")
        self.assertNotIn(self.content, response.content)
        self.assertNotIn("Content-Disposition", response)

    def test_no_media_url_serves_the_file(self) -> None:
        """CA-11.3."""
        self.client.force_login(self.user)

        for path in (f"/media/{self.document.file.name}", "/media/"):
            with self.subTest(path):
                self.assertNotEqual(self.client.get(path).status_code, 200)


class ListTests(DocumentApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        other = make_person("bruno@example.com")
        self.create("Contrato de aluguel", category="property")
        self.create("IPVA do Carro", category="vehicle", description="contrato do seguro")
        self.create("Escritura É nossa", category="property", filename="contrato.pdf")
        self.create("Contrato de Bruno", category="property", owner=other)

    def names(self, query: str = "") -> list[str]:
        response = self.api.get(f"{URL}{query}")
        self.assertEqual(response.status_code, 200, response.content)
        return [row["name"] for row in response.json()["results"]]

    def test_lists_only_the_users_documents_newest_first(self) -> None:
        self.assertEqual(
            self.names(), ["Escritura É nossa", "IPVA do Carro", "Contrato de aluguel"]
        )

    def test_filters_by_category(self) -> None:
        self.assertEqual(
            self.names("?category=property"), ["Escritura É nossa", "Contrato de aluguel"]
        )
        self.assertEqual(self.names("?category=health"), [])

    def test_searches_the_name_only_ignoring_case(self) -> None:
        self.assertEqual(self.names("?search=CONTRATO"), ["Contrato de aluguel"])
        self.assertEqual(self.names("?search=carro"), ["IPVA do Carro"])
        self.assertEqual(self.names(f"?search={quote('é nossa')}"), ["Escritura É nossa"])
        self.assertEqual(self.names("?search=nada"), [])

    def test_combines_category_and_search(self) -> None:
        self.assertEqual(self.names("?category=property&search=contrato"), ["Contrato de aluguel"])
        self.assertEqual(self.names("?category=vehicle&search=contrato"), [])

    def test_empty_filters_are_no_filter(self) -> None:
        self.assertEqual(len(self.names("?category=&search=")), 3)
        self.assertEqual(len(self.names("?search=%20%20")), 3)

    def test_invalid_filters_answer_400_on_the_field(self) -> None:
        for query, field in (
            ("?category=lazer", "category"),
            ("?search=" + "a" * 201, "search"),
            ("?search=%00", "search"),
        ):
            with self.subTest(field):
                response = self.api.get(f"{URL}{query}")

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {field})

    def test_the_options_give_the_categories_in_the_order_of_rf11(self) -> None:
        """CA-11.5."""
        body = self.api.get(f"{URL}options/").json()

        self.assertEqual(
            body, {"categories": [{"value": v, "label": label} for v, label in CATEGORIES]}
        )


class PaginationTests(DocumentApiTestCase):
    """CA-SEC.5."""

    def test_twenty_per_page_and_the_queries_do_not_grow_with_the_records(self) -> None:
        self.create("primeiro")
        with self.assertNumQueries(3):  # seção ativa, contagem e a página
            self.api.get(URL)
        for index in range(24):
            self.create(f"documento {index:02}")

        with self.assertNumQueries(3):
            first = self.api.get(URL).json()
        second = self.api.get(f"{URL}?page=2").json()

        self.assertEqual((first["count"], len(first["results"])), (25, 20))
        self.assertEqual(len(second["results"]), 5)
        rows = first["results"] + second["results"]
        self.assertEqual(len({row["id"] for row in rows}), 25)


class UrlShapeTests(DocumentApiTestCase):
    def test_a_bad_id_is_404(self) -> None:
        for url in (f"{URL}abc/", f"{URL}abc/download/", f"{URL}999999/download/"):
            with self.subTest(url):
                self.assertEqual(self.api.get(url).status_code, 404)

    def test_the_download_is_read_only(self) -> None:
        document = self.create()

        response = self.api.post(download(document))

        self.assertEqual(response.status_code, 405)
        self.assertTrue(re.search(r"GET", response["Allow"]))
