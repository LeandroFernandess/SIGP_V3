"""Regras de ``health.services``: normalização, situação, histórico, comparações e arquivos."""

from datetime import date
from decimal import Decimal
from typing import Any
from unittest import mock

from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.test import SimpleTestCase

from base.tests import samples
from health import services
from health.models import ExamResult, HealthMarker, MedicalExam
from health.tests.support import PDF, HealthApiTestCase, decimals, make_person, result
from sections.models import SectionPreference
from sections.services import SectionInactive


class NormalizeMarkerNameTests(SimpleTestCase):
    def test_ignores_case_accents_and_extra_spaces(self) -> None:
        """CA-10.10."""
        for name in ("glicose em jejum", "Glicose em Jejum", "  GLICOSE\t em \n jejum  "):
            with self.subTest(name):
                self.assertEqual(services.normalize_marker_name(name), "glicose em jejum")
        self.assertEqual(
            services.normalize_marker_name("Índice de Saturação"), "indice de saturacao"
        )

    def test_compatibility_forms_and_invisible_characters_do_not_split_a_marker(self) -> None:
        micro, mu = "\u00b5albumina", "\u03bcalbumina"
        self.assertEqual(services.normalize_marker_name(micro), services.normalize_marker_name(mu))
        self.assertEqual(services.normalize_marker_name("Gli\u200bcose"), "glicose")

    def test_different_names_stay_different(self) -> None:
        self.assertNotEqual(
            services.normalize_marker_name("Glicose"),
            services.normalize_marker_name("Glicose em jejum"),
        )


class ResultStatusTests(SimpleTestCase):
    def status(self, value: str, low: str | None, high: str | None) -> str:
        return services.result_status(
            Decimal(value),
            None if low is None else Decimal(low),
            None if high is None else Decimal(high),
        )

    def test_below_inside_above_and_without_reference(self) -> None:
        """CA-10.4, com os limites dentro da faixa."""
        cases = (
            ("69", "70", "99", "low"),
            ("70", "70", "99", "in_range"),
            ("85", "70", "99", "in_range"),
            ("99", "70", "99", "in_range"),
            ("99.0001", "70", "99", "high"),
            ("85", None, None, "no_reference"),
        )
        for value, low, high, expected in cases:
            with self.subTest(value=value, low=low, high=high):
                self.assertEqual(self.status(value, low, high), expected)

    def test_with_a_single_limit_it_compares_with_what_exists(self) -> None:
        for value, low, high, expected in (
            ("39", "40", None, "low"),
            ("40", "40", None, "in_range"),
            ("201", None, "200", "high"),
            ("200", None, "200", "in_range"),
        ):
            with self.subTest(value=value, low=low, high=high):
                self.assertEqual(self.status(value, low, high), expected)

    def test_labels_in_portuguese(self) -> None:
        self.assertEqual(
            [(item.value, item.label) for item in services.ResultStatus],
            [
                ("low", "Abaixo"),
                ("in_range", "Dentro"),
                ("high", "Acima"),
                ("no_reference", "Sem referência"),
            ],
        )


class UnitKeyTests(SimpleTestCase):
    def test_spelling_variants_of_the_same_unit_match(self) -> None:
        for first, second in (
            ("mg/dL", "mg/dl"),
            ("mg/dL", " mg / dL "),
            ("\u00b5g/L", "\u03bcg/l"),
        ):
            with self.subTest(first=first, second=second):
                self.assertEqual(services.unit_key(first), services.unit_key(second))

    def test_invisible_characters_do_not_split_a_unit(self) -> None:
        self.assertEqual(services.unit_key("\u200bmg/\ufeffdL"), services.unit_key("mg/dL"))

    def test_different_units_never_match(self) -> None:
        for first, second in (("mg/dL", "mmol/L"), ("mg", "Mg"), ("mm", "mM"), ("%", "‰")):
            with self.subTest(first=first, second=second):
                self.assertNotEqual(services.unit_key(first), services.unit_key(second))


class HistoryTests(HealthApiTestCase):
    def history(self, name: str, start: str | None = None, end: str | None = None) -> Any:
        period = services.Period(
            date.fromisoformat(start) if start else None,
            date.fromisoformat(end) if end else None,
        )
        return services.marker_history(self.user, self.marker(name), period)

    def test_filtered_by_period_in_date_order(self) -> None:
        """CA-10.5: 4 resultados em 2024, 2025 (dois) e 2026; 2025-2026 traz só os três."""
        for collected, value in (
            ("2026-02-01", "104"),
            ("2024-05-05", "81"),
            ("2025-11-20", "97"),
            ("2025-01-01", "90"),
        ):
            self.exam(collected, results=[result("Glicose em jejum", value)])

        history = self.history("glicose em jejum", "2025-01-01", "2026-12-31")

        (series,) = history.series
        self.assertEqual(
            [(point.collected_on.isoformat(), point.value) for point in series.points],
            [
                ("2025-01-01", Decimal("90")),
                ("2025-11-20", Decimal("97")),
                ("2026-02-01", Decimal("104")),
            ],
        )
        self.assertFalse(history.has_multiple_units)
        self.assertEqual(len(self.history("Glicose em jejum").series[0].points), 4)

    def test_two_units_become_two_series_without_conversion(self) -> None:
        """CA-10.8."""
        self.exam("2025-01-01", results=[result("Glicose", "90", "mg/dL", "70", "99")])
        self.exam("2025-06-01", results=[result("Glicose", "5.2", "mmol/L", "3.9", "5.5")])
        self.exam("2025-09-01", results=[result("Glicose", "95", "mg/dl")])

        history = self.history("Glicose")

        self.assertTrue(history.has_multiple_units)
        self.assertEqual(
            [(series.unit, [point.value for point in series.points]) for series in history.series],
            [("mg/dl", [Decimal("90"), Decimal("95")]), ("mmol/L", [Decimal("5.2")])],
        )
        # A faixa de exibição é a do resultado mais recente que tenha faixa.
        self.assertEqual(
            [(s.reference_min, s.reference_max) for s in history.series],
            [(Decimal("70"), Decimal("99")), (Decimal("3.9"), Decimal("5.5"))],
        )

    def test_each_point_says_where_it_came_from_and_its_situation(self) -> None:
        exam = self.exam(
            "2025-01-01", "Check-up", results=[result("Glicose", "120", "mg/dL", "70", "99")]
        )

        point = self.history("Glicose").series[0].points[0]

        self.assertEqual(
            (point.exam_id, point.exam_name, point.status, point.status_label),
            (exam.pk, "Check-up", "high", "Acima"),
        )

    def test_another_persons_results_never_appear(self) -> None:
        other = make_person("bruno@example.com")
        self.exam(results=[result("Glicose", "90")])
        self.exam(results=[result("Glicose", "200")], owner=other)

        points = self.history("Glicose").series[0].points

        self.assertEqual([point.value for point in points], [Decimal("90")])

    def test_an_empty_period_has_no_series(self) -> None:
        self.exam("2025-01-01", results=[result()])

        history = self.history("Glicose em jejum", "2030-01-01")

        self.assertEqual(list(history.series), [])
        self.assertFalse(history.has_multiple_units)


class CompareExamsTests(HealthApiTestCase):
    def rows(self, a: MedicalExam, b: MedicalExam) -> dict[str, Any]:
        return {row.marker: row for row in services.compare_exams(a, b).rows}

    def test_difference_and_percent_and_a_marker_on_one_side_only(self) -> None:
        """CA-10.6: 92 e 110 mg/dL."""
        a = self.exam("2025-01-01", results=[result("Glicose", "92"), result("HDL", "50")])
        b = self.exam("2026-01-01", results=[result("Glicose", "110"), result("LDL", "130")])

        rows = self.rows(a, b)

        glucose = rows["Glicose"]
        self.assertEqual(
            (glucose.a and glucose.a.value, glucose.b and glucose.b.value),
            (Decimal("92"), Decimal("110")),
        )
        self.assertEqual(glucose.difference, Decimal("18"))
        self.assertEqual(glucose.difference_percent, Decimal("19.6"))
        self.assertFalse(glucose.units_differ)
        self.assertEqual((rows["HDL"].b, rows["LDL"].a), (None, None))
        self.assertEqual((rows["HDL"].difference, rows["LDL"].difference_percent), (None, None))
        self.assertEqual(
            [row.marker for row in services.compare_exams(a, b).rows], ["Glicose", "HDL", "LDL"]
        )

    def test_a_fall_is_negative_and_zero_has_no_percent(self) -> None:
        a = self.exam(results=[result("Glicose", "110"), result("Basófilos", "0", "%")])
        b = self.exam(results=[result("Glicose", "92"), result("Basófilos", "1", "%")])

        rows = self.rows(a, b)

        self.assertEqual(rows["Glicose"].difference, Decimal("-18"))
        self.assertEqual(rows["Glicose"].difference_percent, Decimal("-16.4"))
        self.assertEqual(rows["Basófilos"].difference, Decimal("1"))
        self.assertIsNone(rows["Basófilos"].difference_percent)

    def test_different_units_show_both_values_and_no_difference(self) -> None:
        a = self.exam(results=[result("Glicose", "92", "mg/dL")])
        b = self.exam(results=[result("Glicose", "5.1", "mmol/L")])

        (row,) = services.compare_exams(a, b).rows

        self.assertTrue(row.units_differ)
        self.assertEqual((row.a and row.a.unit, row.b and row.b.unit), ("mg/dL", "mmol/L"))
        self.assertEqual((row.difference, row.difference_percent), (None, None))

    def test_the_same_unit_is_paired_before_the_leftovers(self) -> None:
        a = self.exam(
            results=[result("Glicose", "5.0", "mmol/L"), result("Glicose", "92", "mg/dL")]
        )
        b = self.exam(results=[result("Glicose", "110", "mg/dl")])

        rows = services.compare_exams(a, b).rows

        self.assertEqual(
            [(row.a and row.a.unit, row.b and row.b.unit) for row in rows],
            [("mg/dL", "mg/dl"), ("mmol/L", None)],
        )
        self.assertEqual(rows[0].difference, Decimal("18"))

    def test_exams_of_two_people_are_never_compared(self) -> None:
        other = make_person("bruno@example.com")
        mine, theirs = self.exam(), self.exam(owner=other)

        with self.assertRaises(ValidationError):
            services.compare_exams(mine, theirs)


class ComparePeriodsTests(HealthApiTestCase):
    FIRST = services.Period(date(2025, 1, 1), date(2025, 12, 31))
    SECOND = services.Period(date(2026, 1, 1), date(2026, 12, 31))

    def compare(self, *markers: str) -> list[Any]:
        ids = [self.marker(name).pk for name in markers]
        return list(services.compare_periods(ids, self.FIRST, self.SECOND, user=self.user))

    def test_count_mean_minimum_and_maximum_of_each_period(self) -> None:
        """CA-10.7: 2025 x 2026."""
        for collected, value in (
            ("2025-02-01", "90"),
            ("2025-07-01", "100"),
            ("2025-12-31", "101"),
            ("2026-01-01", "110"),
            ("2024-01-01", "500"),
        ):
            self.exam(collected, results=[result("Glicose", value)])

        (row,) = self.compare()

        self.assertEqual((row.marker, row.unit), ("Glicose", "mg/dL"))
        self.assertEqual(
            (row.first.count, row.first.mean, row.first.minimum, row.first.maximum),
            (3, Decimal("97.0000"), Decimal("90"), Decimal("101")),
        )
        self.assertEqual(
            (row.second.count, row.second.mean, row.second.minimum, row.second.maximum),
            (1, Decimal("110.0000"), Decimal("110"), Decimal("110")),
        )

    def test_units_are_never_mixed_and_an_empty_period_has_no_figures(self) -> None:
        self.exam("2025-02-01", results=[result("Glicose", "90", "mg/dL")])
        self.exam("2026-02-01", results=[result("Glicose", "5", "mmol/L")])

        rows = {row.unit: row for row in self.compare()}

        self.assertEqual(sorted(rows), ["mg/dL", "mmol/L"])
        self.assertEqual((rows["mg/dL"].first.count, rows["mg/dL"].second.count), (1, 0))
        self.assertEqual((rows["mg/dL"].second.mean, rows["mg/dL"].second.minimum), (None, None))

    def test_only_the_chosen_markers_and_only_the_own_ones(self) -> None:
        other = make_person("bruno@example.com")
        self.exam("2025-02-01", results=[result("Glicose", "90"), result("HDL", "50")])
        self.exam("2025-02-01", results=[result("Glicose", "400")], owner=other)

        self.assertEqual([row.marker for row in self.compare("HDL")], ["HDL"])
        rows = self.compare()
        self.assertEqual([row.marker for row in rows], ["Glicose", "HDL"])
        self.assertEqual(rows[0].first.maximum, Decimal("90"))


class MarkerEditTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.exam("2025-01-01", results=[result("Glicose", "90")])
        self.exam("2025-02-01", results=[result("Glicemia", "95")])

    def test_renaming_keeps_the_history_and_refreshes_the_normalized_name(self) -> None:
        marker = self.marker("Glicose")

        renamed = services.rename_marker(self.user, marker, "  Glicose   em Jejum ")

        self.assertEqual(
            (renamed.pk, renamed.name, renamed.normalized_name),
            (marker.pk, "Glicose em Jejum", "glicose em jejum"),
        )
        self.assertEqual(ExamResult.objects.filter(marker=renamed).count(), 1)

    def test_a_change_of_case_or_accent_only_is_allowed(self) -> None:
        renamed = services.rename_marker(self.user, self.marker("Glicose"), "GLICOSE")

        self.assertEqual(renamed.name, "GLICOSE")

    def test_a_name_already_taken_is_refused_on_the_field(self) -> None:
        with self.assertRaises(ValidationError) as raised:
            services.rename_marker(self.user, self.marker("Glicose"), "glicemia")

        self.assertIn("name", raised.exception.message_dict)
        self.assertEqual(self.marker("Glicose").name, "Glicose")

    def test_merging_moves_the_results_and_removes_the_source(self) -> None:
        source, target = self.marker("Glicemia"), self.marker("Glicose")

        merged = services.merge_markers(self.user, source, target)

        self.assertEqual(merged.pk, target.pk)
        self.assertEqual(ExamResult.objects.filter(marker=target).count(), 2)
        self.assertFalse(HealthMarker.objects.filter(pk=source.pk).exists())

    def test_a_marker_is_not_merged_into_itself_or_into_another_persons(self) -> None:
        other = make_person("bruno@example.com")
        self.exam(results=[result("Alheio", "1")], owner=other)
        source = self.marker("Glicose")
        for target in (source, self.marker("Alheio", other)):
            with self.subTest(target=target.pk), self.assertRaises(ValidationError) as raised:
                services.merge_markers(self.user, source, target)
            self.assertIn("target", raised.exception.message_dict)

        self.assertEqual(ExamResult.objects.for_user(self.user).count(), 2)


class FileLifecycleTests(HealthApiTestCase):
    def replace(self, exam: MedicalExam, content: bytes) -> MedicalExam:
        data = {"report_file": samples.upload("novo.pdf", content)}
        return services.update_exam(self.user, exam.pk, data)

    def test_the_old_report_leaves_the_disk_only_after_the_commit(self) -> None:
        exam = self.exam()
        previous = exam.report_file.name

        with self.captureOnCommitCallbacks() as callbacks:
            updated = self.replace(exam, PDF + b"novo")
        self.assertEqual(sorted(self.files()), sorted([previous, updated.report_file.name]))
        for callback in callbacks:
            callback()

        self.assertEqual(self.files(), [updated.report_file.name])
        self.assertEqual(updated.size_bytes, len(PDF) + 4)
        self.assertEqual(updated.original_filename, "novo.pdf")

    def test_a_failed_write_keeps_the_old_report_and_drops_the_new_file(self) -> None:
        exam = self.exam()
        previous = exam.report_file.name

        with (
            mock.patch.object(MedicalExam, "save", side_effect=DatabaseError("falhou")),
            self.captureOnCommitCallbacks(execute=True),
            self.assertRaises(DatabaseError),
        ):
            self.replace(exam, PDF + b"novo")

        self.assertEqual(self.files(), [previous])

    def test_a_failure_while_saving_the_results_leaves_nothing_behind(self) -> None:
        data = {
            "collected_on": date(2026, 1, 1),
            "name": "x",
            "report_file": samples.upload("a.pdf", PDF),
            "results": [decimals(result())],
        }
        with (
            mock.patch.object(
                ExamResult.objects, "bulk_create", side_effect=DatabaseError("falhou")
            ),
            self.assertRaises(DatabaseError),
        ):
            services.create_exam(self.user, data)

        self.assertEqual(self.files(), [])
        self.assertFalse(MedicalExam.objects.exists())
        self.assertFalse(HealthMarker.objects.exists())

    def test_deleting_removes_the_file_after_the_commit(self) -> None:
        exam = self.exam(results=[result()])

        with self.captureOnCommitCallbacks() as callbacks:
            services.delete_exam(self.user, exam.pk)
        self.assertEqual(len(self.files()), 1)
        for callback in callbacks:
            callback()

        self.assertEqual(self.files(), [])
        self.assertFalse(ExamResult.objects.exists())
        # O marcador fica, para o autocompletar.
        self.assertTrue(HealthMarker.objects.for_user(self.user).exists())

    def test_every_write_is_refused_with_the_section_disabled(self) -> None:
        exam = self.exam(results=[result("A", "1"), result("B", "1")])
        a, b = self.marker("A"), self.marker("B")
        SectionPreference.objects.for_user(self.user).update(is_enabled=False)

        for label, write in (
            ("criar", lambda: self.exam()),
            ("editar", lambda: services.update_exam(self.user, exam.pk, {"name": "x"})),
            ("excluir", lambda: services.delete_exam(self.user, exam.pk)),
            ("renomear", lambda: services.rename_marker(self.user, a, "C")),
            ("juntar", lambda: services.merge_markers(self.user, a, b)),
        ):
            with self.subTest(label), self.assertRaises(SectionInactive):
                write()
