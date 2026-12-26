"""Criação e exclusão de perfis pelo provisionador (PRD §15.10.1)."""

import requests
from django.test import override_settings

from ai.providers import errors, profiles
from ai.tests.support import (
    AI_SETTINGS,
    AITestCase,
    FakeResponse,
    FakeTransport,
    make_model,
    make_person,
)


@override_settings(**{**AI_SETTINGS, "HERMES_SIMULATED": False})
class ProfileTests(AITestCase):
    def test_ensure_sends_the_name_and_the_routes_of_the_catalog(self) -> None:
        make_model("zen-a", hermes_alias="sigp-zen-a", is_default=True)
        make_model("zen-b")
        make_model("go-c", plan="go")
        make_model("zen-off", active=False)
        transport = FakeTransport(FakeResponse(201, {"status": "created"}))
        profiles.ensure_profile(self.user, default_model="zen-b", transport=transport)
        sent = transport.requests[0]
        self.assertEqual(
            (sent["method"], sent["url"]), ("POST", "http://provisioner.invalid:8643/profiles")
        )
        self.assertEqual(sent["headers"]["Authorization"], "Bearer chave-do-provisionador")
        self.assertEqual(
            sent["json"],
            {
                "name": f"sigp-u-{self.user.user_uuid}",
                "default_model": "zen-b",
                "model_routes": {
                    "sigp-zen-a": {"model": "zen-a", "provider": "opencode-zen"},
                    "zen-b": {"model": "zen-b", "provider": "opencode-zen"},
                },
            },
        )

    def test_without_a_chosen_model_the_catalog_default_goes(self) -> None:
        make_model("zen-a", is_default=True)
        transport = FakeTransport(FakeResponse(200, {"status": "updated"}))
        profiles.ensure_profile(self.user, transport=transport)
        self.assertEqual(transport.requests[0]["json"]["default_model"], "zen-a")

    def test_delete_is_idempotent(self) -> None:
        for status in (204, 404):
            with self.subTest(status=status):
                transport = FakeTransport(FakeResponse(status))
                profiles.delete_profile(self.user, transport=transport)
                self.assertEqual(transport.requests[0]["method"], "DELETE")
                self.assertTrue(
                    transport.requests[0]["url"].endswith(f"/profiles/sigp-u-{self.user.user_uuid}")
                )

    def test_the_owner_has_no_profile(self) -> None:
        owner = make_person("dono@example.com", is_superuser=True)
        transport = FakeTransport(FakeResponse(500))
        with override_settings(FINANCES_OWNER_CODE=owner.code):
            profiles.ensure_profile(owner, transport=transport)
            profiles.delete_profile(owner, transport=transport)
        self.assertEqual(transport.requests, [])

    def test_the_simulator_does_not_touch_the_network(self) -> None:
        transport = FakeTransport(FakeResponse(500))
        with override_settings(HERMES_SIMULATED=True):
            profiles.ensure_profile(self.user, transport=transport)
            profiles.delete_profile(self.user, transport=transport)
        self.assertEqual(transport.requests, [])

    def test_failures(self) -> None:
        cases: list[tuple[FakeResponse | Exception, type[errors.AIError]]] = [
            (FakeResponse(401), errors.NotConfigured),
            (FakeResponse(500), errors.ProviderUnavailable),
            (requests.ConnectionError("x"), errors.ProviderUnavailable),
            (requests.ReadTimeout("x"), errors.ProviderUnavailable),
        ]
        for response, expected in cases:
            with self.subTest(response=response), self.assertRaises(expected):
                profiles.ensure_profile(self.user, transport=FakeTransport(response))

    def test_without_provisioner_configuration(self) -> None:
        for setting in ("HERMES_PROVISION_URL", "HERMES_PROVISION_KEY"):
            with self.subTest(setting=setting), override_settings(**{setting: ""}):
                with self.assertRaises(errors.NotConfigured):
                    profiles.ensure_profile(self.user, transport=FakeTransport(FakeResponse()))
