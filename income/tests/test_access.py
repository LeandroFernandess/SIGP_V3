"""Acesso a ``/api/v1/income/salary/``: sessão, onboarding e seção ativa (RF09)."""

from rest_framework.test import APIClient

from base.tests.utils import make_user
from income.tests.support import URL, SalaryApiTestCase
from sections import services as sections


class SalaryAccessTests(SalaryApiTestCase):
    def assert_refused(self, client: APIClient, status: int, code: str) -> None:
        for method in ("get", "put"):
            with self.subTest(method=method):
                response = getattr(client, method)(URL, {"amount": "4250.50"}, format="json")

                self.assertEqual(response.status_code, status, response.content)
                self.assertEqual(response.json()["code"], code)

    def test_without_a_session_401(self) -> None:
        self.assert_refused(APIClient(), 401, "not_authenticated")

    def test_with_the_onboarding_pending_403(self) -> None:
        client = APIClient()
        client.force_authenticate(make_user("novo@example.com"))

        self.assert_refused(client, 403, "onboarding_required")

    def test_with_the_section_disabled_403(self) -> None:
        sections.set_enabled_sections(self.user, [])

        self.assert_refused(self.api, 403, "section_inactive")
