"""Restrições dos models de Exames (PRD §10.2) e o dono igual nos três (CA-10.9)."""

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.db.models import ProtectedError

from health import services
from health.models import ExamResult, HealthMarker, MedicalExam
from health.tests.support import HealthApiTestCase, make_person, result


class ConstraintTests(HealthApiTestCase):
    def create_result(self, exam: MedicalExam, marker: HealthMarker, **fields: object) -> None:
        values = {"value": Decimal("1"), "unit": "mg/dL", **fields}
        ExamResult.objects.create(owner=self.user, exam=exam, marker=marker, **values)

    def test_a_marker_name_is_unique_per_person_after_normalization(self) -> None:
        HealthMarker.objects.create(owner=self.user, name="Glicose", normalized_name="glicose")
        with self.assertRaises(IntegrityError), transaction.atomic():
            HealthMarker.objects.create(owner=self.user, name="GLICOSE", normalized_name="glicose")

        other = make_person("bruno@example.com")
        HealthMarker.objects.create(owner=other, name="Glicose", normalized_name="glicose")

    def test_the_database_refuses_an_inverted_reference_range(self) -> None:
        exam = self.exam()
        marker = HealthMarker.objects.create(owner=self.user, name="x", normalized_name="x")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.create_result(
                exam, marker, reference_min=Decimal("10"), reference_max=Decimal("9")
            )

        # Com um só limite, ou os dois iguais, vale.
        self.create_result(exam, marker, reference_min=Decimal("10"))
        self.create_result(exam, marker, reference_max=Decimal("9"))
        self.create_result(exam, marker, reference_min=Decimal("9"), reference_max=Decimal("9"))

    def test_a_marker_with_results_cannot_be_deleted_and_the_exam_takes_its_results(self) -> None:
        exam = self.exam(results=[result()])
        with self.assertRaises(ProtectedError), transaction.atomic():
            self.marker("Glicose em jejum").delete()

        exam.delete()

        self.assertFalse(ExamResult.objects.exists())
        self.marker("Glicose em jejum").delete()

    def test_the_records_point_to_their_owner_by_foreign_key(self) -> None:
        """CA-02.6."""
        exam = self.exam(results=[result()])
        stored = ExamResult.objects.get()

        for model in (MedicalExam, HealthMarker, ExamResult):
            field = model._meta.get_field("owner")
            self.assertIsInstance(field, models.ForeignKey)
            self.assertIs(field.related_model, type(self.user))
        self.assertEqual(
            (exam.owner_id, stored.owner_id, stored.marker.owner_id),
            (self.user.pk,) * 3,
        )

    def test_the_string_form_has_only_identifiers(self) -> None:
        exam = self.exam(name="Hemograma secreto", results=[result("Segredo", "1")])
        stored = ExamResult.objects.get()

        text = f"{exam} {stored} {stored.marker}"

        self.assertNotIn("secreto", text)
        self.assertNotIn("Segredo", text)


class SameOwnerTests(HealthApiTestCase):
    """CA-10.9: um resultado de A não aponta exame nem marcador de B."""

    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.mine = self.exam(results=[result("Meu", "1")])
        self.theirs = self.exam(results=[result("Dele", "1")], owner=self.other)

    def test_the_service_refuses_an_exam_or_a_marker_of_another_person(self) -> None:
        data = {"value": Decimal("1"), "unit": "mg/dL"}
        cases = (
            (self.theirs, self.marker("Meu")),
            (self.mine, self.marker("Dele", self.other)),
        )
        for exam, marker in cases:
            with self.subTest(exam=exam.pk, marker=marker.pk), self.assertRaises(ValidationError):
                services.build_result(self.user, exam, marker, data)

        built = services.build_result(self.user, self.mine, self.marker("Meu"), data)
        self.assertEqual(built.owner, self.user)

    def test_the_same_name_creates_an_own_marker_for_each_person(self) -> None:
        self.exam(results=[result("Dele", "2")])

        own = self.marker("Dele")
        theirs = self.marker("Dele", self.other)

        self.assertNotEqual(own.pk, theirs.pk)
        self.assertEqual(ExamResult.objects.filter(marker=theirs).count(), 1)


class CollectionDateTests(HealthApiTestCase):
    def test_exams_come_newest_collection_first_and_the_id_breaks_the_tie(self) -> None:
        old = self.exam("2025-01-01")
        first = self.exam("2026-01-01")
        second = self.exam("2026-01-01")

        self.assertEqual(list(MedicalExam.objects.all()), [second, first, old])
        self.assertEqual(MedicalExam.objects.get(pk=old.pk).collected_on, date(2025, 1, 1))
