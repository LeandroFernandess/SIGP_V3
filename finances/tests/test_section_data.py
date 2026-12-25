"""Desativar Finanças apaga o espelho do dono, e só o dele (CA-24.15, D-09)."""

from finances.models import (
    FinanceAccount,
    FinanceBill,
    FinanceInvestment,
    FinanceLoan,
    FinanceSyncState,
    FinanceTransaction,
)
from finances.section_data import FinancesData
from finances.tests import factories
from finances.tests.support import FinancesTestCase
from sections import services as sections
from sections.purge import get_section_data
from todos.models import Todo

MODELS = (
    FinanceAccount,
    FinanceBill,
    FinanceTransaction,
    FinanceInvestment,
    FinanceLoan,
    FinanceSyncState,
)
URL = "/api/v1/sections/"


class SectionDataTests(FinancesTestCase):
    def fill(self, owner, accounts: int, bills: int, transactions: int) -> None:
        cards = [factories.card(owner) for _ in range(accounts)]
        closed = [factories.bill(cards[0]) for _ in range(bills)]
        for index in range(transactions):
            factories.transaction(cards[0], bill=closed[0] if closed and index == 0 else None)
        factories.sync_state(owner, status="OK")

    def fill_positions(self, owner, investments: int, loans: int) -> None:
        for _ in range(investments):
            factories.investment(owner)
        for _ in range(loans):
            factories.loan(owner)

    def test_the_handler_is_registered(self) -> None:
        self.assertIsInstance(get_section_data("finances"), FinancesData)

    def test_the_impact_counts_without_any_content(self) -> None:
        self.fill(self.owner, 4, 12, 453)

        impact = FinancesData().impact(self.owner)

        self.assertEqual(impact.records, 4 + 12 + 453 + 1)
        self.assertEqual(impact.details, ("4 contas", "12 faturas", "453 lançamentos"))
        self.assertEqual((impact.files, impact.size_bytes), (0, 0))

    def test_the_impact_counts_investments_and_loans(self) -> None:
        """CA-24.24."""
        self.fill_positions(self.owner, 4, 1)

        impact = FinancesData().impact(self.owner)

        self.assertEqual(impact.records, 5)
        self.assertEqual(impact.details, ("4 investimentos", "1 empréstimo"))

    def test_singular_and_only_what_exists(self) -> None:
        factories.account(self.owner)

        self.assertEqual(FinancesData().impact(self.owner).details, ("1 conta",))

    def test_an_empty_mirror_has_no_data(self) -> None:
        self.assertEqual(FinancesData().impact(self.owner).records, 0)
        self.assertEqual(FinancesData().impact(self.owner).details, ())

    def test_a_sync_state_alone_is_still_something_to_delete(self) -> None:
        factories.sync_state(self.owner, status="ERROR")

        impact = FinancesData().impact(self.owner)

        self.assertEqual(impact.records, 1)
        self.assertEqual(impact.details, ("situação da sincronização",))

    def test_disabling_asks_for_confirmation_then_deletes_only_the_owners_rows(self) -> None:
        self.fill(self.owner, 2, 1, 3)
        self.fill(self.other, 1, 1, 2)
        self.fill_positions(self.owner, 2, 2)
        self.fill_positions(self.other, 1, 1)
        Todo.objects.create(owner=self.owner, title="fica")
        sections.set_enabled_sections(self.owner, ["finances", "todos"])

        response = self.api.put(URL, {"enabled": ["todos"]}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "confirm_delete_required")
        self.assertEqual(FinanceTransaction.objects.for_user(self.owner).count(), 3)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.api.put(
                URL, {"enabled": ["todos"], "confirm_delete": ["finances"]}, format="json"
            )

        self.assertEqual(response.status_code, 200, response.content)
        for model in MODELS:
            with self.subTest(model=model.__name__):
                self.assertFalse(model.objects.for_user(self.owner).exists())
                self.assertTrue(model.objects.for_user(self.other).exists())
        self.assertEqual(Todo.objects.for_user(self.owner).count(), 1)

    def test_the_impact_route_shows_the_counts(self) -> None:
        self.fill(self.owner, 1, 0, 2)

        body = self.api.get("/api/v1/sections/finances/impact/").json()

        self.assertTrue(body["has_data"])
        self.assertEqual(body["details"], ["1 conta", "2 lançamentos"])
