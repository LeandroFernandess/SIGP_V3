"""Impacto e exclusão dos exames ao desativar a seção (D-09, CA-03.5)."""

from typing import Any

from django.db import transaction
from django.db.models import ProtectedError

from health.models import ExamResult, HealthMarker, MedicalExam
from health.section_data import HealthData
from health.tests.support import EXAMS, HealthApiTestCase, make_person, result
from sections import services as sections
from sections.purge import get_section_data
from shopping.models import ShoppingItem

SECTIONS = "/api/v1/sections/"
IMPACT = "/api/v1/sections/health/impact/"


class SectionDataTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.theirs = self.exam(
            name="segredo de Bruno", results=[result("Marcador secreto", "7")], owner=self.other
        )
        self.mine = [
            self.exam(
                name=f"segredo {index}",
                filename=f"segredo-{index}.pdf",
                results=[result("Segredo comum", "123"), result(f"Só {index}", "456")],
            )
            for index in range(2)
        ]

    def disable(self, **data: Any) -> Any:
        return self.api.put(SECTIONS, data, format="json")

    def records(self, user: Any) -> tuple[int, int, int]:
        return (
            MedicalExam.objects.for_user(user).count(),
            ExamResult.objects.for_user(user).count(),
            HealthMarker.objects.for_user(user).count(),
        )

    def test_the_app_registers_its_handler(self) -> None:
        self.assertIsInstance(get_section_data("health"), HealthData)

    def test_the_impact_counts_and_never_shows_names_or_values(self) -> None:
        body = self.api.get(IMPACT).json()

        size = sum(exam.size_bytes for exam in self.mine)
        self.assertEqual(
            (body["has_data"], body["records"], body["files"], body["size_bytes"]),
            (True, 9, 2, size),
        )
        self.assertEqual(
            body["details"],
            ["2 exames", "4 resultados", "3 marcadores", "2 arquivos, 1 KB"],
        )
        for secret in ("segredo", "Segredo", "123", "456"):
            self.assertNotIn(secret, str(body["details"]))

    def test_singular_orphan_markers_and_nothing(self) -> None:
        self.assertEqual(
            HealthData().impact(self.other).details,
            ("1 exame", "1 resultado", "1 marcador", "1 arquivo, 1 KB"),
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.theirs.delete()
        orphan = HealthData().impact(self.other)
        self.assertEqual((orphan.records, orphan.files, orphan.details), (1, 0, ("1 marcador",)))
        empty = HealthData().impact(make_person("carla@example.com"))
        self.assertEqual(
            (empty.records, empty.files, empty.size_bytes, empty.details), (0, 0, 0, ())
        )

    def test_without_confirmation_nothing_is_deleted(self) -> None:
        response = self.disable(enabled=[])

        self.assertEqual(response.json()["code"], "confirm_delete_required")
        self.assertEqual(self.records(self.user), (2, 4, 3))
        self.assertEqual(len(self.files()), 3)

    def test_purge_removes_only_this_users_records_and_files_after_the_commit(self) -> None:
        with self.captureOnCommitCallbacks() as callbacks:
            response = self.disable(enabled=[], confirm_delete=["health"])
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(len(self.files()), 3)

        with self.assertLogs("sections", "INFO") as logs:
            for callback in callbacks:
                callback()

        self.assertEqual(self.records(self.user), (0, 0, 0))
        self.assertEqual(self.records(self.other), (1, 1, 1))
        self.assertEqual(self.files(), [self.theirs.report_file.name])
        self.assertEqual(
            logs.output,
            [f"INFO:sections:sections.purge user={self.user.pk} section=health rows=9 files=2"],
        )

    def test_an_account_can_only_be_deleted_after_the_purge(self) -> None:
        """O ``PROTECT`` do marcador (§10.2) barra o ``delete()`` direto do usuário.

        A exclusão de conta (RF17) precisa purgar a seção antes, como aqui.
        """
        with self.assertRaises(ProtectedError), transaction.atomic():
            self.user.delete()

        with self.captureOnCommitCallbacks(execute=True):
            sections.purge_section(self.user, "health")
        self.user.delete()

        self.assertEqual(self.records(self.other), (1, 1, 1))
        self.assertEqual(self.files(), [self.theirs.report_file.name])

    def test_disabling_shopping_and_health_removes_the_records_and_the_files(self) -> None:
        """CA-03.5, com outra seção de verdade."""
        sections.set_enabled_sections(self.user, ["shopping", "health"])
        for index in range(5):
            ShoppingItem.objects.create(owner=self.user, name=f"item {index}")

        with self.captureOnCommitCallbacks(execute=True):
            response = self.disable(enabled=[], confirm_delete=["shopping", "health"])

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(ShoppingItem.objects.for_user(self.user).count(), 0)
        self.assertEqual(self.records(self.user), (0, 0, 0))
        self.assertEqual(self.files(), [self.theirs.report_file.name])

        sections.set_enabled_sections(self.user, ["shopping", "health"])
        self.assertEqual(self.api.get(EXAMS).json()["count"], 0)
