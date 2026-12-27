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
        make_model("go-a", hermes_alias="sigp-go-a", is_default=True, available_to_users=True)
        make_model("go-b")
        make_model("zen-c", plan="zen")
        make_model("go-off", available_to_users=True, active=False)
        transport = FakeTransport(FakeResponse(201, {"status": "created"}))
        profiles.ensure_profile(self.user, default_model="go-a", transport=transport)
        sent = transport.requests[0]
        self.assertEqual(
            (sent["method"], sent["url"]), ("POST", "http://provisioner.invalid:8643/profiles")
        )
        self.assertEqual(sent["headers"]["Authorization"], "Bearer chave-do-provisionador")
        self.assertEqual(
            sent["json"],
            {
                "name": f"sigp-u-{self.user.user_uuid}",
                "default_model": "go-a",
                "model_routes": {
                    "sigp-go-a": {"model": "go-a", "provider": "opencode-go"},
                },
                "reasoning_effort": "medium",
            },
        )

    def test_the_chosen_effort_goes_to_the_profile(self) -> None:
        self.user.ai_reasoning_effort = "high"
        self.user.save(update_fields=["ai_reasoning_effort"])
        make_model("go-a", available_to_users=True)
        transport = FakeTransport(FakeResponse(200, {"status": "updated"}))
        profiles.ensure_profile(self.user, transport=transport)
        self.assertEqual(transport.requests[0]["json"]["reasoning_effort"], "high")

    def test_an_unexpected_stored_effort_is_sent_as_medium(self) -> None:
        self.user.__class__.objects.filter(pk=self.user.pk).update(ai_reasoning_effort="max")
        self.user.refresh_from_db()
        make_model("go-a", available_to_users=True)
        transport = FakeTransport(FakeResponse(200, {"status": "updated"}))
        profiles.ensure_profile(self.user, transport=transport)
        self.assertEqual(transport.requests[0]["json"]["reasoning_effort"], "medium")

    @override_settings(HERMES_SHARED_GO_ENABLED=False, HERMES_SIMULATED=False)
    def test_with_the_shared_plan_off_no_profile_is_created(self) -> None:
        make_model("go-a", available_to_users=True)
        transport = FakeTransport(FakeResponse(201, {"status": "created"}))
        with self.assertRaises(errors.SharedGoDisabled):
            profiles.ensure_profile(self.user, transport=transport)
        self.assertEqual(transport.requests, [])

    def test_without_a_chosen_model_the_catalog_default_goes(self) -> None:
        make_model("go-a", is_default=True, available_to_users=True)
        make_model("go-b")
        make_model("zen-a", plan="zen")
        transport = FakeTransport(FakeResponse(200, {"status": "updated"}))
        profiles.ensure_profile(self.user, transport=transport)
        self.assertEqual(transport.requests[0]["json"]["default_model"], "go-a")

    def test_a_default_that_is_not_released_to_users_is_not_the_profile_default(self) -> None:
        make_model("go-a", is_default=True)
        make_model("go-b", available_to_users=True)
        transport = FakeTransport(FakeResponse(200, {"status": "updated"}))
        profiles.ensure_profile(self.user, transport=transport)
        self.assertEqual(transport.requests[0]["json"]["default_model"], "")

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
