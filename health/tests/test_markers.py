"""Autocompletar, renomear, juntar e histórico de ``/api/v1/health/markers/`` (RF10)."""

from typing import Any

from health.models import ExamResult, HealthMarker
from health.tests.support import (
    MARKERS,
    HealthApiTestCase,
    make_person,
    marker_url,
    result,
)


class AutocompleteTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.other = make_person("bruno@example.com")
        self.exam(results=[result("Glicose em jejum", "90"), result("Ácido úrico", "5")])
        self.exam(results=[result("Glicose em jejum", "95"), result("HDL", "40")])
        self.exam(results=[result("Glicose pós-prandial", "130")], owner=self.other)

    def names(self, query: str = "") -> list[str]:
        response = self.api.get(f"{MARKERS}{query}")
        self.assertEqual(response.status_code, 200, response.content)
        return [item["name"] for item in response.json()["results"]]

    def test_only_the_own_markers_by_name_with_how_many_results(self) -> None:
        """CA-10.9."""
        body = self.api.get(MARKERS).json()

        self.assertEqual(
            [(item["name"], item["results_count"]) for item in body["results"]],
            [("Ácido úrico", 1), ("Glicose em jejum", 2), ("HDL", 1)],
        )
        self.assertEqual(set(body["results"][0]), {"id", "name", "results_count"})

    def test_search_ignores_case_and_accents_and_never_finds_others(self) -> None:
        self.assertEqual(self.names("?search=glicose"), ["Glicose em jejum"])
        self.assertEqual(self.names("?search=ACIDO%20URI"), ["Ácido úrico"])
        self.assertEqual(self.names("?search=pos-prandial"), [])
        self.assertEqual(self.names("?search="), ["Ácido úrico", "Glicose em jejum", "HDL"])

    def test_twenty_at_a_time(self) -> None:
        self.exam(results=[result(f"Marcador {index:02}", "1") for index in range(25)])

        with self.assertNumQueries(3):  # seções ativas, total e a página
            body = self.api.get(MARKERS).json()

        self.assertEqual((body["count"], len(body["results"])), (28, 20))

    def test_a_very_long_search_is_refused(self) -> None:
        response = self.api.get(f"{MARKERS}?search={'a' * 121}")

        self.assertEqual(set(response.json()["fields"]), {"search"})

    def test_markers_cannot_be_created_or_deleted_here(self) -> None:
        marker = self.marker("HDL")

        self.assertEqual(self.api.post(MARKERS, {"name": "x"}).status_code, 405)
        self.assertEqual(self.api.delete(marker_url(marker)).status_code, 405)
        self.assertEqual(self.api.put(marker_url(marker), {"name": "x"}).status_code, 405)


class RenameAndMergeTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.exam("2025-01-01", results=[result("Glicose", "90")])
        self.exam("2026-01-01", results=[result("Glicemia", "95")])
        self.glucose = self.marker("Glicose")
        self.glycemia = self.marker("Glicemia")

    def test_renaming_updates_the_whole_history(self) -> None:
        response = self.api.patch(marker_url(self.glucose), {"name": "Glicose em jejum"})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(
            response.json(),
            {"id": self.glucose.pk, "name": "Glicose em jejum", "results_count": 1},
        )
        history = self.api.get(marker_url(self.glucose, "history/")).json()
        self.assertEqual(history["marker"]["name"], "Glicose em jejum")
        self.assertEqual(len(history["series"][0]["points"]), 1)

    def test_a_missing_or_taken_name_answers_400_on_the_field(self) -> None:
        for data in ({}, {"name": " "}, {"name": "GLICEMIA"}, {"name": "a" * 121}):
            with self.subTest(data=data):
                response = self.api.patch(marker_url(self.glucose), data, format="json")

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {"name"})

    def test_merging_moves_the_results_and_deletes_the_source(self) -> None:
        response = self.api.post(marker_url(self.glycemia, "merge/"), {"target": self.glucose.pk})

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(
            response.json(), {"id": self.glucose.pk, "name": "Glicose", "results_count": 2}
        )
        self.assertFalse(HealthMarker.objects.filter(pk=self.glycemia.pk).exists())
        self.assertEqual(ExamResult.objects.filter(marker=self.glucose).count(), 2)

    def test_an_invalid_target_answers_400_and_changes_nothing(self) -> None:
        other = make_person("bruno@example.com")
        self.exam(results=[result("Alheio", "1")], owner=other)
        for data in (
            {},
            {"target": "x"},
            {"target": self.glucose.pk},
            {"target": self.marker("Alheio", other).pk},
            {"target": 999_999},
            {"target": 10**30},
        ):
            with self.subTest(data=data):
                response = self.api.post(marker_url(self.glucose, "merge/"), data, format="json")

                self.assertEqual(response.status_code, 400, response.content)
                self.assertEqual(set(response.json()["fields"]), {"target"})

        self.assertEqual(HealthMarker.objects.for_user(self.user).count(), 2)


class HistoryApiTests(HealthApiTestCase):
    def history(self, name: str, query: str = "") -> Any:
        response = self.api.get(marker_url(self.marker(name), f"history/{query}"))
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def test_the_filtered_history_in_date_order(self) -> None:
        """CA-10.5."""
        for collected, value in (
            ("2026-02-01", "104"),
            ("2024-05-05", "81"),
            ("2025-11-20", "97"),
            ("2025-01-01", "90"),
        ):
            self.exam(collected, results=[result("Glicose em jejum", value, "mg/dL", "70", "99")])

        body = self.history("Glicose em jejum", "?from=2025-01-01&to=2026-12-31")

        (series,) = body["series"]
        self.assertEqual(
            [(point["collected_on"], point["value"]) for point in series["points"]],
            [("2025-01-01", "90.0000"), ("2025-11-20", "97.0000"), ("2026-02-01", "104.0000")],
        )
        self.assertEqual(
            (series["unit"], series["reference_min"], series["reference_max"]),
            ("mg/dL", "70.0000", "99.0000"),
        )
        self.assertEqual(
            [point["status"] for point in series["points"]], ["in_range", "in_range", "high"]
        )
        self.assertEqual((body["has_multiple_units"], body["warning"]), (False, ""))

    def test_two_units_two_series_and_a_warning(self) -> None:
        """CA-10.8."""
        exam = self.exam("2025-01-01", "A", [result("Glicose", "90", "mg/dL")])
        self.exam("2025-02-01", "B", [result("Glicose", "5.2", "mmol/L")])

        body = self.history("Glicose")

        self.assertEqual([item["unit"] for item in body["series"]], ["mmol/L", "mg/dL"])
        self.assertEqual(body["series"][1]["points"][0]["value"], "90.0000")
        self.assertEqual(body["series"][1]["points"][0]["exam_id"], exam.pk)
        self.assertTrue(body["has_multiple_units"])
        self.assertIn("sem conversão", body["warning"])

    def test_invalid_period_answers_400(self) -> None:
        self.exam(results=[result("Glicose", "90")])
        url = marker_url(self.marker("Glicose"), "history/?from=2026-01-02&to=2026-01-01")

        response = self.api.get(url)

        self.assertEqual(set(response.json()["fields"]), {"to"})

    def test_a_marker_without_results_has_an_empty_history(self) -> None:
        exam = self.exam(results=[result("Glicose", "90")])
        ExamResult.objects.filter(exam=exam).delete()

        self.assertEqual(self.history("Glicose")["series"], [])
