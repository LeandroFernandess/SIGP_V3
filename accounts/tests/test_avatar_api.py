"""Foto de perfil: ``/api/v1/me/avatar/`` (RF04.2, CA-04.1 a CA-04.3, PRD §15.4)."""

import io
import threading
import time
import uuid
from typing import Any
from unittest import mock

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import connections
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from drf_spectacular.generators import SchemaGenerator
from PIL import Image

from accounts import services
from accounts.models import User
from accounts.tests.api import SESSION_URL, AuthApiTestCase, csrf_client
from base import files
from base.tests import samples
from base.tests.utils import make_user, stored_files, use_temporary_media

URL = "/api/v1/me/avatar/"
ME_URL = "/api/v1/me/"


class AvatarTestCase(AuthApiTestCase):
    def setUp(self) -> None:
        cache.clear()
        self.media = use_temporary_media(self)
        self.user = make_user("ana@example.com", full_name="Ana Souza")
        self.client.force_login(self.user)

    def send(self, name: str, content: bytes, client: Any = None) -> Any:
        with self.captureOnCommitCallbacks(execute=True):
            return (client or self.client).post(
                URL, {"avatar": samples.upload(name, content)}, format="multipart"
            )

    def remove(self) -> Any:
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.delete(URL)

    def stored(self) -> list[str]:
        return stored_files(self.media)

    def avatar_name(self) -> str:
        return User.objects.get(pk=self.user.pk).avatar.name or ""

    def download(self, url: str = URL) -> bytes:
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # Ler até o fim fecha o arquivo; ``close()`` fecharia a conexão do teste.
        return response.getvalue()


class UploadTests(AvatarTestCase):
    def test_a_one_megabyte_png_is_saved_reencoded_and_shown(self) -> None:
        source = samples.noise_png(600)

        response = self.send("minha foto.png", source)

        self.assertEqual(response.status_code, 200, response.content)
        name = self.avatar_name()
        self.assertEqual(self.stored(), [name])
        folder, stem = name.rsplit("/", 1)
        self.assertEqual(folder, f"users/{self.user.user_uuid}/avatar")
        self.assertTrue(stem.endswith(".webp"))
        self.assertEqual(uuid.UUID(stem.removesuffix(".webp")).version, 4)
        saved = (self.media / name).read_bytes()
        self.assertLess(len(saved), len(source))
        image = Image.open(io.BytesIO(saved))
        self.assertEqual((image.format, image.size), ("WEBP", (512, 512)))
        self.assertNotIn("exif", image.info)
        url = response.json()["avatar_url"]
        self.assertEqual(url, f"{URL}?v={stem.removesuffix('.webp')}")
        self.assertEqual(self.client.get(ME_URL).json()["avatar_url"], url)
        self.assertEqual(self.client.get(SESSION_URL).json()["user"]["avatar_url"], url)
        self.assertEqual(self.download(url), saved)

    def test_the_photo_is_served_inline_and_no_cache_keeps_it(self) -> None:
        self.send("a.jpg", samples.image_bytes("JPEG"))

        response = self.client.get(URL)
        response.getvalue()

        self.assertEqual(response["Content-Type"], "image/webp")
        self.assertEqual(response["Content-Disposition"], "inline")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Cache-Control"], "private, no-store")

    def test_replacing_removes_the_old_file_and_changes_the_url(self) -> None:
        first = self.send("a.png", samples.image_bytes("PNG")).json()["avatar_url"]
        old = self.avatar_name()

        second = self.send("b.webp", samples.image_bytes("WEBP")).json()["avatar_url"]

        self.assertNotEqual(first, second)
        self.assertNotEqual(self.avatar_name(), old)
        self.assertEqual(self.stored(), [self.avatar_name()])

    def test_other_profile_changes_keep_the_photo(self) -> None:
        self.send("a.png", samples.image_bytes("PNG"))
        name = self.avatar_name()

        self.client.patch(ME_URL, {"full_name": "Ana B.", "theme": "dark"}, format="json")

        self.assertEqual(self.avatar_name(), name)

    def test_what_is_not_a_photo_is_refused_on_the_field(self) -> None:
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        cases = {
            "texto.png": b"isto e um texto",
            "desenho.svg": svg,
            "desenho.png": svg,
            "pagina.jpg": b"<!DOCTYPE html><html></html>",
            "foto.gif": samples.image_bytes("GIF"),
            "foto.heic": samples.image_bytes("HEIF"),
            "foto.jpg": samples.image_bytes("PNG"),
            "vazio.png": b"",
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                response = self.send(name, content)

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertEqual(list(response.json()["fields"]), ["avatar"])
        self.assertEqual(self.stored(), [])
        self.assertEqual(self.avatar_name(), "")

    def test_a_refused_file_keeps_the_current_photo(self) -> None:
        self.send("a.png", samples.image_bytes("PNG"))
        name = self.avatar_name()

        self.send("b.png", b"texto")

        self.assertEqual(self.avatar_name(), name)
        self.assertEqual(self.stored(), [name])

    def test_a_truncated_photo_is_refused_not_a_server_error(self) -> None:
        buffer = io.BytesIO()
        Image.open(io.BytesIO(samples.noise_png(64))).save(buffer, format="JPEG")

        response = self.send("a.jpg", buffer.getvalue()[:600])

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(list(response.json()["fields"]), ["avatar"])

    def test_a_photo_over_two_megabytes_gets_its_own_message(self) -> None:
        response = self.send("a.png", b"\x89PNG\r\n\x1a\n" + bytes(files.AVATAR_MAX_BYTES))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["fields"], {"avatar": ["A foto deve ter no máximo 2 MB."]})

    def test_a_photo_over_sixteen_megapixels_gets_its_own_message(self) -> None:
        response = self.send("a.png", samples.image_bytes("PNG", (4097, 4097), mode="L"))

        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(
            response.json()["fields"],
            {"avatar": ["A imagem é grande demais. Envie uma de até 16 megapixels."]},
        )
        self.assertEqual(self.stored(), [])

    def test_the_field_is_required_and_only_multipart_is_taken(self) -> None:
        response = self.client.post(URL, {}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(list(response.json()["fields"]), ["avatar"])

        response = self.client.post(URL, {"avatar": "texto"}, format="multipart")
        self.assertEqual(list(response.json()["fields"]), ["avatar"])

        response = self.client.post(URL, {"avatar": "x"}, format="json")
        self.assertEqual(response.status_code, 415)

    def test_nothing_is_left_behind_if_the_account_cannot_be_saved(self) -> None:
        self.send("a.png", samples.image_bytes("PNG"))
        name = self.avatar_name()

        with (
            mock.patch.object(User, "save", side_effect=RuntimeError("banco")),
            self.assertRaises(RuntimeError),
            self.captureOnCommitCallbacks(execute=True),
        ):
            services.set_avatar(self.user, ContentFile(b"novo", name="avatar.webp"))

        self.assertEqual(self.stored(), [name])
        self.assertEqual(self.avatar_name(), name)


class AvatarModelTests(TestCase):
    """O campo também se valida sozinho, para o que não passar pelo serializer."""

    def setUp(self) -> None:
        self.media = use_temporary_media(self)
        self.user = make_user("ana@example.com")

    def test_the_field_carries_the_file_validator(self) -> None:
        validators = User._meta.get_field("avatar").validators

        self.assertIn(files.FileValidator("avatar"), validators)

    def test_full_clean_takes_the_stored_photo(self) -> None:
        upload = samples.upload("a.png", samples.image_bytes("PNG"))
        services.set_avatar(self.user, files.reencode_image(upload))
        user = User.objects.get(pk=self.user.pk)
        self.addCleanup(user.avatar.close)

        user.full_clean()

    def test_full_clean_refuses_what_the_validator_refuses(self) -> None:
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
        too_big = b"\x89PNG\r\n\x1a\n" + bytes(files.AVATAR_MAX_BYTES)
        cases = {
            "texto.png": (b"isto e um texto", "invalid_content"),
            "desenho.svg": (svg, "invalid_extension"),
            "desenho.png": (svg, "invalid_content"),
            "grande.png": (too_big, "file_too_large"),
        }
        for name, (content, code) in cases.items():
            with self.subTest(name=name):
                self.user.avatar = samples.upload(name, content)

                with self.assertRaises(ValidationError) as caught:
                    self.user.full_clean()

                errors = caught.exception.error_dict
                self.assertEqual(list(errors), ["avatar"])
                self.assertIn(code, [error.code for error in errors["avatar"]])

    def test_save_does_not_run_the_field_validation(self) -> None:
        self.user.avatar = samples.upload("texto.png", b"isto e um texto")

        self.user.save()

        self.assertEqual(len(stored_files(self.media)), 1)


class RemovalTests(AvatarTestCase):
    def test_removing_deletes_the_file_and_brings_back_the_initials(self) -> None:
        self.send("a.png", samples.image_bytes("PNG"))

        response = self.remove()

        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(response.json()["avatar_url"])
        self.assertEqual(self.stored(), [])
        self.assertEqual(self.avatar_name(), "")
        self.assertIsNone(self.client.get(SESSION_URL).json()["user"]["avatar_url"])
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["code"], "not_found")

    def test_removing_without_a_photo_answers_the_same(self) -> None:
        response = self.remove()

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["avatar_url"])

    def test_a_file_missing_from_the_disk_is_not_found(self) -> None:
        self.send("a.png", samples.image_bytes("PNG"))
        default_storage.delete(self.avatar_name())

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["code"], "not_found")

    def test_deleting_the_account_deletes_the_file(self) -> None:
        self.send("a.png", samples.image_bytes("PNG"))

        with self.captureOnCommitCallbacks(execute=True):
            User.objects.get(pk=self.user.pk).delete()

        self.assertEqual(self.stored(), [])


class AvatarAccessTests(AvatarTestCase):
    """CA-11.3 e o isolamento: a foto de B não sai por caminho nenhum."""

    def setUp(self) -> None:
        super().setUp()
        self.other = make_user("bruno@example.com")
        other = self.client_class()
        other.force_login(self.other)
        self.send("b.png", samples.image_bytes("PNG", (33, 33)), client=other)
        self.other_name = User.objects.get(pk=self.other.pk).avatar.name or ""
        self.other_bytes = (self.media / self.other_name).read_bytes()

    def test_without_a_session_nothing_is_served(self) -> None:
        self.client.logout()
        for method in ("get", "post", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(URL)
                self.assertEqual(response.status_code, 401)
        self.assertEqual(self.stored(), [self.other_name])

    def test_a_logged_in_user_only_ever_gets_the_own_photo(self) -> None:
        self.assertEqual(self.client.get(URL).status_code, 404)
        stem = self.other_name.rsplit("/", 1)[1].removesuffix(".webp")
        self.assertEqual(self.client.get(f"{URL}?v={stem}").status_code, 404)

        self.send("a.png", samples.image_bytes("PNG", (20, 20)))

        self.assertNotEqual(self.download(f"{URL}?v={stem}"), self.other_bytes)
        self.remove()
        self.assertEqual(self.stored(), [self.other_name])

    def test_there_is_no_route_by_user_or_file(self) -> None:
        for url in (
            f"/api/v1/users/{self.other.pk}/avatar/",
            f"/api/v1/users/{self.other.code}/avatar/",
            f"/api/v1/me/avatar/{self.other.pk}/",
            f"/api/v1/me/avatar/{self.other_name}",
            f"/media/{self.other_name}",
            f"/static/{self.other_name}",
            f"/{self.other_name}",
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                if response.status_code == 200:
                    # Só a SPA pode responder 200, e ela não leva arquivo nenhum.
                    self.assertNotIn(b"WEBP", response.content)
                else:
                    self.assertIn(response.status_code, (404, 503))

    def test_writing_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        for response in (
            client.post(URL, {"avatar": samples.upload("a.png", b"x")}, format="multipart"),
            client.delete(URL),
        ):
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.json()["code"], "csrf_failed")

    def test_with_the_csrf_token_the_upload_works(self) -> None:
        client, token = csrf_client()
        client.force_login(self.user)
        client.get(SESSION_URL)
        token = client.cookies["csrftoken"].value

        with self.captureOnCommitCallbacks(execute=True):
            response = client.post(
                URL,
                {"avatar": samples.upload("a.png", samples.image_bytes("PNG"))},
                format="multipart",
                HTTP_X_CSRFTOKEN=token,
            )

        self.assertEqual(response.status_code, 200, response.content)


class ConcurrentUploadTests(TransactionTestCase):
    """Dois envios ao mesmo tempo não podem deixar um arquivo sem dono."""

    def setUp(self) -> None:
        self.media = use_temporary_media(self)
        self.user = make_user("ana@example.com")

    def test_only_the_file_on_record_survives(self) -> None:
        real_save = default_storage.save
        errors: list[BaseException] = []

        def slow_save(*args: Any, **kwargs: Any) -> str:
            time.sleep(0.3)  # sem a trava, os dois leriam o mesmo arquivo anterior
            return real_save(*args, **kwargs)

        def send() -> None:
            try:
                services.set_avatar(
                    User.objects.get(pk=self.user.pk), ContentFile(b"x", name="avatar.webp")
                )
            except BaseException as error:
                errors.append(error)
            finally:
                connections.close_all()

        services.set_avatar(self.user, ContentFile(b"antigo", name="avatar.webp"))
        with mock.patch.object(default_storage, "save", side_effect=slow_save):
            threads = [threading.Thread(target=send) for _ in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=20)

        self.assertEqual(errors, [])
        self.assertEqual(stored_files(self.media), [User.objects.get(pk=self.user.pk).avatar.name])


class AvatarContractTests(SimpleTestCase):
    def test_removing_is_documented_as_returning_the_profile(self) -> None:
        schema = SchemaGenerator().get_schema(request=None, public=True)
        responses = schema["paths"]["/api/v1/me/avatar/"]["delete"]["responses"]

        self.assertEqual(list(responses), ["200"])
        self.assertEqual(
            responses["200"]["content"]["application/json"]["schema"],
            {"$ref": "#/components/schemas/Profile"},
        )
