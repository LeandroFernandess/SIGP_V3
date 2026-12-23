"""Aceite da política no primeiro login pelo Google (RF17.1, CA-17.1)."""

from django.test import override_settings

from accounts.models import User
from accounts.tests.google import GoogleTestCase

CONSENT_URL = "/api/v1/auth/consent/"
MESSAGE = "Aceite a política de privacidade para continuar."


class GoogleConsentTests(GoogleTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.user = self.sign_up_with_google("maria@example.com")

    def accept(self, body: dict, client=None):
        return (client or self.client).post(CONSENT_URL, body, content_type="application/json")

    def stored(self) -> tuple[str, object]:
        user = User.objects.get(pk=self.user.pk)
        return user.privacy_policy_version, user.privacy_consented_at

    def test_without_the_acceptance_nothing_is_recorded(self) -> None:
        for body in ({}, {"accept_privacy": False}):
            with self.subTest(body=body):
                response = self.accept(body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["fields"], {"accept_privacy": [MESSAGE]})
                self.assertEqual(self.stored(), ("", None))
        self.assertTrue(self.session_data()["consent_required"])

    @override_settings(PRIVACY_POLICY_VERSION="2027-05")
    def test_the_acceptance_records_the_current_version_and_date(self) -> None:
        response = self.accept({"accept_privacy": True})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(response.json()["consent_required"])
        self.assertTrue(response.json()["show_code"])
        version, date = self.stored()
        self.assertEqual(version, "2027-05")
        self.assertIsNotNone(date)

    def test_accepting_twice_keeps_the_first_date(self) -> None:
        self.accept({"accept_privacy": True})
        first = self.stored()

        response = self.accept({"accept_privacy": True})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.stored(), first)

    def test_csrf_is_required(self) -> None:
        client = self.client_class(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = self.accept({"accept_privacy": True}, client)

        self.assertEqual(response.json()["code"], "csrf_failed")
        self.assertEqual(self.stored(), ("", None))
