"""CA-10.1: o laudo sai só para o dono, baixado ou aberto com ``sandbox`` (§15.4)."""

from typing import Any
from urllib.parse import quote

from django.test import override_settings
from django.utils.csp import CSP
from rest_framework.test import APIClient

from health.tests.support import PDF, HealthApiTestCase, make_person, report


def streamed(response: Any) -> bytes:
    """Os bytes de uma resposta em fluxo (o cliente de teste não os tipa)."""
    return b"".join(response.streaming_content)


class ReportTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.item = self.exam(filename="Laudo de João (março).pdf")

    def get(self, query: str = "") -> Any:
        return self.api.get(f"{report(self.item)}{query}")

    def assert_private(self, response: Any) -> None:
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Cache-Control"], "private, no-store")
        self.assertIn(quote("Laudo de João (março).pdf"), response["Content-Disposition"])

    def test_the_default_is_a_download_with_the_original_name(self) -> None:
        for query in ("", "?inline=0", "?inline=sim"):
            with self.subTest(query):
                response = self.get(query)

                self.assert_private(response)
                self.assertTrue(response["Content-Disposition"].startswith("attachment;"))
                self.assertNotIn("Content-Security-Policy", response)
                self.assertEqual(streamed(response), PDF)

    def test_opening_the_report_is_inline_and_sandboxed(self) -> None:
        response = self.get("?inline=1")

        self.assert_private(response)
        self.assertTrue(response["Content-Disposition"].startswith("inline;"))
        self.assertEqual(response["Content-Security-Policy"], "sandbox")
        self.assertEqual(streamed(response), PDF)

    @override_settings(SECURE_CSP={"default-src": [CSP.SELF]})
    def test_the_sandbox_survives_an_enforced_site_policy(self) -> None:
        response = self.get("?inline=1")

        self.assertEqual(response["Content-Security-Policy"], "sandbox")

    def test_another_person_gets_404_and_no_session_401(self) -> None:
        stranger = APIClient()
        stranger.force_authenticate(make_person("bruno@example.com"))
        for client, status in ((stranger, 404), (APIClient(), 401)):
            for query in ("", "?inline=1"):
                with self.subTest(status=status, query=query):
                    response = client.get(f"{report(self.item)}{query}")

                    self.assertEqual(response.status_code, status)
                    self.assertNotIn(b"%PDF", response.content)

    def test_a_file_missing_from_the_disk_is_404(self) -> None:
        self.item.report_file.storage.delete(self.item.report_file.name)

        self.assertEqual(self.get().status_code, 404)

    def test_there_is_no_public_media_route(self) -> None:
        self.assertEqual(self.client.get(f"/media/{self.item.report_file.name}").status_code, 404)
