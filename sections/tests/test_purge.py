"""Impacto e exclusão dos dados ao desativar (D-09, CA-03.5, CA-03.7 e CA-03.8)."""

from typing import Any
from unittest import mock

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.test import SimpleTestCase
from rest_framework.test import APIClient

from sections import services
from sections.models import SectionPreference
from sections.purge import (
    Impact,
    PurgeResult,
    get_section_data,
    override_section_data,
    register_section_data,
    unregister_section_data,
)
from sections.tests.support import SectionDataTestCase

URL = "/api/v1/sections/"


class PurgeTestCase(SectionDataTestCase):
    def put(self, enabled: list[str], **extra: Any) -> Any:
        return self.api.put(URL, {"enabled": enabled, **extra}, format="json")

    def is_enabled(self, key: str) -> bool:
        return services.is_section_enabled(self.alice, key)


class DisableWithDataTests(PurgeTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.handle("shopping")
        self.handle("documents")
        self.assertEqual(self.put(["shopping", "documents", "todos"]).status_code, 200)
        self.add(self.alice, "shopping", 5)
        self.documents = self.add(self.alice, "documents", 2, content=b"0123456789")
        self.storage = self.documents[0].file.storage
        self.names = [row.file.name for row in self.documents]

    def files_exist(self) -> list[bool]:
        return [self.storage.exists(name) for name in self.names]

    def test_without_confirmation_nothing_is_deleted(self) -> None:
        for confirm in (None, [], ["shopping"]):
            with self.subTest(confirm=confirm):
                extra = {} if confirm is None else {"confirm_delete": confirm}

                response = self.put(["todos"], **extra)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["code"], "confirm_delete_required")
                self.assertIn("Documentos", response.json()["detail"])
                self.assertEqual(self.count(self.alice, "shopping"), 5)
                self.assertEqual(self.count(self.alice, "documents"), 2)
                self.assertEqual(self.files_exist(), [True, True])
                self.assertTrue(self.is_enabled("shopping"))
                self.assertTrue(self.is_enabled("documents"))

    def test_confirming_removes_records_and_files_and_reactivating_starts_empty(self) -> None:
        bob_rows = self.add(self.bob, "documents", 1, content=b"de Bob")
        bob_file = bob_rows[0].file.name

        with self.assertLogs("sections", "INFO") as logs:
            response = self.put(["todos"], confirm_delete=["shopping", "documents"])

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.count(self.alice, "shopping"), 0)
        self.assertEqual(self.count(self.alice, "documents"), 0)
        self.assertEqual(self.files_exist(), [False, False])
        self.assertEqual(self.count(self.bob, "documents"), 1)
        self.assertTrue(self.storage.exists(bob_file))
        # Só identificadores e contagens: nada do conteúdo (RF03.5).
        event = f"INFO:sections:sections.purge user={self.alice.pk}"
        self.assertEqual(
            logs.output,
            [
                f"{event} section=shopping rows=5 files=0",
                f"{event} section=documents rows=2 files=2",
            ],
        )

        self.assertEqual(self.put(["shopping", "documents", "todos"]).status_code, 200)
        for key in ("shopping", "documents"):
            impact = self.api.get(f"{URL}{key}/impact/").json()
            self.assertFalse(impact["has_data"])

    def test_one_confirmation_as_text_is_accepted(self) -> None:
        with self.assertLogs("sections", "INFO"):
            response = self.put(["documents", "todos"], confirm_delete="shopping")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.count(self.alice, "shopping"), 0)

    def test_confirming_a_section_that_stays_enabled_deletes_nothing(self) -> None:
        response = self.put(["shopping", "documents"], confirm_delete=["shopping", "documents"])

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.count(self.alice, "shopping"), 5)
        self.assertEqual(self.files_exist(), [True, True])

    def test_confirming_an_inactive_section_deletes_nothing(self) -> None:
        self.add(self.alice, "vault", 1)
        self.handle("vault")

        response = self.put(["shopping", "documents", "todos"], confirm_delete=["vault"])

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.count(self.alice, "vault"), 1)

    def test_a_failure_before_the_commit_keeps_records_files_and_preferences(self) -> None:
        self.handle("todos").fail_after_delete = True
        self.add(self.alice, "todos", 1)

        with self.assertRaises(RuntimeError), self.assertNoLogs("sections", "INFO"):
            services.set_enabled_sections(
                self.alice, [], confirm_delete=["shopping", "documents", "todos"]
            )

        self.assertEqual(self.count(self.alice, "shopping"), 5)
        self.assertEqual(self.count(self.alice, "documents"), 2)
        self.assertEqual(self.count(self.alice, "todos"), 1)
        self.assertEqual(self.files_exist(), [True, True])
        self.assertTrue(self.is_enabled("shopping"))

    def test_files_are_removed_only_after_the_commit(self) -> None:
        with self.assertLogs("sections", "INFO"), transaction.atomic():
            services.purge_section(self.alice, "documents")
            self.assertEqual(self.count(self.alice, "documents"), 0)
            self.assertEqual(self.files_exist(), [True, True])

        self.assertEqual(self.files_exist(), [False, False])

    def test_a_file_that_cannot_be_removed_is_reported_without_its_name(self) -> None:
        with (
            mock.patch.object(FileSystemStorage, "delete", side_effect=[OSError("x"), None]),
            self.assertLogs("sections", "INFO") as logs,
        ):
            services.purge_section(self.alice, "documents")

        self.assertEqual(
            [line.split(" ", 1)[0] for line in logs.output],
            ["WARNING:sections:sections.purge_file_failed", "INFO:sections:sections.purge"],
        )
        self.assertIn("rows=2 files=1", logs.output[1])
        for name in self.names:
            self.assertNotIn(name, "".join(logs.output))

    def test_the_services_refuse_unknown_sections(self) -> None:
        for function in (services.purge_section, services.impact_of):
            with self.subTest(function=function.__name__), self.assertRaises(ValidationError):
                function(self.alice, "nada")


class CrossUserTests(PurgeTestCase):
    def test_disabling_never_touches_another_users_data(self) -> None:
        self.handle("todos")
        for user in (self.alice, self.bob):
            services.set_enabled_sections(user, ["todos"])
            self.add(user, "todos", 3, content=b"x")

        with self.assertLogs("sections", "INFO"):
            response = self.put([], confirm_delete=["todos"])

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.count(self.alice, "todos"), 0)
        self.assertEqual(self.count(self.bob, "todos"), 3)
        for row in self.record_model.objects.for_user(self.bob):
            self.assertTrue(row.file.storage.exists(row.file.name))
        self.assertTrue(services.is_section_enabled(self.bob, "todos"))


class ImpactApiTests(PurgeTestCase):
    def impact(self, key: str, client: APIClient | None = None) -> Any:
        return (client or self.api).get(f"{URL}{key}/impact/")

    def test_counts_only_the_users_own_data(self) -> None:
        self.handle("documents")
        self.add(self.alice, "documents", 2, content=b"0123456789")
        self.add(self.bob, "documents", 4, content=b"0123456789")

        response = self.impact("documents")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "key": "documents",
                "label": "Documentos",
                "has_data": True,
                "records": 2,
                "files": 2,
                "size_bytes": 20,
                "details": ["2 itens de documents"],
            },
        )

    def test_a_handler_without_lines_gets_the_counts_as_lines(self) -> None:
        class Data:
            def impact(self, user: object) -> Impact:
                return Impact(records=1, files=3, size_bytes=50_331_648)

            def purge(self, user: object) -> PurgeResult:
                return PurgeResult()

        with override_section_data("health", Data()):
            body = self.impact("health").json()

        self.assertEqual(body["details"], ["1 registro", "3 arquivos, 48 MB"])

    def test_a_section_without_a_handler_has_nothing(self) -> None:
        body = self.impact("income").json()

        self.assertFalse(body["has_data"])
        self.assertEqual((body["records"], body["files"], body["size_bytes"]), (0, 0, 0))
        self.assertEqual(body["details"], [])

    def test_unknown_key_is_404(self) -> None:
        response = self.impact("nada")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["code"], "not_found")

    def test_requires_a_session_and_a_completed_onboarding(self) -> None:
        self.assertEqual(self.impact("todos", APIClient()).status_code, 401)
        self.alice.onboarding_completed_at = None
        self.alice.save()

        response = self.impact("todos")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "onboarding_required")

    def test_disabling_a_section_without_data_never_calls_the_purge(self) -> None:
        self.handle("todos").fail_after_delete = True
        services.set_enabled_sections(self.alice, ["todos"])

        with self.assertNoLogs("sections", "INFO"):
            services.set_enabled_sections(self.alice, [])

        self.assertFalse(SectionPreference.objects.get(owner=self.alice).is_enabled)


class RegistrationTests(SimpleTestCase):
    class Data:
        def impact(self, user: object) -> Impact:
            return Impact()

        def purge(self, user: object) -> PurgeResult:
            return PurgeResult()

    def test_register_and_unregister(self) -> None:
        with override_section_data("todos", None):
            handler = self.Data()

            register_section_data("todos", handler)

            self.assertIs(get_section_data("todos"), handler)
            # Registrar de novo o mesmo objeto é inofensivo (``ready`` repetido).
            register_section_data("todos", handler)
            with self.assertRaises(ImproperlyConfigured):
                register_section_data("todos", self.Data())
            unregister_section_data("todos")
            self.assertIsNone(get_section_data("todos"))

    def test_only_catalog_keys_can_be_registered(self) -> None:
        with self.assertRaises(ImproperlyConfigured):
            register_section_data("nada", self.Data())

    def test_override_restores_the_previous_handler_even_after_an_error(self) -> None:
        before = get_section_data("todos")
        with self.assertRaises(RuntimeError), override_section_data("todos", self.Data()):
            raise RuntimeError

        self.assertIs(get_section_data("todos"), before)
