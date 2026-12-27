"""Cliente do Hermes: resposta, falhas e destino por usuário (PRD §15.10, CA-16.9)."""

import hashlib
import hmac
from typing import Any
from unittest.mock import patch

import requests
from django.test import override_settings

from ai import providers
from ai.providers import errors
from ai.providers.hermes import HermesClient
from ai.providers.simulated import SimulatedHermes
from ai.tests.support import (
    AI_SETTINGS,
    AITestCase,
    FakeResponse,
    FakeTransport,
    make_person,
)

MESSAGES = [{"role": "user", "content": "oi"}]


def completion(
    content: str = "{}", finish: str = "stop", hermes: dict[str, Any] | None = None
) -> FakeResponse:
    body: dict[str, Any] = {
        "choices": [{"message": {"content": content}, "finish_reason": finish}],
        "usage": {"prompt_tokens": 120, "completion_tokens": 30},
    }
    if hermes is not None:
        body["hermes"] = hermes
    return FakeResponse(200, body)


def client(*responses: FakeResponse | Exception) -> tuple[HermesClient, FakeTransport]:
    transport = FakeTransport(*responses)
    return HermesClient("http://hermes.invalid:8642/p/x", "segredo", transport=transport), transport


class ChatTests(AITestCase):
    def test_a_successful_call(self) -> None:
        hermes, transport = client(completion("resposta"))
        result = hermes.chat(MESSAGES, "apelido", timeout=50)
        self.assertEqual(
            (result.content, result.tokens_in, result.tokens_out), ("resposta", 120, 30)
        )
        sent = transport.requests[0]
        self.assertEqual(sent["url"], "http://hermes.invalid:8642/p/x/v1/chat/completions")
        self.assertEqual(sent["headers"]["Authorization"], "Bearer segredo")
        self.assertEqual(sent["json"], {"model": "apelido", "messages": MESSAGES, "stream": False})
        self.assertEqual(sent["timeout"], (5, 50))
        # A chave não segue um redirecionamento.
        self.assertIs(sent["allow_redirects"], False)

    def test_the_reasoning_effort_goes_in_model_options(self) -> None:
        hermes, transport = client(completion("x"))
        hermes.chat(MESSAGES, "apelido", timeout=50, reasoning_effort="medium")
        self.assertEqual(
            transport.requests[0]["json"]["model_options"],
            {"reasoning": {"enabled": True, "effort": "medium"}},
        )

    def test_an_effort_outside_the_released_set_is_refused_before_the_network(self) -> None:
        hermes, transport = client(completion("x"))
        for effort in ("minimal", "xhigh", "max", "none", "MEDIUM", ""):
            with self.subTest(effort=effort), self.assertRaises(ValueError):
                hermes.chat(MESSAGES, "apelido", timeout=50, reasoning_effort=effort)
        self.assertEqual(transport.requests, [])

    def test_each_failure_has_its_own_code_and_billing(self) -> None:
        cases: list[tuple[str, FakeResponse | Exception, type[errors.AIError], bool]] = [
            ("sem rede", requests.ConnectionError("x"), errors.ProviderUnavailable, False),
            ("conexão lenta", requests.ConnectTimeout("x"), errors.ProviderUnavailable, False),
            ("tempo esgotado", requests.ReadTimeout("x"), errors.ProviderTimeout, True),
            ("401", FakeResponse(401, {"error": "x"}), errors.ProviderRejected, False),
            ("302", FakeResponse(302, None), errors.ProviderRejected, False),
            ("JSON inválido", FakeResponse(200, ValueError("x")), errors.ProviderBadResponse, True),
            ("sem choices", FakeResponse(200, {"choices": []}), errors.ProviderBadResponse, True),
            ("lista", FakeResponse(200, []), errors.ProviderBadResponse, True),
            ("error", completion("", "error"), errors.ProviderFailed, True),
            ("cancelled", completion("", "cancelled"), errors.ProviderFailed, True),
            (
                "hermes.failed",
                completion("x", "stop", {"failed": True}),
                errors.ProviderFailed,
                True,
            ),
        ]
        for name, response, expected, billable in cases:
            with self.subTest(name=name):
                hermes, _ = client(response)
                with self.assertRaises(expected) as caught:
                    hermes.chat(MESSAGES, "m", timeout=50)
                self.assertEqual(caught.exception.billable, billable)

    def test_a_failed_run_still_reports_the_tokens(self) -> None:
        hermes, _ = client(completion("", "error", {"failed": True, "error": "segredo do corpo"}))
        with self.assertRaises(errors.ProviderFailed) as caught:
            hermes.chat(MESSAGES, "m", timeout=50)
        self.assertEqual((caught.exception.tokens_in, caught.exception.tokens_out), (120, 30))
        # Nada do corpo, da URL ou da chave vai na mensagem.
        for secret in ("segredo", "hermes.invalid"):
            self.assertNotIn(secret, str(caught.exception))


class CapabilityTests(AITestCase):
    def test_toolsets_in_the_shapes_the_server_may_answer(self) -> None:
        bodies: list[Any] = [
            {"data": [{"name": "terminal", "enabled": True}, {"name": "web", "enabled": False}]},
            {
                "toolsets": [
                    {"name": "terminal", "enabled": True},
                    {"name": "web", "enabled": False},
                ]
            },
            [{"name": "terminal", "enabled": True}, {"name": "web", "enabled": False}],
            {"enabled": ["terminal"]},
        ]
        for body in bodies:
            with self.subTest(body=body):
                hermes, _ = client(FakeResponse(200, body))
                self.assertEqual(hermes.enabled_toolsets(), ["terminal"])

    def test_an_unknown_shape_is_an_error_not_an_empty_list(self) -> None:
        unknown: list[Any] = [{"outra": []}, "texto", {"data": [{"name": "sem enabled"}]}]
        for body in unknown:
            with self.subTest(body=body):
                hermes, _ = client(FakeResponse(200, body))
                with self.assertRaises(errors.ProviderBadResponse):
                    hermes.enabled_toolsets()

    def test_skills_by_name(self) -> None:
        hermes, transport = client(FakeResponse(200, {"data": [{"name": "hermes-agent"}]}))
        self.assertEqual(hermes.skills(), ["hermes-agent"])
        self.assertTrue(transport.requests[0]["url"].endswith("/v1/skills"))


@override_settings(**{**AI_SETTINGS, "HERMES_SIMULATED": False})
class DestinationTests(AITestCase):
    def setUp(self) -> None:
        super().setUp()
        self.owner = make_person("dono@example.com", is_superuser=True)
        override = override_settings(FINANCES_OWNER_CODE=self.owner.code)
        override.enable()
        self.addCleanup(override.disable)

    def test_the_owner_goes_to_the_personal_hermes_without_profile(self) -> None:
        destination = providers.destination_for(self.owner)
        self.assertEqual(destination.base_url, "http://dono.invalid:8642")
        self.assertEqual(destination.api_key, "chave-do-dono")

    def test_everyone_else_goes_only_to_their_own_profile(self) -> None:
        other = make_person("bia@example.com")
        superuser = make_person("admin@example.com", is_superuser=True)
        seen = set()
        for user in (self.user, other, superuser):
            destination = providers.destination_for(user)
            name = f"sigp-u-{user.user_uuid}"
            self.assertEqual(destination.base_url, f"http://hermes.invalid:8642/p/{name}")
            expected = hmac.new(
                b"chave-do-container", f"sigp-profile:{name}".encode(), hashlib.sha256
            ).hexdigest()
            self.assertEqual(destination.api_key, expected)
            self.assertNotIn(user.code, destination.base_url)
            seen.add(destination)
        self.assertEqual(len(seen), 3)

    def test_the_owner_code_alone_is_not_enough(self) -> None:
        self.owner.is_superuser = False
        self.assertIn("/p/sigp-u-", providers.destination_for(self.owner).base_url)

    def test_missing_configuration(self) -> None:
        cases = [
            (self.user, "HERMES_API_BASE_URL"),
            (self.user, "HERMES_API_KEY"),
            (self.owner, "HERMES_OWNER_API_BASE_URL"),
            (self.owner, "HERMES_OWNER_API_KEY"),
        ]
        for user, setting in cases:
            for value in ("", f"<{setting}>"):
                with self.subTest(setting=setting, value=value):
                    with override_settings(**{setting: value}):
                        with self.assertRaises(errors.NotConfigured):
                            providers.destination_for(user)

    def test_the_client_uses_the_destination_of_the_user(self) -> None:
        with patch.object(providers, "HermesClient") as factory:
            providers.client_for(self.user)
        destination = providers.destination_for(self.user)
        factory.assert_called_once_with(destination.base_url, destination.api_key)


class SimulatorTests(AITestCase):
    def test_the_simulated_client_is_used_and_has_no_tools(self) -> None:
        hermes = providers.client_for(self.user)
        self.assertIsInstance(hermes, SimulatedHermes)
        self.assertEqual(hermes.enabled_toolsets(), [])
        self.assertEqual(hermes.skills(), ["hermes-agent"])
        self.assertIn('"results"', hermes.chat(MESSAGES, "m", timeout=1).content)

    def test_it_can_fail_on_demand(self) -> None:
        for mode, expected in (
            ("error", errors.ProviderFailed),
            ("timeout", errors.ProviderTimeout),
            ("unavailable", errors.ProviderUnavailable),
        ):
            with self.subTest(mode=mode), self.assertRaises(expected):
                SimulatedHermes(mode=mode).chat(MESSAGES, "m", timeout=1)
