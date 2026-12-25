"""CA-24.1: a seção é só do dono (superusuário com ``FINANCES_OWNER_CODE``)."""

from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from finances.providers import pluggy_passport as pluggy
from finances.tests import factories
from finances.tests.support import CREDENTIALS, FinancesTestCase, make_owner, onboarded
from sections import registry, services
from sections.models import SectionPreference

CATALOG_URL = "/api/v1/sections/"
IMPACT_URL = "/api/v1/sections/finances/impact/"


class OwnerRuleTests(TestCase):
    def setUp(self) -> None:
        self.owner = make_owner()
        self.enterContext(override_settings(FINANCES_OWNER_CODE=self.owner.code))

    def test_only_the_superuser_with_the_configured_code_is_the_owner(self) -> None:
        self.assertTrue(registry.is_section_owner(self.owner))

    def test_the_code_ignores_case_like_the_login_does(self) -> None:
        with override_settings(FINANCES_OWNER_CODE=self.owner.code.lower()):
            self.assertTrue(registry.is_section_owner(self.owner))

    def test_a_common_user_with_the_code_is_not_the_owner(self) -> None:
        self.owner.is_superuser = False
        self.assertFalse(registry.is_section_owner(self.owner))

    def test_another_superuser_is_not_the_owner(self) -> None:
        other = make_owner("outro-admin@example.com")
        self.assertFalse(registry.is_section_owner(other))

    def test_nobody_is_the_owner_without_a_session(self) -> None:
        self.assertFalse(registry.is_section_owner(AnonymousUser()))

    def test_the_section_is_last_in_the_catalog_and_restricted(self) -> None:
        section = registry.SECTIONS[-1]
        self.assertEqual(
            (section.key, section.label, section.path, section.owner_only),
            ("finances", "Finanças", "/financas", True),
        )
        self.assertFalse(any(item.owner_only for item in registry.SECTIONS[:-1]))


class CatalogForNonOwnersTests(TestCase):
    """Quem não é dono não vê, não ativa e não descobre a seção."""

    def setUp(self) -> None:
        self.owner = make_owner()
        self.enterContext(override_settings(FINANCES_OWNER_CODE=self.owner.code))
        self.other_admin = make_owner("outro-admin@example.com")
        self.common = onboarded("comum@example.com")
        self.fresh = onboarded("sem-onboarding@example.com")
        self.fresh.onboarding_completed_at = None
        self.fresh.save()

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def keys(self, user) -> list[str]:
        body = self.client_for(user).get(CATALOG_URL).json()
        return [item["key"] for item in body["sections"]]

    def test_the_catalog_omits_it_for_everyone_else(self) -> None:
        for user in (self.common, self.other_admin, self.fresh):
            with self.subTest(user=user.email):
                keys = self.keys(user)
                self.assertNotIn("finances", keys)
                self.assertEqual(len(keys), 11)

    def test_the_owner_sees_the_twelfth_section(self) -> None:
        keys = self.keys(self.owner)

        self.assertEqual(len(keys), 12)
        self.assertEqual(keys[-1], "finances")

    def test_the_owner_code_is_configurable(self) -> None:
        with override_settings(FINANCES_OWNER_CODE=self.other_admin.code):
            self.assertIn("finances", self.keys(self.other_admin))
            self.assertNotIn("finances", self.keys(self.owner))

    def test_enabling_it_is_refused_like_an_unavailable_key(self) -> None:
        response = self.client_for(self.common).put(
            CATALOG_URL, {"enabled": ["todos", "finances"]}, format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("finances", response.json()["fields"]["enabled"][0])
        self.assertFalse(SectionPreference.objects.for_user(self.common).exists())

    def test_confirm_delete_of_it_is_refused(self) -> None:
        response = self.client_for(self.common).put(
            CATALOG_URL, {"enabled": [], "confirm_delete": ["finances"]}, format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("confirm_delete", response.json()["fields"])

    def test_the_impact_route_does_not_exist_for_them(self) -> None:
        for user in (self.common, self.other_admin):
            with self.subTest(user=user.email):
                response = self.client_for(user).get(IMPACT_URL)
                self.assertEqual(response.status_code, 404)

    def test_an_old_preference_row_does_not_count(self) -> None:
        SectionPreference.objects.create(owner=self.common, section_key="finances")

        self.assertEqual(services.enabled_keys(self.common), [])
        self.assertFalse(services.is_section_enabled(self.common, "finances"))
        self.assertEqual(self.client_for(self.common).get("/api/v1/dashboard/").json()["cards"], [])
        with (
            self.assertRaises(services.SectionInactive),
            services.section_write(self.common, "finances"),
        ):
            pass

    def test_an_old_preference_row_survives_a_new_selection(self) -> None:
        """Quem deixou de ser dono não tem os dados apagados por escolher outras seções."""
        row = SectionPreference.objects.create(owner=self.common, section_key="finances")

        services.set_enabled_sections(self.common, ["todos"])

        row.refresh_from_db()
        self.assertTrue(row.is_enabled)


class OwnerSelectionTests(TestCase):
    """Para o dono a seção se comporta como as outras."""

    def setUp(self) -> None:
        self.owner = make_owner()
        self.owner.onboarding_completed_at = None
        self.owner.save()
        self.enterContext(override_settings(FINANCES_OWNER_CODE=self.owner.code))
        self.api = APIClient()
        self.api.force_authenticate(self.owner)

    def test_it_can_be_chosen_in_the_onboarding_and_turned_off(self) -> None:
        response = self.api.put(CATALOG_URL, {"enabled": ["finances"]}, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(services.enabled_keys(self.owner), ["finances"])
        self.owner.refresh_from_db()
        self.assertIsNotNone(self.owner.onboarding_completed_at)

        response = self.api.put(CATALOG_URL, {"enabled": []}, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(services.enabled_keys(self.owner), [])

    def test_it_has_an_impact(self) -> None:
        self.owner.onboarding_completed_at = timezone.now()
        self.owner.save()

        response = self.api.get(IMPACT_URL)

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["label"], "Finanças")


ROUTES = (
    ("get", "summary/"),
    ("get", "accounts/"),
    ("get", "transactions/"),
    ("get", "bills/"),
    ("get", "bills/1/"),
    ("get", "installments/"),
    ("get", "investments/"),
    ("get", "loans/"),
    ("get", "sync/"),
    ("post", "sync/"),
)
BASE = "/api/v1/finances/"


class ApiAccessTests(FinancesTestCase):
    """CA-24.1, CA-24.3 e a ordem das recusas em todas as rotas."""

    def setUp(self) -> None:
        super().setUp()
        patcher = mock.patch.object(
            pluggy.PluggyClient, "_send", side_effect=AssertionError("o provedor foi chamado")
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        factories.bill(factories.card(self.owner), pk=1)

    def assert_all(self, client, status: int, code: str) -> None:
        for method, route in ROUTES:
            with self.subTest(method=method, route=route):
                response = getattr(client, method)(BASE + route)
                self.assertEqual(response.status_code, status, response.content)
                self.assertEqual(response.json()["code"], code)

    def client_for(self, user) -> APIClient:
        client = APIClient()
        client.force_authenticate(user)
        return client

    def test_without_a_session_it_is_401(self) -> None:
        self.assert_all(APIClient(), 401, "not_authenticated")

    def test_anyone_else_gets_404_with_or_without_onboarding(self) -> None:
        fresh = onboarded("nova@example.com")
        fresh.onboarding_completed_at = None
        fresh.save()
        common_with_the_code = self.owner
        for user in (self.other, fresh, make_owner("outro-admin@example.com")):
            with self.subTest(user=user.email):
                self.assert_all(self.client_for(user), 404, "not_found")
        common_with_the_code.is_superuser = False
        common_with_the_code.save()
        self.assert_all(self.client_for(common_with_the_code), 404, "not_found")

    def test_other_methods_are_404_for_them_too(self) -> None:
        client = self.client_for(self.other)

        for method in ("post", "put", "patch", "delete", "options"):
            with self.subTest(method=method):
                self.assertEqual(getattr(client, method)(BASE + "summary/").status_code, 404)

    def test_a_missing_credential_is_503_without_calling_the_provider(self) -> None:
        for name in ("PLUGGY_CLIENT_ID", "PLUGGY_CLIENT_SECRET", "PLUGGY_ITEM_ID"):
            with self.subTest(name=name), override_settings(**{name: ""}):
                self.assert_all(self.api, 503, "finances_not_configured")
        self.assertIsNone(cache.get(f"finances:sync:cooldown:{self.owner.pk}"))

    def test_the_simulator_needs_no_credentials(self) -> None:
        with override_settings(**{**CREDENTIALS, "PLUGGY_CLIENT_ID": "", "PLUGGY_SIMULATED": True}):
            self.assertEqual(self.api.get(BASE + "summary/").status_code, 200)

    def test_others_get_404_even_without_credentials(self) -> None:
        with override_settings(PLUGGY_CLIENT_ID=""):
            self.assert_all(self.client_for(self.other), 404, "not_found")

    def test_the_owner_needs_the_onboarding(self) -> None:
        self.owner.onboarding_completed_at = None
        self.owner.save()

        self.assert_all(self.client_for(self.owner), 403, "onboarding_required")

    def test_the_owner_needs_the_section_active(self) -> None:
        services.set_enabled_sections(self.owner, [], confirm_delete=["finances"])

        self.assert_all(self.api, 403, "section_inactive")
