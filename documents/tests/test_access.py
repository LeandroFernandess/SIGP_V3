"""CA-SEC.1: registro de outra pessoa é 404 em todo método, e não muda."""

from typing import Any

from rest_framework.test import APIClient

from base.tests import samples
from base.tests.utils import make_user
from documents.models import Document
from documents.tests.support import (
    PDF,
    URL,
    DocumentApiTestCase,
    detail,
    download,
    make_person,
)
from sections.models import SectionPreference


class OtherUsersDocumentTests(DocumentApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.owner = make_person("dona@example.com")
        self.theirs = self.create("de outra pessoa", owner=self.owner, category="health")

    def snapshot(self) -> tuple[list[Any], list[str], bytes]:
        rows = list(Document.objects.for_user(self.owner).order_by("pk").values())
        return rows, self.files(), self.bytes_of(self.theirs)

    def test_every_method_answers_404_and_changes_nothing(self) -> None:
        before = self.snapshot()
        calls = [
            ("get", detail(self.theirs)),
            ("put", detail(self.theirs)),
            ("patch", detail(self.theirs)),
            ("delete", detail(self.theirs)),
            ("get", download(self.theirs)),
        ]
        for method, url in calls:
            with self.subTest(method=method, url=url), self.captureOnCommitCallbacks(execute=True):
                data = {"name": "invasão", "file": samples.upload("x.pdf", PDF)}

                response = getattr(self.api, method)(url, data, format="multipart")

                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["code"], "not_found")

        self.assertEqual(self.snapshot(), before)

    def test_the_list_the_filter_and_the_search_never_show_them(self) -> None:
        for query in ("", "?category=health", "?search=outra"):
            with self.subTest(query):
                self.assertEqual(self.api.get(f"{URL}{query}").json()["count"], 0)


class AccessTests(DocumentApiTestCase):
    def calls(self) -> list[tuple[str, str]]:
        document = self.create()
        return [
            ("get", URL),
            ("post", URL),
            ("get", f"{URL}options/"),
            ("get", detail(document)),
            ("put", detail(document)),
            ("patch", detail(document)),
            ("delete", detail(document)),
            ("get", download(document)),
        ]

    def assert_refused(self, client: APIClient, status: int, code: str) -> None:
        for method, url in self.calls():
            with self.subTest(method=method, url=url):
                response = getattr(client, method)(url, {"name": "x"}, format="json")

                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["code"], code)

    def test_without_a_session_401(self) -> None:
        self.assert_refused(APIClient(), 401, "not_authenticated")

    def test_with_the_onboarding_pending_403(self) -> None:
        client = APIClient()
        client.force_authenticate(make_user("novo@example.com"))

        self.assert_refused(client, 403, "onboarding_required")

    def test_with_the_section_disabled_403_including_the_download(self) -> None:
        """RF03.7: os endpoints da seção respondem 403, inclusive o download."""
        calls = self.calls()
        # Direto na preferência: desativar pelo service apagaria o documento.
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)

        for method, url in calls:
            with self.subTest(method=method, url=url):
                response = getattr(self.api, method)(url, {"name": "x"}, format="json")

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["code"], "section_inactive")
