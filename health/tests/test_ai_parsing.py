"""A resposta do modelo: números em pt-BR e o que pede conferência (CA-10.12)."""

import json
from decimal import Decimal
from typing import Any

from django.test import SimpleTestCase

from health import ai, services


def row(**fields: Any) -> dict[str, Any]:
    base = {
        "marker": "Glicose",
        "value": "92",
        "unit": "mg/dL",
        "reference_min": "70",
        "reference_max": "99",
        "page": 1,
    }
    return {**base, **fields}


def parse(*rows: Any, **fields: Any) -> dict[str, Any]:
    return ai.parse_and_validate(json.dumps({"results": list(rows), **fields}))


class NumberTests(SimpleTestCase):
    def test_numbers_as_a_brazilian_report_writes_them(self) -> None:
        cases = {
            "92": "92",
            " 92 ": "92",
            "15,2": "15.2",
            "15.2": "15.2",
            "6.500": "6500",
            "1.234,5": "1234.5",
            "1.234.567": "1234567",
            "0.500": "0.5",
            "0,0100": "0.01",
            "-2,5": "-2.5",
            "007": "7",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(services.parse_number(text), Decimal(expected))

    def test_anything_else_is_not_a_number(self) -> None:
        for text in ("", "<5", "inferior a 0,01", "12,5.3", "1,234.5", "1e3", "NaN", "١٢",
                     "12 34", "5%"):  # fmt: skip
            with self.subTest(text=text):
                self.assertIsNone(services.parse_number(text))


class ParseTests(SimpleTestCase):
    def test_a_clean_row_needs_no_review(self) -> None:
        data = parse(row(), collected_on="2026-03-10", name=" Hemograma ", lab="Lab")
        self.assertEqual(
            data,
            {
                "collected_on": "2026-03-10",
                "name": "Hemograma",
                "lab": "Lab",
                "results": [
                    {
                        "marker": "Glicose",
                        "value": "92",
                        "unit": "mg/dL",
                        "reference_min": "70",
                        "reference_max": "99",
                        "page": 1,
                        "needs_review": False,
                        "review_reasons": [],
                    }
                ],
            },
        )

    def test_each_problem_is_named(self) -> None:
        cases = [
            (row(value="< 5"), ["Valor não numérico"]),
            (row(value=""), ["Valor vazio"]),
            (row(value=None), ["Valor vazio"]),
            (row(value={"a": 1}), ["Valor não numérico"]),
            (row(value=True), ["Valor não numérico"]),
            (row(value="12345678901"), ["Valor com dígitos demais"]),
            (row(value="0,00001"), ["Valor com dígitos demais"]),
            (row(unit=""), ["Unidade vazia"]),
            (row(unit=None), ["Unidade vazia"]),
            (row(unit="x" * 41), ["Unidade longa demais"]),
            (row(marker="  "), ["Marcador vazio"]),
            (row(marker="x" * 121), ["Marcador longo demais"]),
            (row(reference_min="100", reference_max="5"), ["Faixa de referência invertida"]),
            (row(reference_min="até"), ["Referência mínima não numérica"]),
            (row(reference_max="x"), ["Referência máxima não numérica"]),
            (row(value="?", unit=""), ["Valor não numérico", "Unidade vazia"]),
        ]
        for item, reasons in cases:
            with self.subTest(item=item):
                result = parse(item)["results"][0]
                self.assertEqual(
                    (result["needs_review"], result["review_reasons"]), (True, reasons)
                )

    def test_what_is_not_a_number_stays_as_it_was_read(self) -> None:
        result = parse(row(value="inferior a 0,01", reference_min="x"))["results"][0]
        self.assertEqual((result["value"], result["reference_min"]), ("inferior a 0,01", "x"))

    def test_missing_limits_and_json_numbers(self) -> None:
        content = (
            '{"results": [{"marker": "K", "value": 4.500, "unit": "mEq/L",'
            ' "reference_min": null, "reference_max": "", "page": "2"}]}'
        )
        result = ai.parse_and_validate(content)["results"][0]
        # Número JSON: o ponto é decimal, não milhar.
        self.assertEqual((result["value"], result["page"]), ("4.5", 2))
        self.assertEqual((result["reference_min"], result["reference_max"]), (None, None))
        self.assertFalse(result["needs_review"])

    def test_dates_pages_and_texts(self) -> None:
        self.assertEqual(parse(row(), collected_on="10/03/2026")["collected_on"], "2026-03-10")
        for value in (None, "", "março", "2026-13-40", 2026):
            with self.subTest(value=value):
                self.assertIsNone(parse(row(), collected_on=value)["collected_on"])
        data = parse(row(page=0), name=None, lab=["x"])
        self.assertEqual((data["name"], data["lab"], data["results"][0]["page"]), ("", "", None))

    def test_the_json_may_come_wrapped(self) -> None:
        body = json.dumps({"results": [row()]})
        for content in (
            f"```json\n{body}\n```",
            f"Segue o resultado:\n{body}\nEspero ter ajudado.",
        ):
            self.assertEqual(len(ai.parse_and_validate(content)["results"]), 1)

    def test_an_empty_list_is_a_valid_answer(self) -> None:
        self.assertEqual(parse()["results"], [])

    def test_extra_rows_and_junk_items_are_dropped(self) -> None:
        self.assertEqual(len(parse(*[row()] * 201)["results"]), 200)
        self.assertEqual(len(parse(row(), "lixo", None)["results"]), 1)

    def test_answers_that_are_not_an_extraction(self) -> None:
        answers = [
            "",
            "não consegui ler",
            "{",
            "[1, 2]",
            '{"outra": 1}',
            '{"results": "nada"}',
            '{"results": ["a", 1]}',
            '{"results": [' + "[" * 100_000,
        ]
        for content in answers:
            with self.subTest(content=content[:40]), self.assertRaises(ai.InvalidExtraction):
                ai.parse_and_validate(content)

    def test_an_absurd_exponent_is_not_expanded(self) -> None:
        content = '{"results": [{"marker": "a", "value": 1e999999, "unit": "u"}]}'
        result = ai.parse_and_validate(content)["results"][0]
        self.assertLess(len(result["value"]), 250)
        self.assertTrue(result["needs_review"])
