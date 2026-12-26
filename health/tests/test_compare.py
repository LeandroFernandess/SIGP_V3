"""``/api/v1/health/compare/``: dois exames (CA-10.6) e dois períodos (CA-10.7)."""

from typing import Any
from urllib.parse import urlencode

from health.tests.support import (
    COMPARE_EXAMS,
    COMPARE_PERIODS,
    HealthApiTestCase,
    make_person,
    result,
)

YEARS = {"from1": "2025-01-01", "to1": "2025-12-31", "from2": "2026-01-01", "to2": "2026-12-31"}


class CompareExamsApiTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.first = self.exam(
            "2025-01-01", "A", [result("Glicose", "92", "mg/dL", "70", "99"), result("HDL", "50")]
        )
        self.second = self.exam("2026-01-01", "B", [result("Glicose", "110", "mg/dL", "70", "99")])

    def get(self, **params: Any) -> Any:
        return self.api.get(f"{COMPARE_EXAMS}?{urlencode(params)}")

    def test_difference_percent_and_the_missing_side(self) -> None:
        """CA-10.6."""
        response = self.get(a=self.first.pk, b=self.second.pk)

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(
            body["a"], {"id": self.first.pk, "name": "A", "collected_on": "2025-01-01"}
        )
        glucose, hdl = body["rows"]
        self.assertEqual(
            (glucose["marker"], glucose["difference"], glucose["difference_percent"]),
            ("Glicose", "18.0000", "19.6"),
        )
        self.assertEqual(
            (glucose["a"]["value"], glucose["a"]["status"], glucose["b"]["status_label"]),
            ("92.0000", "in_range", "Acima"),
        )
        self.assertEqual(
            (hdl["b"], hdl["difference"], hdl["difference_percent"], hdl["units_differ"]),
            (None, None, None, False),
        )

    def test_a_huge_difference_is_still_answered(self) -> None:
        a = self.exam(results=[result("X", "-9999999999.9999")])
        b = self.exam(results=[result("X", "9999999999.9999")])
        c = self.exam(results=[result("X", "0.0001")])

        self.assertEqual(
            self.get(a=a.pk, b=b.pk).json()["rows"][0]["difference"], "19999999999.9998"
        )
        self.assertEqual(self.get(a=c.pk, b=b.pk).status_code, 200)

    def test_invalid_ids_answer_clearly_and_never_show_others(self) -> None:
        other = make_person("bruno@example.com")
        theirs = self.exam(owner=other)
        for params, status, fields in (
            ({}, 400, {"a", "b"}),
            ({"a": self.first.pk}, 400, {"b"}),
            ({"a": "x", "b": self.second.pk}, 400, {"a"}),
            ({"a": 10**30, "b": self.second.pk}, 400, {"a"}),
            ({"a": self.first.pk, "b": self.first.pk}, 400, {"b"}),
            ({"a": self.first.pk, "b": theirs.pk}, 404, set()),
            ({"a": theirs.pk, "b": self.first.pk}, 404, set()),
            ({"a": self.first.pk, "b": 999_999}, 404, set()),
        ):
            with self.subTest(params=params):
                response = self.get(**params)

                self.assertEqual(response.status_code, status, response.content)
                self.assertEqual(set(response.json()["fields"]), fields)


class ComparePeriodsApiTests(HealthApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        for collected, value in (
            ("2025-02-01", "90"),
            ("2025-07-01", "100"),
            ("2026-02-01", "110"),
        ):
            self.exam(collected, results=[result("Glicose", value), result("HDL", "50")])

    def get(self, params: dict[str, Any]) -> Any:
        return self.api.get(f"{COMPARE_PERIODS}?{urlencode(params, doseq=True)}")

    def test_count_mean_minimum_and_maximum_of_each_period(self) -> None:
        """CA-10.7."""
        response = self.get(YEARS)

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["period1"], {"from": "2025-01-01", "to": "2025-12-31"})
        self.assertEqual([row["marker"] for row in body["rows"]], ["Glicose", "HDL"])
        glucose = body["rows"][0]
        self.assertEqual(glucose["unit"], "mg/dL")
        self.assertEqual(
            glucose["period1"],
            {"count": 2, "mean": "95.0000", "min": "90.0000", "max": "100.0000"},
        )
        self.assertEqual(
            glucose["period2"],
            {"count": 1, "mean": "110.0000", "min": "110.0000", "max": "110.0000"},
        )

    def test_markers_separated_by_comma_or_repeated(self) -> None:
        glucose, hdl = self.marker("Glicose").pk, self.marker("HDL").pk
        for markers in (f"{hdl}", [str(hdl)], f"{glucose},{hdl}", [str(glucose), str(hdl)]):
            with self.subTest(markers=markers):
                rows = self.get({**YEARS, "markers": markers}).json()["rows"]

                wanted = {hdl} if str(glucose) not in str(markers) else {glucose, hdl}
                self.assertEqual({row["marker_id"] for row in rows}, wanted)

    def test_no_measurements_answers_no_rows(self) -> None:
        params = {"from1": "2000-01-01", "to1": "2000-02-01", "from2": "2001-01-01"}

        self.assertEqual(self.get({**params, "to2": "2001-02-01"}).json()["rows"], [])

    def test_a_marker_id_too_long_to_convert_answers_400(self) -> None:
        """Acima de ``sys.int_max_str_digits``, ``int()`` levanta ``ValueError``."""
        glucose = self.marker("Glicose").pk
        for label, markers in (
            ("só ele", "9" * 5000),
            ("com um válido", f"{glucose},{'1' * 4301}"),
            ("zeros à esquerda", "0" * 5000 + str(glucose)),
        ):
            with self.subTest(label):
                response = self.get({**YEARS, "markers": markers})

                self.assertEqual(response.status_code, 400, response.content[:300])
                self.assertEqual(set(response.json()["fields"]), {"markers"})

    def test_invalid_parameters(self) -> None:
        other = make_person("bruno@example.com")
        self.exam(results=[result("Alheio", "1")], owner=other)
        foreign = self.marker("Alheio", other).pk
        for params, status, fields in (
            ({}, 400, {"from1", "to1", "from2", "to2"}),
            ({**YEARS, "to1": "2024-01-01"}, 400, {"to1"}),
            ({**YEARS, "from2": "2027-01-01"}, 400, {"to2"}),
            ({**YEARS, "markers": "a,b"}, 400, {"markers"}),
            ({**YEARS, "markers": str(10**30)}, 400, {"markers"}),
            ({**YEARS, "markers": str(2**63)}, 400, {"markers"}),
            ({**YEARS, "markers": str(2**63 - 1)}, 404, set()),
            ({**YEARS, "markers": str(foreign)}, 404, set()),
            ({**YEARS, "markers": "999999"}, 404, set()),
        ):
            with self.subTest(params=params):
                response = self.get(params)

                self.assertEqual(response.status_code, status, response.content)
                self.assertEqual(set(response.json()["fields"]), fields)
