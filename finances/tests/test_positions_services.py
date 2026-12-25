"""Rendimento, alocação, vencimentos e patrimônio (CA-24.18, 24.19 e 24.21)."""

from datetime import date, timedelta
from decimal import Decimal

from finances import services
from finances.tests import factories
from finances.tests.support import FinancesTestCase

TODAY = date(2026, 12, 25)
D = Decimal


class PositionTestCase(FinancesTestCase):
    def fill(self) -> None:
        """O CDB do CA-24.18, um fundo, um resgatado e um pendente."""
        self.cdb = factories.investment(self.owner)
        self.fund = factories.investment(
            self.owner,
            name="Fundo Inflação",
            investment_type="MUTUAL_FUND",
            subtype="MULTIMARKET_FUND",
            rate_type="IPCA",
            rate=D("100"),
            amount_original=D("500.00"),
            amount_gross=D("520.00"),
            income_tax=D("2.00"),
            financial_tax=D("0.50"),
            balance=D("518.00"),
            due_date=None,
        )
        # Com valores de propósito: se entrassem nos totais, apareceriam.
        for status in ("TOTAL_WITHDRAWAL", "PENDING"):
            factories.investment(
                self.owner,
                status=status,
                is_active=False,
                investment_type="EQUITY",
                rate_type="SELIC",
                balance=D("999.00"),
            )
        factories.investment(self.other, balance=D("77.00"))


class ProfitTests(PositionTestCase):
    def test_the_gross_and_net_profit_of_a_position(self) -> None:
        """CA-24.18."""
        position = factories.investment(self.owner)

        self.assertEqual(services.gross_profit(position), D("102.80"))
        self.assertEqual(services.net_profit(position), D("79.67"))
        self.assertEqual(services.percent(D("102.80"), position.amount_original), D("5.14"))
        self.assertEqual(services.percent(D("79.67"), position.amount_original), D("3.98"))

    def test_the_profit_informed_by_the_provider_wins_over_the_calculation(self) -> None:
        position = factories.investment(self.owner, amount_profit=D("90.00"))

        self.assertEqual(services.net_profit(position), D("90.00"))
        self.assertEqual(services.gross_profit(position), D("102.80"))

    def test_without_the_values_there_is_no_profit_and_no_division_by_zero(self) -> None:
        position = factories.investment(self.owner, amount_original=None, amount_gross=None)

        self.assertIsNone(services.gross_profit(position))
        self.assertIsNone(services.net_profit(position))
        self.assertIsNone(services.percent(D("1.00"), None))
        self.assertIsNone(services.percent(D("1.00"), D("0.00")))
        self.assertIsNone(services.percent(None, D("10.00")))

    def test_without_the_gross_value_the_net_value_takes_its_place(self) -> None:
        position = factories.investment(self.owner, amount_gross=None)

        self.assertEqual(services.gross_profit(position), D("79.67"))


class InvestmentTotalTests(PositionTestCase):
    def totals(self) -> services.InvestmentTotals:
        return services.investment_totals(self.owner, TODAY)

    def test_only_active_positions_are_added_up(self) -> None:
        self.fill()

        totals = self.totals()

        self.assertEqual(
            (totals.amount_original, totals.amount_gross, totals.balance),
            (D("2500.00"), D("2622.80"), D("2597.67")),
        )
        self.assertEqual(
            (totals.income_tax, totals.financial_tax, totals.estimated_tax),
            (D("25.13"), D("0.50"), D("25.63")),
        )
        self.assertEqual((totals.gross_profit, totals.gross_profit_pct), (D("122.80"), D("4.91")))
        self.assertEqual((totals.net_profit, totals.net_profit_pct), (D("97.67"), D("3.91")))
        self.assertEqual(
            (totals.active_count, totals.withdrawn_count, totals.pending_count), (2, 1, 1)
        )

    def test_a_position_without_the_gross_value_does_not_inflate_the_percentage(self) -> None:
        factories.investment(
            self.owner,
            amount_original=D("1000.00"),
            amount_gross=None,
            income_tax=D("0.00"),
            balance=D("1000.00"),
        )
        factories.investment(
            self.owner,
            amount_original=D("1.00"),
            amount_gross=D("2.00"),
            income_tax=D("0.00"),
            balance=D("2.00"),
        )

        totals = self.totals()

        self.assertEqual(
            (totals.amount_original, totals.amount_gross, totals.gross_profit),
            (D("1001.00"), D("1002.00"), D("1.00")),
        )
        self.assertEqual((totals.gross_profit_pct, totals.net_profit_pct), (D("0.10"), D("0.10")))

    def test_the_informed_profit_with_no_applied_value_stays_out_of_the_percentage(self) -> None:
        factories.investment(self.owner)
        factories.investment(self.owner, amount_original=None, amount_profit=D("999.00"))

        totals = self.totals()

        self.assertEqual((totals.net_profit, totals.net_profit_pct), (D("79.67"), D("3.98")))

    def test_the_allocation_adds_up_to_the_net_value_biggest_first(self) -> None:
        """CA-24.19."""
        self.fill()

        totals = self.totals()

        self.assertEqual(
            totals.by_type,
            [
                services.AllocationSlice("FIXED_INCOME", "Renda fixa", D("2079.67"), D("80.06")),
                services.AllocationSlice(
                    "MUTUAL_FUND", "Fundo de investimento", D("518.00"), D("19.94")
                ),
            ],
        )
        self.assertEqual(
            [(item.value, item.label, item.share_pct) for item in totals.by_indexer],
            [("CDI", "CDI", D("80.06")), ("IPCA", "IPCA", D("19.94"))],
        )
        self.assertEqual(sum(item.balance for item in totals.by_indexer), totals.balance)

    def test_positions_of_the_same_type_share_a_slice_and_without_indexer_is_named(self) -> None:
        factories.investment(self.owner, rate_type="", balance=D("10.00"))
        factories.investment(self.owner, rate_type="", balance=D("30.00"))

        totals = self.totals()

        self.assertEqual([(s.value, s.balance) for s in totals.by_type], [("FIXED_INCOME", D(40))])
        self.assertEqual([(s.value, s.label) for s in totals.by_indexer], [("", "Sem indexador")])

    def test_an_unknown_code_keeps_the_code_as_the_label(self) -> None:
        factories.investment(self.owner, investment_type="CRYPTO", rate_type="TR")

        totals = self.totals()

        self.assertEqual((totals.by_type[0].label, totals.by_indexer[0].label), ("CRYPTO", "TR"))

    def test_without_balance_there_is_no_share(self) -> None:
        factories.investment(self.owner, balance=D("0.00"), amount_original=D("0.00"))

        totals = self.totals()

        self.assertIsNone(totals.by_type[0].share_pct)
        self.assertIsNone(totals.net_profit_pct)

    def test_nothing_is_all_zero_without_percentages(self) -> None:
        totals = self.totals()

        self.assertEqual((totals.balance, totals.amount_original), (D("0.00"), D("0.00")))
        self.assertIsNone(totals.gross_profit_pct)
        self.assertIsNone(totals.net_profit_pct)
        self.assertEqual((totals.by_type, totals.by_indexer, totals.upcoming_maturities), ([],) * 3)

    def test_the_maturities_ahead_of_active_positions_by_date(self) -> None:
        """CA-24.19."""
        far = factories.investment(self.owner, due_date=TODAY + timedelta(days=400))
        today = factories.investment(self.owner, name="Hoje", due_date=TODAY)
        factories.investment(self.owner, due_date=TODAY - timedelta(days=1))
        factories.investment(self.owner, due_date=None)
        factories.investment(self.owner, status="TOTAL_WITHDRAWAL", is_active=False, due_date=TODAY)

        found = self.totals().upcoming_maturities

        self.assertEqual(
            found,
            [
                services.Maturity(today.pk, "Hoje", TODAY, D("2079.67"), 0),
                services.Maturity(far.pk, "CDB DI", TODAY + timedelta(days=400), D("2079.67"), 400),
            ],
        )


class LoanTotalTests(PositionTestCase):
    def test_the_contracted_and_the_outstanding(self) -> None:
        factories.loan(self.owner)
        factories.loan(self.owner, contract_amount=D("4000.00"), outstanding_balance=None)
        factories.loan(self.other)

        totals = services.loan_totals(self.owner)

        self.assertEqual(totals, services.LoanTotals(D("9000.00"), D("3200.00"), 2, 1))

    def test_a_balance_nobody_informed_is_not_zero(self) -> None:
        factories.loan(self.owner, outstanding_balance=None)

        self.assertIsNone(services.loan_totals(self.owner).outstanding_balance)

    def test_no_contract_is_zero(self) -> None:
        self.assertEqual(services.loan_totals(self.owner), services.LoanTotals(D(0), D(0), 0, 0))


class NetWorthTests(PositionTestCase):
    def test_accounts_plus_investments_minus_cards_and_loans(self) -> None:
        """CA-24.21."""
        factories.account(self.owner, balance=D("1500.00"))
        factories.account(self.owner, balance=D("500.50"))
        factories.card(self.owner, balance=D("900.00"))
        # Crédito a favor no cartão não é dívida.
        factories.card(self.owner, balance=D("-40.00"))
        factories.loan(self.owner)
        factories.loan(self.owner, outstanding_balance=None)
        self.fill()

        net = services.summary(self.owner).net_worth

        self.assertEqual(
            (net.bank_balance, net.investments_balance, net.card_debt, net.loan_debt),
            (D("2000.50"), D("2597.67"), D("900.00"), D("3200.00")),
        )
        self.assertEqual(net.total, D("498.17"))
        self.assertIn("estimativa", net.note.lower())
        self.assertIn("app do banco", net.note)


class RateTextTests(FinancesTestCase):
    def test_the_contracted_rate_of_a_position(self) -> None:
        cases = (
            (D("103.00000000"), "CDI", None, "103% do CDI"),
            (D("100"), "SELIC", None, "100% da Selic"),
            (D("100"), "IPCA", D("5.50000000"), "100% do IPCA + 5,5% ao ano"),
            (D("0"), "IPCA", D("5.5"), "IPCA + 5,5% ao ano"),
            (None, "", D("12.25"), "12,25% ao ano"),
            (None, "IGPM", None, "IGP-M"),
            (D("98.5"), "", None, "98,5%"),
            (None, "", None, ""),
        )
        for rate, rate_type, fixed, expected in cases:
            with self.subTest(expected=expected):
                position = factories.investment(
                    self.owner, rate=rate, rate_type=rate_type, fixed_annual_rate=fixed
                )

                self.assertEqual(services.investment_rate_text(position), expected)

    def test_the_rate_of_a_contract_comes_as_a_fraction(self) -> None:
        cases = (
            (D("1.51817"), "PRE_FIXED", "YEARLY", "151,82% ao ano · pré-fixada"),
            (D("0.012"), "POST_FIXED", "MONTHLY", "1,2% ao mês · pós-fixada"),
            (D("0.25"), "PRE_FIXED", "AA", "25% ao ano · pré-fixada"),
            (D("0.25"), "PRE_FIXED", "", "25% · pré-fixada"),
            (None, "", "", ""),
        )
        for rate, kind, periodicity, expected in cases:
            with self.subTest(expected=expected):
                contract = factories.loan(
                    self.owner,
                    interest_rate=rate,
                    interest_rate_type=kind,
                    interest_rate_periodicity=periodicity,
                )

                self.assertEqual(services.loan_rate_text(contract), expected)
