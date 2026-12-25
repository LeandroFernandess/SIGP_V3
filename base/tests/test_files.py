"""Infraestrutura de arquivos privados: ``base/files.py`` (PRD §15.4, D-14)."""

import io
import uuid
import warnings
import zipfile
from types import SimpleNamespace
from typing import IO, cast
from unittest import mock

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.migrations.writer import MigrationWriter
from django.http import FileResponse, Http404
from django.test import SimpleTestCase, TestCase
from PIL import Image, ImageFile

from base import files
from base.tests import samples
from base.tests.utils import make_user, stored_files, use_temporary_media


class UploadCase(SimpleTestCase):
    """Atalhos para aceitar e recusar arquivos."""

    def assertAccepted(self, name: str, content: bytes, policy: files.FilePolicy) -> None:
        upload = samples.upload(name, content)
        upload.read()  # o ponteiro no fim não pode atrapalhar
        files.validate_upload(upload, policy)
        self.assertEqual(upload.tell(), 0, "o ponteiro deve voltar ao início")

    def refusal(self, name: str, content: bytes, policy: files.FilePolicy) -> ValidationError:
        with self.assertRaises(ValidationError) as caught:
            files.validate_upload(samples.upload(name, content), policy)
        return caught.exception

    def assertRefused(self, name: str, content: bytes, policy: files.FilePolicy, code: str) -> None:
        self.assertEqual(self.refusal(name, content, policy).code, code, name)


class AcceptedTypesTests(UploadCase):
    def test_one_valid_file_of_every_document_type(self) -> None:
        for extension, content in samples.valid_samples().items():
            with self.subTest(extension=extension):
                self.assertAccepted(f"arquivo.{extension}", content, files.DOCUMENT)

    def test_exams_take_pdf_and_images_only(self) -> None:
        for extension, content in samples.valid_samples().items():
            with self.subTest(extension=extension):
                if extension in (
                    "pdf",
                    "jpg",
                    "jpeg",
                    "png",
                    "webp",
                    "gif",
                    "avif",
                    "heic",
                    "heif",
                ):
                    self.assertAccepted(f"laudo.{extension}", content, files.EXAM)
                else:
                    self.assertRefused(
                        f"laudo.{extension}", content, files.EXAM, "invalid_extension"
                    )

    def test_the_avatar_takes_jpeg_png_and_webp_only(self) -> None:
        for extension, content in samples.valid_samples().items():
            with self.subTest(extension=extension):
                if extension in ("jpg", "jpeg", "png", "webp"):
                    self.assertAccepted(f"foto.{extension}", content, files.AVATAR)
                else:
                    self.assertRefused(
                        f"foto.{extension}", content, files.AVATAR, "invalid_extension"
                    )

    def test_the_extension_ignores_case_and_is_returned_in_lowercase(self) -> None:
        upload = samples.upload("FOTO.PNG", samples.image_bytes("PNG"))

        self.assertEqual(files.validate_upload(upload, files.AVATAR), "png")

    def test_a_phone_photo_with_two_images_inside_is_a_jpeg(self) -> None:
        buffer = io.BytesIO()
        first, second = Image.new("RGB", (8, 8)), Image.new("RGB", (8, 8), "white")
        first.save(buffer, format="MPO", save_all=True, append_images=[second])

        self.assertAccepted("foto.jpg", buffer.getvalue(), files.AVATAR)

    def test_the_client_content_type_is_ignored(self) -> None:
        upload = samples.upload("foto.png", samples.image_bytes("PNG"), content_type="text/html")

        files.validate_upload(upload, files.AVATAR)


class RefusedContentTests(UploadCase):
    """Um conteúdo inválido para cada tipo: o nome não basta."""

    def test_one_invalid_file_of_every_type(self) -> None:
        valid = samples.valid_samples()
        for extension in valid:
            if extension == "csv":
                continue
            with self.subTest(extension=extension):
                self.assertRefused(
                    f"arquivo.{extension}", b"isto e so texto", files.DOCUMENT, "invalid_content"
                )
        self.assertRefused("dados.csv", b"a;b\x00c", files.DOCUMENT, "invalid_content")

    def test_a_right_signature_with_broken_content_is_refused(self) -> None:
        cases = {
            "png": b"\x89PNG\r\n\x1a\n" + b"x" * 64,
            "jpg": b"\xff\xd8\xff" + b"x" * 64,
            "gif": b"GIF89a",
            "webp": b"RIFF\x10\x00\x00\x00WEBPxxxx",
            "avif": b"\x00\x00\x00\x1cftypavif\x00\x00\x00\x00avifmif1miaf",
            "heic": b"\x00\x00\x00\x1cftypheic\x00\x00\x00\x00mif1heic",
            "docx": b"PK\x03\x04" + b"x" * 64,
        }
        for extension, content in cases.items():
            with self.subTest(extension=extension):
                self.assertRefused(f"a.{extension}", content, files.DOCUMENT, "invalid_content")

    def test_content_of_another_type_is_refused(self) -> None:
        valid = samples.valid_samples()
        cases = [
            ("foto.png", valid["jpg"]),
            ("foto.jpg", valid["png"]),
            ("foto.webp", valid["gif"]),
            ("foto.heic", valid["avif"]),
            ("foto.avif", valid["heic"]),
            ("planilha.xlsx", valid["docx"]),
            ("texto.docx", valid["xlsx"]),
            ("planilha.ods", valid["xlsx"]),
        ]
        for name, content in cases:
            with self.subTest(name=name):
                self.assertRefused(name, content, files.DOCUMENT, "invalid_content")

    def test_renamed_executables_and_archives_are_refused(self) -> None:
        executable = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 120
        cases = {
            "programa.pdf": executable,
            "programa.png": executable,
            "programa.csv": executable,
            "pacote.docx": samples.zip_bytes({"qualquer.txt": b"oi"}),
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                self.assertRefused(name, content, files.DOCUMENT, "invalid_content")

    def test_svg_and_html_never_pass(self) -> None:
        svg = b'<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg"><script/></svg>'
        html = b"<!DOCTYPE html><html><body>oi</body></html>"
        for policy in (files.AVATAR, files.EXAM, files.DOCUMENT):
            for name in ("desenho.svg", "pagina.html", "pagina.htm", "desenho.SVG"):
                with self.subTest(policy=policy.subject, name=name):
                    self.assertRefused(name, svg, policy, "invalid_extension")
        for name, content in (
            ("foto.png", svg),
            ("foto.jpg", html),
            ("laudo.pdf", svg),
            ("dados.csv", svg),
            ("dados.csv", b"\xef\xbb\xbf  \n<svg></svg>"),
            ("dados.csv", html),
        ):
            with self.subTest(name=name, content=content[:12]):
                self.assertRefused(name, content, files.DOCUMENT, "invalid_content")

    def test_a_csv_cannot_hide_markup_behind_padding_or_a_bom(self) -> None:
        for content in (
            b" " * 1500 + b"<html><script>alert(1)</script></html>",
            b"\r\n" * 2000 + b"<svg></svg>",
            b"<body><img src=x>",
            # O BOM seguido de um byte fora do UTF-8 cai no Latin-1.
            b"\xef\xbb\xbf<html>\xff",
        ):
            with self.subTest(content=content[:12], size=len(content)):
                self.assertRefused("dados.csv", content, files.DOCUMENT, "invalid_content")

    def test_a_csv_has_no_control_characters(self) -> None:
        for content in (bytes(range(1, 256)), b"a;b\x01", b"a;b\x1bc", b"a;b\x7f", b"a;b\x0c"):
            with self.subTest(content=content[:8]):
                self.assertRefused("dados.csv", content, files.DOCUMENT, "invalid_content")

    def test_text_csv_in_utf8_or_latin1_is_accepted(self) -> None:
        text = "nome;descrição\nAna;ação\n"
        cases = {
            "utf-8": text.encode(),
            "utf-8 com BOM": text.encode("utf-8-sig"),
            "latin-1": text.encode("latin-1"),
            "windows-1252 do Excel": "item;valor\ncafé;R$ 5,00 — “promoção” €\n".encode("cp1252"),
            "tab e CRLF": b"a\tb\r\n1\t2\r\n",
            "menor no meio": b"nome;regra\nAna;1<2\nBia;<3\n",
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                self.assertAccepted("dados.csv", content, files.DOCUMENT)

    def test_macro_files_and_unlisted_extensions_are_refused(self) -> None:
        content = samples.docx_bytes()
        for name in ("a.docm", "a.xlsm", "a.exe", "a.zip", "a.txt", "semextensao", "a."):
            with self.subTest(name=name):
                self.assertRefused(name, content, files.DOCUMENT, "invalid_extension")

    def test_a_macro_inside_a_document_is_refused(self) -> None:
        cases = {
            "a.docx": samples.docx_bytes(**{"word/vbaProject.bin": b"x"}),
            "a.xlsx": samples.xlsx_bytes(**{"xl/VBAProject.BIN": b"x"}),
            "a.ods": samples.ods_bytes(extra={"Basic/Standard/Module1.xml": b"<m/>"}),
            "b.ods": samples.ods_bytes(extra={"Scripts/python/x.py": b"print()"}),
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                self.assertRefused(name, content, files.DOCUMENT, "macro_not_allowed")

    def test_an_ods_with_only_the_empty_library_index_has_no_macro(self) -> None:
        content = samples.ods_bytes(
            extra={"Basic/script-lc.xml": b"<l/>", "Basic/Standard/script-lb.xml": b"<l/>"}
        )

        self.assertAccepted("a.ods", content, files.DOCUMENT)

    def test_a_macro_is_found_however_its_path_is_written(self) -> None:
        cases = [
            ("docx", "word\\vbaProject.bin"),
            ("docx", "./word/vbaProject.bin"),
            ("xlsx", "xl\\VBAProject.BIN"),
            ("ods", "./Basic/Standard/Module1.xml"),
            ("ods", ".//./Basic//Standard//Module1.xml"),
            ("ods", "Basic\\Standard\\Module1.xml"),
            ("ods", "Basic/Module1.xml"),
            ("ods", "Basic/Standard/Sub/Module1.xml"),
            ("ods", "Basic/Standard/script-lc.xml"),
            ("ods", "Basic/Standard/dialog.xdl"),
            ("ods", "./Scripts/python/x.py"),
        ]
        for extension, entry in cases:
            build = {"docx": samples.docx_bytes, "xlsx": samples.xlsx_bytes}
            content = (
                samples.ods_bytes(extra={entry: b"x"})
                if extension == "ods"
                else build[extension](**{entry: b"x"})
            )
            with self.subTest(entry=entry):
                self.assertRefused(f"a.{extension}", content, files.DOCUMENT, "macro_not_allowed")

    def test_the_library_index_and_folders_are_not_macros_however_written(self) -> None:
        content = samples.ods_bytes(
            extra={
                "Basic/": b"",
                "Basic/Standard/": b"",
                "Scripts/": b"",
                "./Basic/script-lc.xml": b"<l/>",
                "Basic\\Standard\\script-lb.xml": b"<l/>",
            }
        )

        self.assertAccepted("a.ods", content, files.DOCUMENT)

    def test_a_path_that_leaves_the_package_is_refused(self) -> None:
        for entry in (
            "word/../evil.xml",
            "../evil.xml",
            "word\\..\\evil.xml",
            "/etc/passwd",
            "\\evil.xml",
            "C:/evil.xml",
            "c:\\evil.xml",
            "./C:/evil.xml",
        ):
            with self.subTest(entry=entry):
                self.assertRefused(
                    "a.docx",
                    samples.docx_bytes(**{entry: b"x"}),
                    files.DOCUMENT,
                    "invalid_content",
                )

    def test_an_ods_has_exactly_one_mimetype(self) -> None:
        for first in ("mimetype", "./mimetype", "MIMETYPE"):
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as archive, warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)  # "Duplicate name" é o caso
                archive.writestr(first, b"text/plain")
                archive.writestr("mimetype", samples.ODS_MIMETYPE)
            with self.subTest(first=first):
                self.assertRefused("a.ods", buffer.getvalue(), files.DOCUMENT, "invalid_content")

    def test_the_main_entry_is_found_however_its_path_is_written(self) -> None:
        self.assertAccepted(
            "a.docx", samples.zip_bytes({"word\\document.xml": b"<w/>"}), files.DOCUMENT
        )
        self.assertAccepted(
            "a.ods",
            samples.zip_bytes({"./mimetype": samples.ODS_MIMETYPE}, stored=("./mimetype",)),
            files.DOCUMENT,
        )

    def test_office_files_need_their_main_entry(self) -> None:
        cases = {
            "a.docx": samples.zip_bytes({"word/outro.xml": b"<x/>"}),
            "a.xlsx": samples.zip_bytes({"xl/outro.xml": b"<x/>"}),
            "a.ods": samples.zip_bytes({"content.xml": b"<x/>"}),
            "texto.ods": samples.ods_bytes(mimetype=b"application/vnd.oasis.opendocument.text"),
            # O mimetype comprimido não é do formato; nada é descompactado.
            "b.ods": samples.zip_bytes({"mimetype": samples.ODS_MIMETYPE}),
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                self.assertRefused(name, content, files.DOCUMENT, "invalid_content")


class ZipLimitTests(UploadCase):
    def test_more_than_a_thousand_entries_are_refused(self) -> None:
        entries = {f"word/media/{index}.txt": b"" for index in range(files.MAX_ZIP_ENTRIES)}

        self.assertRefused(
            "a.docx", samples.docx_bytes(**entries), files.DOCUMENT, "archive_too_large"
        )

    def test_a_thousand_entries_are_accepted(self) -> None:
        # ``docx_bytes`` já traz duas entradas.
        entries = {f"word/media/{index}.txt": b"" for index in range(files.MAX_ZIP_ENTRIES - 2)}

        self.assertAccepted("a.docx", samples.docx_bytes(**entries), files.DOCUMENT)

    def test_the_declared_uncompressed_size_is_limited_without_unpacking(self) -> None:
        # Uma bomba de verdade: 101 MB de zeros cabem em cerca de 100 KB.
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("word/document.xml", b"<w/>")
            with archive.open("word/bomba.bin", "w") as entry:
                for _ in range(101):
                    entry.write(bytes(files.MEGABYTE))

        with mock.patch.object(zipfile.ZipFile, "read", side_effect=AssertionError("descompactou")):
            self.assertRefused("a.docx", buffer.getvalue(), files.DOCUMENT, "archive_too_large")


class SizeLimitTests(UploadCase):
    def test_the_limits_of_the_prd(self) -> None:
        self.assertEqual(files.AVATAR.max_bytes, 2 * 1024 * 1024)
        self.assertEqual(files.DOCUMENT.max_bytes, 10 * 1024 * 1024)
        self.assertEqual(files.EXAM.max_bytes, 10 * 1024 * 1024)

    def test_exactly_the_limit_passes_and_one_byte_more_does_not(self) -> None:
        header = b"%PDF-"
        for policy in (files.DOCUMENT, files.EXAM):
            with self.subTest(policy=policy.subject):
                self.assertAccepted("a.pdf", header + bytes(policy.max_bytes - len(header)), policy)
                self.assertRefused(
                    "a.pdf",
                    header + bytes(policy.max_bytes - len(header) + 1),
                    policy,
                    "file_too_large",
                )

    def test_the_message_tells_the_limit(self) -> None:
        error = self.refusal("a.png", bytes(files.AVATAR.max_bytes + 1), files.AVATAR)

        self.assertEqual(error.messages, ["A foto deve ter no máximo 2 MB."])
        error = self.refusal("a.pdf", bytes(files.DOCUMENT.max_bytes + 1), files.DOCUMENT)
        self.assertEqual(error.messages, ["O arquivo deve ter no máximo 10 MB."])

    def test_an_empty_file_is_refused(self) -> None:
        for name in ("a.csv", "a.pdf", "a.png"):
            with self.subTest(name=name):
                self.assertRefused(name, b"", files.DOCUMENT, "empty_file")

    def test_a_decompression_bomb_is_a_validation_error(self) -> None:
        with mock.patch.object(Image, "MAX_IMAGE_PIXELS", 10):
            self.assertRefused(
                "a.png", samples.image_bytes("PNG", (10, 10)), files.DOCUMENT, "image_too_large"
            )


def flat_png(width: int, height: int) -> bytes:
    """PNG liso em tons de cinza: muitos pixels, pouca memória no teste."""
    return samples.image_bytes("PNG", (width, height), mode="L")


class PixelLimitTests(UploadCase):
    """O teto de pixels é de cada política: só a foto é decodificada em memória."""

    def test_the_ceiling_of_each_policy(self) -> None:
        self.assertEqual(files.AVATAR.max_pixels, 16_000_000)
        self.assertEqual(files.DOCUMENT.max_pixels, 50_000_000)
        self.assertEqual(files.EXAM.max_pixels, 50_000_000)

    def test_a_photo_of_exactly_sixteen_megapixels_passes(self) -> None:
        self.assertAccepted("a.png", flat_png(4000, 4000), files.AVATAR)

    def test_above_sixteen_megapixels_is_refused_for_the_photo_only(self) -> None:
        content = flat_png(4097, 4097)

        error = self.refusal("a.png", content, files.AVATAR)

        self.assertEqual(error.code, "image_too_large")
        self.assertEqual(
            error.messages, ["A imagem é grande demais. Envie uma de até 16 megapixels."]
        )
        for policy in (files.DOCUMENT, files.EXAM):
            with self.subTest(policy=policy.kind):
                self.assertAccepted("a.png", content, policy)
        # Quem decodifica confere de novo, mesmo sem ``validate_upload`` antes.
        with self.assertRaises(ValidationError) as caught:
            files.reencode_image(samples.upload("a.png", content))
        self.assertEqual(caught.exception.code, "image_too_large")

    def test_documents_and_exams_stop_at_fifty_megapixels(self) -> None:
        limit, above = flat_png(8000, 6250), flat_png(8000, 6251)
        for policy in (files.DOCUMENT, files.EXAM):
            with self.subTest(policy=policy.kind):
                # Só o ``verify``: os pixels não são decodificados.
                with mock.patch.object(ImageFile.ImageFile, "load", side_effect=AssertionError):
                    self.assertAccepted("a.png", limit, policy)
                error = self.refusal("a.png", above, policy)
                self.assertEqual(error.code, "image_too_large")
                self.assertEqual(
                    error.messages,
                    ["A imagem é grande demais. Envie uma de até 50 megapixels."],
                )


class FileValidatorTests(SimpleTestCase):
    def test_works_as_a_field_validator_and_can_go_into_migrations(self) -> None:
        validator = files.FileValidator("avatar")

        validator(samples.upload("a.png", samples.image_bytes("PNG")))
        with self.assertRaises(ValidationError):
            validator(samples.upload("a.png", b"texto"))
        self.assertEqual(validator, files.FileValidator("avatar"))
        self.assertNotEqual(validator, files.FileValidator("document"))
        code, imports = MigrationWriter.serialize(validator)
        self.assertEqual(code, "base.files.FileValidator('avatar')")
        self.assertEqual(imports, {"import base.files"})


class UploadToTests(SimpleTestCase):
    def test_the_path_uses_the_owner_uuid_the_section_and_a_random_name(self) -> None:
        owner = SimpleNamespace(user_uuid=uuid.uuid4(), code="SIGP07")
        record = SimpleNamespace(owner=owner, pk=42)

        path = files.UploadTo("documents")(record, "Contrato de Ana SIGP07.PDF")

        parts = path.split("/")
        self.assertEqual(parts[:3], ["users", str(owner.user_uuid), "documents"])
        stem, extension = parts[3].split(".")
        self.assertEqual(extension, "pdf")
        self.assertEqual(uuid.UUID(stem).version, 4)
        for leaked in ("SIGP07", "Contrato", "Ana"):
            self.assertNotIn(leaked, path.removeprefix(f"users/{owner.user_uuid}/"))
        # O pk não vira nome; um "42" dentro do UUID aleatório é só coincidência.
        self.assertNotEqual(stem, str(record.pk))

    def test_the_user_is_its_own_owner(self) -> None:
        user = SimpleNamespace(user_uuid=uuid.uuid4())

        path = files.UploadTo("avatar")(user, "x.webp")

        self.assertTrue(path.startswith(f"users/{user.user_uuid}/avatar/"), path)
        self.assertLessEqual(len(path), 100)

    def test_every_call_gives_a_new_name(self) -> None:
        user = SimpleNamespace(user_uuid=uuid.uuid4())
        upload_to = files.UploadTo("avatar")

        self.assertNotEqual(upload_to(user, "a.webp"), upload_to(user, "a.webp"))

    def test_a_name_without_a_safe_extension_is_refused(self) -> None:
        user = SimpleNamespace(user_uuid=uuid.uuid4())
        for name in ("semextensao", "a.", "a.p/df", "a.ção"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                files.UploadTo("avatar")(user, name)

    def test_can_go_into_migrations(self) -> None:
        code, _ = MigrationWriter.serialize(files.UploadTo("avatar"))
        self.assertEqual(code, "base.files.UploadTo('avatar')")


class ContentTypeForTests(SimpleTestCase):
    def test_every_accepted_extension_has_its_type(self) -> None:
        for extension in files.DOCUMENT.extensions:
            with self.subTest(extension):
                content_type = files.content_type_for(f"users/u/documents/x.{extension}")

                self.assertNotEqual(content_type, "application/octet-stream")

    def test_the_type_comes_from_the_extension_in_any_case(self) -> None:
        self.assertEqual(files.content_type_for("Nota.PDF"), "application/pdf")
        self.assertEqual(files.content_type_for("a.b.jpeg"), "image/jpeg")
        self.assertEqual(files.content_type_for("planilha.csv"), "text/csv; charset=utf-8")

    def test_an_unknown_or_missing_extension_is_generic(self) -> None:
        for name in ("x.svg", "x.html", "sem-extensao", "pdf", ""):
            with self.subTest(name):
                self.assertEqual(files.content_type_for(name), "application/octet-stream")


class MediaCase(TestCase):
    def setUp(self) -> None:
        self.media = use_temporary_media(self)

    def store(self, name: str, content: bytes) -> str:
        return default_storage.save(name, ContentFile(content))

    def stored(self) -> list[str]:
        return stored_files(self.media)


class ProtectedResponseTests(MediaCase):
    def response(
        self, name: str, *, inline: bool = False, sandbox: bool = False, filename: str = ""
    ) -> FileResponse:
        field = SimpleNamespace(name=self.store(name, b"conteudo"), storage=default_storage)
        response = files.protected_file_response(
            field, inline=inline, sandbox=sandbox, filename=filename
        )
        # Fecha só o arquivo: ``response.close()`` fecharia a conexão do teste.
        self.addCleanup(cast(IO[bytes], response.file_to_stream).close)
        return response

    def test_by_default_it_is_an_attachment_that_no_cache_keeps(self) -> None:
        response = self.response("users/u/documents/x.pdf")

        self.assertEqual(response.getvalue(), b"conteudo")
        self.assertEqual(response["Content-Disposition"], "attachment")
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Cache-Control"], "private, no-store")
        self.assertNotIn("Content-Security-Policy", response)

    def test_a_download_name_is_used_only_when_given(self) -> None:
        response = self.response("users/u/documents/x.pdf", filename="Laudo de março.pdf")

        self.assertEqual(
            response["Content-Disposition"],
            "attachment; filename*=utf-8''Laudo%20de%20mar%C3%A7o.pdf",
        )

    def test_inline_with_sandbox_for_an_exam_report(self) -> None:
        response = self.response("users/u/health/x.pdf", inline=True, sandbox=True)

        self.assertEqual(response["Content-Disposition"], "inline")
        self.assertEqual(response["Content-Security-Policy"], "sandbox")

    def test_the_content_type_comes_from_what_the_server_stored(self) -> None:
        cases = {
            "webp": "image/webp",
            "jpg": "image/jpeg",
            "heic": "image/heic",
            "csv": "text/csv; charset=utf-8",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "bin": "application/octet-stream",
        }
        for extension, content_type in cases.items():
            with self.subTest(extension=extension):
                self.assertEqual(
                    self.response(f"users/u/documents/x.{extension}")["Content-Type"], content_type
                )

    def test_a_file_missing_from_the_disk_is_not_found(self) -> None:
        field = SimpleNamespace(name="users/u/avatar/sumiu.webp", storage=default_storage)

        with self.assertRaises(Http404):
            files.protected_file_response(field)

    def test_no_file_at_all_is_not_found(self) -> None:
        with self.assertRaises(Http404):
            files.protected_file_response(SimpleNamespace(name="", storage=default_storage))


class DeleteOnCommitTests(MediaCase):
    def test_the_file_leaves_the_disk_only_after_the_commit(self) -> None:
        name = self.store("users/u/documents/a.pdf", b"x")

        with self.captureOnCommitCallbacks(execute=True):
            files.delete_on_commit(default_storage, name)
            self.assertEqual(self.stored(), [name])

        self.assertEqual(self.stored(), [])

    def test_a_rollback_keeps_the_file(self) -> None:
        name = self.store("users/u/documents/a.pdf", b"x")

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            try:
                with transaction.atomic():
                    files.delete_on_commit(default_storage, name)
                    raise RuntimeError("desfaz")
            except RuntimeError:
                pass

        self.assertEqual(callbacks, [])
        self.assertEqual(self.stored(), [name])

    def test_an_empty_name_and_a_missing_file_are_not_errors(self) -> None:
        with self.captureOnCommitCallbacks(execute=True):
            files.delete_on_commit(default_storage, "")
            files.delete_on_commit(default_storage, "users/u/nada.pdf")

    def test_a_failure_to_delete_is_logged_without_the_path(self) -> None:
        with (
            mock.patch.object(default_storage, "delete", side_effect=OSError("disco")),
            self.assertLogs("base.files", "ERROR") as logs,
            self.captureOnCommitCallbacks(execute=True),
        ):
            files.delete_on_commit(default_storage, "users/segredo/a.pdf")

        self.assertNotIn("segredo", "".join(logs.output))


def pixel(image: Image.Image, position: tuple[int, int]) -> tuple[int, ...]:
    return cast("tuple[int, ...]", image.getpixel(position))


class ReencodeImageTests(SimpleTestCase):
    def reencode(self, content: bytes, name: str = "foto.png") -> Image.Image:
        result = files.reencode_image(samples.upload(name, content))
        data = result.read()
        self.assertEqual(result.name, "avatar.webp")
        image = Image.open(io.BytesIO(data))
        image.load()
        self.assertEqual(image.format, "WEBP")
        for key in ("exif", "icc_profile", "xmp", "comment"):
            self.assertNotIn(key, image.info)
        for marker in (b"EXIF", b"ICCP", b"XMP "):
            self.assertNotIn(marker, data)
        return image

    def test_a_one_megabyte_png_becomes_a_small_webp_of_at_most_512_pixels(self) -> None:
        source = samples.noise_png(600)
        self.assertGreater(len(source), files.MEGABYTE)

        result = files.reencode_image(samples.upload("foto.png", source))
        image = self.reencode(source)

        self.assertEqual(image.size, (512, 512))
        self.assertLess(result.size, len(source) // 2)

    def test_the_proportion_is_kept_and_a_small_photo_is_not_enlarged(self) -> None:
        self.assertEqual(self.reencode(samples.image_bytes("PNG", (1024, 256))).size, (512, 128))
        self.assertEqual(self.reencode(samples.image_bytes("PNG", (40, 30))).size, (40, 30))

    def test_the_exif_orientation_is_applied_and_the_metadata_removed(self) -> None:
        source = Image.new("RGB", (80, 40), "blue")
        source.paste((255, 0, 0), (0, 0, 40, 40))  # metade esquerda vermelha
        exif = Image.Exif()
        exif[0x0112] = 6  # girar 90° no sentido horário
        exif[0x010F] = "Fabricante Secreto"
        buffer = io.BytesIO()
        source.save(buffer, format="JPEG", exif=exif, comment=b"nota", quality=95)

        image = self.reencode(buffer.getvalue(), "foto.jpg").convert("RGB")

        self.assertEqual(image.size, (40, 80))
        top, bottom = pixel(image, (20, 10)), pixel(image, (20, 70))
        self.assertGreater(top[0], 200)
        self.assertGreater(bottom[2], 200)

    def test_transparency_is_preserved(self) -> None:
        image = self.reencode(samples.image_bytes("PNG", mode="RGBA"))

        self.assertEqual(image.mode, "RGBA")
        self.assertAlmostEqual(pixel(image, (5, 5))[3], 128, delta=4)

    def test_a_transparent_palette_keeps_the_transparency(self) -> None:
        source = Image.new("P", (16, 16), 1)
        source.putpalette([0, 0, 0, 255, 0, 0])
        buffer = io.BytesIO()
        source.save(buffer, format="PNG", transparency=1)

        self.assertEqual(pixel(self.reencode(buffer.getvalue()), (3, 3))[3], 0)

    def test_sixteen_bit_and_cmyk_images_keep_their_tones(self) -> None:
        buffer = io.BytesIO()
        Image.new("I;16", (8, 8), 32768).save(buffer, format="PNG")
        gray = cast(int, self.reencode(buffer.getvalue()).convert("L").getpixel((2, 2)))
        self.assertAlmostEqual(gray, 128, delta=3)

        buffer = io.BytesIO()
        Image.new("CMYK", (8, 8), (0, 255, 255, 0)).save(buffer, format="JPEG")
        red = pixel(self.reencode(buffer.getvalue(), "foto.jpg").convert("RGB"), (2, 2))
        self.assertGreater(red[0], 200)
        self.assertLess(red[1], 60)

    def test_a_twelve_megapixel_phone_photo_is_reencoded(self) -> None:
        source = samples.image_bytes("JPEG", (4000, 3000))

        self.assertEqual(self.reencode(source, "foto.jpg").size, (512, 384))

    def test_rgb_and_rgba_photos_are_not_copied_by_a_conversion(self) -> None:
        cases = {
            "foto.jpg": samples.image_bytes("JPEG"),
            "foto.png": samples.image_bytes("PNG", mode="RGBA"),
        }
        for name, content in cases.items():
            with (
                self.subTest(name=name),
                mock.patch.object(Image.Image, "convert", side_effect=AssertionError("copiou")),
            ):
                files.reencode_image(samples.upload(name, content))

    def test_gray_with_alpha_and_a_transparent_color_keep_the_transparency(self) -> None:
        gray, colored = io.BytesIO(), io.BytesIO()
        Image.new("LA", (16, 16), (100, 128)).save(gray, format="PNG")
        red = (255, 0, 0)
        Image.new("RGB", (16, 16), red).save(colored, format="PNG", transparency=red)

        self.assertAlmostEqual(pixel(self.reencode(gray.getvalue()), (3, 3))[3], 128, delta=4)
        self.assertEqual(pixel(self.reencode(colored.getvalue()), (3, 3))[3], 0)

    def test_only_the_first_frame_of_an_animation_stays(self) -> None:
        first, second = Image.new("RGB", (32, 32), "red"), Image.new("RGB", (32, 32), "blue")
        for fmt, name in (("PNG", "foto.png"), ("WEBP", "foto.webp")):
            with self.subTest(fmt=fmt):
                buffer = io.BytesIO()
                first.save(buffer, format=fmt, save_all=True, append_images=[second])

                image = self.reencode(buffer.getvalue(), name)

                self.assertFalse(getattr(image, "is_animated", False))
                self.assertGreater(pixel(image.convert("RGB"), (5, 5))[0], 200)

    def test_a_truncated_photo_is_a_validation_error(self) -> None:
        content = samples.noise_png(64)
        buffer = io.BytesIO()
        Image.open(io.BytesIO(content)).save(buffer, format="JPEG", quality=95)
        truncated = buffer.getvalue()[: len(buffer.getvalue()) // 2]

        with self.assertRaises(ValidationError) as caught:
            files.reencode_image(samples.upload("foto.jpg", truncated))

        self.assertEqual(caught.exception.code, "invalid_content")

    def test_only_the_avatar_formats_are_decoded(self) -> None:
        with self.assertRaises(ValidationError):
            files.reencode_image(samples.upload("foto.png", samples.image_bytes("HEIF")))


class UserPathTests(TestCase):
    def test_a_real_user_instance_gives_its_own_uuid(self) -> None:
        user = make_user("ana@example.com")

        path = files.UploadTo("avatar")(user, "a.webp")

        self.assertEqual(path.split("/")[1], str(user.user_uuid))
        self.assertNotIn(user.code, path)
