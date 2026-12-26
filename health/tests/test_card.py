"""O cartão de Exames no Início (RF06 e RF10.11)."""

from typing import Any

from health.tests.support import HealthApiTestCase, make_person, result
from sections import services as sections

DASHBOARD = "/api/v1/dashboard/"

OUT = result("Acima", "200", reference_max="99")
LOW = result("Abaixo", "1", reference_min="2")
INSIDE = result("Dentro", "2", reference_min="2", reference_max="3")
NO_REFERENCE = result("Sem", "999")


class HealthCardTests(HealthApiTestCase):
    def card(self) -> dict[str, Any]:
        cards = self.api.get(DASHBOARD).json()["cards"]
        return next(card for card in cards if card["key"] == "health")

    def test_without_exams(self) -> None:
        self.assertEqual(
            self.card(),
            {
                "key": "health",
                "label": "Exames médicos e controles",
                "icon": "stethoscope",
                "path": "/exames",
                "count": 0,
                "summary": "Nenhum exame",
            },
        )

    def test_counts_low_and_high_of_the_latest_collection(self) -> None:
        self.exam("2026-03-01", results=[OUT, LOW, INSIDE, NO_REFERENCE])
        # Mais antigo, criado depois: não é o último.
        self.exam("2025-01-01", results=[OUT])

        self.assertEqual(
            (self.card()["count"], self.card()["summary"]),
            (2, "2 resultados fora da faixa no último exame"),
        )

    def test_the_same_date_is_broken_by_the_newest_id(self) -> None:
        self.exam("2026-03-01", results=[OUT, LOW])
        self.exam("2026-03-01", results=[OUT])

        self.assertEqual(self.card()["summary"], "1 resultado fora da faixa no último exame")

    def test_zero_when_the_latest_has_nothing_outside(self) -> None:
        self.exam("2025-01-01", results=[OUT])
        self.exam("2026-03-01", results=[INSIDE, result("No limite", "3", reference_max="3")])

        self.assertEqual(
            (self.card()["count"], self.card()["summary"]),
            (0, "0 resultados fora da faixa no último exame"),
        )

    def test_another_persons_exams_do_not_count(self) -> None:
        other = make_person("bruno@example.com")
        self.exam("2025-01-01", results=[INSIDE])
        self.exam("2026-01-01", results=[OUT, LOW], owner=other)

        self.assertEqual(self.card()["count"], 0)

    def test_a_disabled_section_has_no_card(self) -> None:
        self.exam(results=[OUT])
        sections.set_enabled_sections(self.user, ["shopping"], confirm_delete="health")

        self.assertEqual(
            [card["key"] for card in self.api.get(DASHBOARD).json()["cards"]], ["shopping"]
        )

    def test_one_query_whatever_the_number_of_exams(self) -> None:
        for index in range(10):
            self.exam(results=[OUT, result(f"M{index}", "1")])

        with self.assertNumQueries(2):  # seções ativas e o cartão
            self.api.get(DASHBOARD)
