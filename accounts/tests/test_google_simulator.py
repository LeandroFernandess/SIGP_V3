"""O Google simulado: desligado não existe, e ligado confere o que o Google conferiria."""

import base64

from django.core import signing
from django.test import SimpleTestCase, TestCase, override_settings

from accounts.adapters import SigpSocialAccountAdapter
from accounts.google_simulator import SimulatedGoogleSession
from accounts.providers import id_token_auth_time
from accounts.tests.google import COOKIE, SIMULATOR_PATH


@override_settings(GOOGLE_OAUTH_SIMULATED=False)
class SimulatorOffTests(TestCase):
    def test_the_authorization_page_does_not_exist(self) -> None:
        # Com o CSRF conferido, como em produção.
        client = self.client_class(enforce_csrf_checks=True)
        client.cookies[COOKIE] = "email=intruso%40example.com"

        for method in ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"):
            with self.subTest(method=method):
                response = client.generic(method, f"{SIMULATOR_PATH}?state=x")

                self.assertEqual(response.status_code, 404)

    def test_the_connection_to_google_is_a_real_one(self) -> None:
        session = SigpSocialAccountAdapter().get_requests_session()

        self.assertNotIsInstance(session, SimulatedGoogleSession)


@override_settings(GOOGLE_OAUTH_SIMULATED=True)
class SimulatorOnTests(TestCase):
    def test_the_authorization_page_only_takes_get(self) -> None:
        client = self.client_class(enforce_csrf_checks=True)

        response = client.post(SIMULATOR_PATH)

        self.assertEqual(response.status_code, 405)
        self.assertEqual(response["Allow"], "GET")


class SimulatorExchangeTests(SimpleTestCase):
    def test_a_forged_code_is_refused(self) -> None:
        for data in ({}, {"code": "inventado"}, {"code": signing.dumps({"email": "a@b.co"})}):
            with self.subTest(data=list(data)):
                response = SimulatedGoogleSession().request("POST", "url", data=data)
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.ok)

    def test_a_forged_token_gives_no_profile(self) -> None:
        response = SimulatedGoogleSession().get("url", headers={"Authorization": "Bearer x"})

        self.assertEqual(response.status_code, 401)


class IdTokenTests(SimpleTestCase):
    def test_only_a_numeric_auth_time_is_read(self) -> None:
        def token(payload: str) -> str:
            return f"e30.{base64.urlsafe_b64encode(payload.encode()).decode()}."

        self.assertEqual(id_token_auth_time(token('{"auth_time": 123}')), 123)
        for value in (None, "", "sem-pontos", token("não é json"), token("[1]"), token("{}")):
            with self.subTest(value=value):
                self.assertIsNone(id_token_auth_time(value))
        for claim in ('"ontem"', "123.5", "true", "false", "null"):
            with self.subTest(claim=claim):
                self.assertIsNone(id_token_auth_time(token(f'{{"auth_time": {claim}}}')))
