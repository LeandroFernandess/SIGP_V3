"""``/api/v1/sections/``: catálogo, escolha de seções e onboarding (CA-03.2, CA-03.6)."""

from datetime import timedelta
from unittest import mock

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.tests.api import csrf_client
from base.tests.utils import make_user
from sections import registry
from sections.models import SectionPreference
from sections.purge import Impact, PurgeResult, override_section_data

URL = "/api/v1/sections/"
ALL_KEYS = [
    "shopping",
    "todos",
    "income",
    "health",
    "documents",
    "bookmarks",
    "studies",
    "ai",
    "vault",
    "wishlist",
    "reminders",
]
FUTURE = registry.Section(
    key="future",
    label="Futura",
    description="Ainda não disponível.",
    icon="plus",
    path="/futura",
    available=False,
)


def with_future_section():
    return mock.patch.object(registry, "SECTIONS", (*registry.SECTIONS, FUTURE))


class CatalogTests(TestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def test_lists_the_eleven_sections_in_order_without_settings(self) -> None:
        response = self.api.get(URL)

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body["onboarding_completed"])
        self.assertEqual([item["key"] for item in body["sections"]], ALL_KEYS)
        for item in body["sections"]:
            with self.subTest(key=item["key"]):
                self.assertEqual(
                    set(item),
                    {"key", "label", "description", "icon", "path", "available", "enabled"},
                )
                self.assertTrue(item["available"])
                self.assertFalse(item["enabled"])
                self.assertTrue(item["label"] and item["description"] and item["icon"])
                self.assertRegex(item["path"], r"^/[a-z]+$")
        self.assertNotIn("Configurações", [item["label"] for item in body["sections"]])
        self.assertEqual(body["sections"][0]["label"], "Compras")
        self.assertEqual(body["sections"][0]["icon"], "cart")
        self.assertEqual(body["sections"][0]["path"], "/compras")

    def test_an_unavailable_section_is_marked_and_never_enabled(self) -> None:
        SectionPreference.objects.create(owner=self.user, section_key="future")
        with with_future_section():
            body = self.api.get(URL).json()

        future = body["sections"][-1]
        self.assertEqual(future["key"], "future")
        self.assertFalse(future["available"])
        self.assertFalse(future["enabled"])

    def test_requires_a_session(self) -> None:
        for method in ("get", "put"):
            with self.subTest(method=method):
                response = getattr(APIClient(), method)(URL, {"enabled": []}, format="json")
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json()["code"], "not_authenticated")

    def test_saving_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.user)

        response = client.put(URL, {"enabled": []}, format="json")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")


class SelectionTests(TestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def put(self, enabled: list[str], **extra: object):
        return self.api.put(URL, {"enabled": enabled, **extra}, format="json")

    def enabled(self) -> list[str]:
        return [item["key"] for item in self.api.get(URL).json()["sections"] if item["enabled"]]

    def test_saves_the_whole_selection_and_answers_the_new_state(self) -> None:
        response = self.put(["reminders", "shopping", "shopping"])

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertTrue(body["onboarding_completed"])
        self.assertEqual(
            [item["key"] for item in body["sections"] if item["enabled"]],
            ["shopping", "reminders"],
        )
        self.assertEqual(self.enabled(), ["shopping", "reminders"])

    def test_disabling_an_empty_section_needs_no_confirmation(self) -> None:
        self.put(["shopping", "todos"])

        response = self.put(["todos"])

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.enabled(), ["todos"])
        preference = SectionPreference.objects.get(owner=self.user, section_key="shopping")
        self.assertFalse(preference.is_enabled)

        self.assertEqual(self.put(["shopping", "todos"]).status_code, 200)
        self.assertEqual(self.enabled(), ["shopping", "todos"])
        self.assertEqual(SectionPreference.objects.filter(owner=self.user).count(), 2)

    def test_the_first_save_completes_the_onboarding_even_with_nothing(self) -> None:
        self.assertIsNone(self.user.onboarding_completed_at)

        self.assertEqual(self.put([]).status_code, 200)

        self.user.refresh_from_db()
        first = self.user.onboarding_completed_at
        self.assertIsNotNone(first)
        self.put(["todos"])
        self.user.refresh_from_db()
        self.assertEqual(self.user.onboarding_completed_at, first)

    def test_an_existing_date_is_never_replaced(self) -> None:
        before = timezone.now() - timedelta(days=30)
        self.user.onboarding_completed_at = before
        self.user.save()

        self.put(["todos"])

        self.user.refresh_from_db()
        self.assertEqual(self.user.onboarding_completed_at, before)

    def test_unknown_or_unavailable_keys_are_refused(self) -> None:
        with with_future_section():
            cases = {
                "chave inexistente": ({"enabled": ["todos", "nada"]}, "enabled", "nada"),
                "seção indisponível": ({"enabled": ["future"]}, "enabled", "future"),
                "confirm_delete inexistente": (
                    {"enabled": [], "confirm_delete": ["nada"]},
                    "confirm_delete",
                    "nada",
                ),
                "confirm_delete indisponível": (
                    {"enabled": [], "confirm_delete": "future"},
                    "confirm_delete",
                    "future",
                ),
            }
            for name, (body, field, key) in cases.items():
                with self.subTest(name):
                    response = self.api.put(URL, body, format="json")

                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(response.json()["code"], "validation_error")
                    self.assertIn(key, response.json()["fields"][field][0])

        self.assertFalse(SectionPreference.objects.exists())
        self.user.refresh_from_db()
        self.assertIsNone(self.user.onboarding_completed_at)

    def test_malformed_bodies_are_refused(self) -> None:
        for body in ({}, {"enabled": "todos"}, {"enabled": [""]}, {"enabled": None}):
            with self.subTest(body=body):
                response = self.api.put(URL, body, format="json")
                self.assertEqual(response.status_code, 400, response.content)

    def test_each_user_only_changes_their_own_preferences(self) -> None:
        other = make_user("bruno@example.com")
        SectionPreference.objects.create(owner=other, section_key="vault")

        self.put(["todos"])

        self.assertTrue(SectionPreference.objects.get(owner=other).is_enabled)
        self.assertEqual(self.enabled(), ["todos"])

    def test_a_section_that_became_unavailable_is_left_alone(self) -> None:
        class Data:
            def impact(self, user: object) -> Impact:
                return Impact(records=3)

            def purge(self, user: object) -> PurgeResult:
                raise AssertionError("não pode apagar")

        with with_future_section(), override_section_data("future", Data()):
            SectionPreference.objects.create(owner=self.user, section_key="future")

            response = self.put(["todos"])

        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(SectionPreference.objects.get(section_key="future").is_enabled)

    def test_a_user_has_one_preference_per_section(self) -> None:
        SectionPreference.objects.create(owner=self.user, section_key="todos")

        with self.assertRaises(IntegrityError), transaction.atomic():
            SectionPreference.objects.create(owner=self.user, section_key="todos")

    def test_the_preference_does_not_expose_personal_data_in_its_name(self) -> None:
        preference = SectionPreference.objects.create(owner=self.user, section_key="todos")

        self.assertEqual(str(preference), f"{self.user.pk}:todos")
