"""Não existe ``/media/`` (CA-11.3) e o envio tem teto (PRD §15.4)."""

import importlib
from collections.abc import Iterator
from contextlib import contextmanager

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import TestCase, override_settings
from django.urls import clear_url_caches

import core.settings
import core.urls
from base import files
from base.tests import samples
from base.tests.utils import make_user, use_temporary_media


@contextmanager
def urls_loaded_with(debug: bool) -> Iterator[None]:
    """Relê o URLconf com ``DEBUG`` no valor dado: ``static()`` só monta rota em debug."""
    try:
        with override_settings(DEBUG=debug):
            importlib.reload(core.urls)
            clear_url_caches()
            yield
    finally:
        importlib.reload(core.urls)
        clear_url_caches()


class NoMediaRouteTests(TestCase):
    def setUp(self) -> None:
        use_temporary_media(self)
        self.name = default_storage.save("users/u/avatar/foto.webp", ContentFile(b"conteudo"))
        default_storage.save("solto.txt", ContentFile(b"conteudo"))

    def test_there_is_no_public_media_url(self) -> None:
        # Sem ``MEDIA_URL`` no projeto. (O Django mostra "/" por causa do prefixo do
        # script, e essa rota é a da SPA, que não entrega arquivo nenhum.)
        self.assertFalse(hasattr(core.settings, "MEDIA_URL"))
        self.assertEqual(settings.MEDIA_URL, "/")

    def test_no_media_url_answers_200_with_or_without_debug(self) -> None:
        user = make_user("ana@example.com")
        paths = (
            "/media/",
            "/media",
            "/media/solto.txt",
            f"/media/{self.name}",
            "/media/avatars/x.jpg",
            "/MEDIA/solto.txt",
            "/media/../solto.txt",
        )
        for debug in (True, False):
            with urls_loaded_with(debug):
                for logged_in in (False, True):
                    if logged_in:
                        self.client.force_login(user)
                    else:
                        self.client.logout()
                    for path in paths:
                        for method in ("get", "head"):
                            with self.subTest(debug=debug, path=path, method=method):
                                response = getattr(self.client, method)(path)
                                content = getattr(response, "content", b"conteudo")
                                self.assertNotIn(b"conteudo", content)
                                if path.startswith("/media"):
                                    self.assertNotEqual(response.status_code, 200)


class UploadLimitTests(TestCase):
    def setUp(self) -> None:
        use_temporary_media(self)
        self.client.force_login(make_user("ana@example.com"))

    def test_django_keeps_the_prd_envelope_of_twelve_megabytes(self) -> None:
        twelve = 12 * files.MEGABYTE
        self.assertEqual(settings.DATA_UPLOAD_MAX_MEMORY_SIZE, twelve)
        self.assertEqual(settings.FILE_UPLOAD_MAX_MEMORY_SIZE, twelve)
        self.assertEqual(settings.UPLOAD_MAX_REQUEST_BYTES, twelve)
        self.assertGreater(twelve, files.DOCUMENT_MAX_BYTES)

    def test_a_request_over_the_envelope_is_refused_before_being_read(self) -> None:
        photo = samples.upload("a.png", bytes(13 * files.MEGABYTE))

        response = self.client.post("/api/v1/me/avatar/", {"avatar": photo})

        self.assertEqual(response.status_code, 413)
        self.assertEqual(
            response.json(),
            {
                "code": "request_too_large",
                "detail": "O envio é grande demais. O máximo por vez é 12 MB.",
                "fields": {},
            },
        )

    def test_a_huge_json_body_is_refused_the_same_way(self) -> None:
        response = self.client.generic(
            "PATCH",
            "/api/v1/me/",
            b'{"full_name": "' + b"x" * (13 * files.MEGABYTE) + b'"}',
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json()["code"], "request_too_large")

    @override_settings(UPLOAD_MAX_REQUEST_BYTES=10)
    def test_outside_the_api_the_answer_is_plain_text(self) -> None:
        response = self.client.post("/qualquer", {"campo": "x" * 100})

        self.assertEqual(response.status_code, 413)
        self.assertEqual(response["Content-Type"], "text/plain; charset=utf-8")

    def test_a_malformed_length_is_left_to_django(self) -> None:
        response = self.client.get("/health/", CONTENT_LENGTH="abc")

        self.assertEqual(response.status_code, 200)
