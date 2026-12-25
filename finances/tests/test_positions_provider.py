"""Investimentos e empréstimos no adaptador (RF24.14, RF24.15, CA-24.17, 24.20 e 24.23)."""

from datetime import date
from decimal import Decimal
from typing import Any

import requests

from finances.providers import pluggy_passport as pluggy
from finances.providers import records
from finances.tests import payloads
from finances.tests.support import ITEM_ID, response
from finances.tests.test_provider import AdapterTestCase

PATHS = ("/investments", "/loans")


class PaginationTests(AdapterTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.fake.positions_page_size = 2
        self.fake.investments = [payloads.investment(f"inv-{i}") for i in range(3)]
        self.fake.loans = [payloads.loan(f"emp-{i}") for i in range(3)]

    def queries(self, path: str) -> list[dict[str, Any]]:
        return [call["query"] for _, called, call in self.fake.calls if called == path]

    def test_every_page_of_investments_is_read(self) -> None:
        """CA-24.17."""
        found = self.client_.fetch_investments(ITEM_ID)

        self.assertEqual([item.provider_id for item in found], ["inv-0", "inv-1", "inv-2"])
        self.assertEqual(
            self.queries("/investments"),
            [
                {"itemId": ITEM_ID, "pageSize": "100", "page": "1"},
                {"itemId": ITEM_ID, "pageSize": "100", "page": "2"},
            ],
        )

    def test_every_page_of_loans_is_read(self) -> None:
        found = self.client_.fetch_loans(ITEM_ID)

        self.assertEqual([item.provider_id for item in found], ["emp-0", "emp-1", "emp-2"])
        self.assertEqual([query["page"] for query in self.queries("/loans")], ["1", "2"])

    def test_a_repeated_position_is_kept_once_with_the_last_version(self) -> None:
        self.fake.investments = [
            payloads.investment("a"),
            payloads.investment("b"),
            payloads.investment("a", balance=1),
        ]

        found = self.client_.fetch_investments(ITEM_ID)

        self.assertEqual(
            [(item.provider_id, item.balance) for item in found],
            [("a", Decimal("1.00")), ("b", Decimal("2079.67"))],
        )

    def test_no_positions_is_an_empty_answer(self) -> None:
        self.fake.investments = []

        self.assertEqual(self.client_.fetch_investments(ITEM_ID), ())
        self.assertEqual(len(self.queries("/investments")), 1)

    def test_an_answer_out_of_shape_is_refused(self) -> None:
        good = {"page": 1, "total": 0, "totalPages": 1, "results": []}
        cases = {
            "lista solta": [],
            "sem totalPages": {"page": 1, "results": []},
            "totalPages em texto": {**good, "totalPages": "1"},
            "totalPages negativo": {**good, "totalPages": -1},
            "outra página": {**good, "page": 2},
            "sem page": {"totalPages": 1, "results": []},
            "results que não é lista": {**good, "results": {}},
            "registro que não é objeto": {**good, "results": [1]},
            "páginas demais": {**good, "totalPages": pluggy.MAX_PAGES + 1},
        }
        for path in PATHS:
            read = (
                self.client_.fetch_investments
                if path == "/investments"
                else (self.client_.fetch_loans)
            )
            for name, body in cases.items():
                with self.subTest(path=path, case=name):
                    self.fake.calls.clear()
                    self.fake.fail(path, response(200, body))

                    with self.assertRaises(pluggy.ProviderBadResponse):
                        read(ITEM_ID)

                    self.assertEqual(len(self.queries(path)), 1)

    def test_a_401_authenticates_again_once(self) -> None:
        self.fake.positions_page_size = 500
        reads = {"/investments": self.client_.fetch_investments, "/loans": self.client_.fetch_loans}
        for path, read in reads.items():
            with self.subTest(path=path):
                read(ITEM_ID)
                self.fake.calls.clear()
                issued = self.fake.keys_issued
                self.fake.fail(path, 401)

                self.assertEqual(len(read(ITEM_ID)), 3)

                self.assertEqual(self.fake.paths(), [path, "/auth", path])
                self.assertEqual(self.fake.keys_issued, issued + 1)

    def test_the_operational_limit_is_not_retried(self) -> None:
        for path in PATHS:
            with self.subTest(path=path):
                self.fake.calls.clear()
                self.fake.fail(path, 423)

                with self.assertRaises(pluggy.ProviderRateLimited):
                    self.client_.fetch_investments(ITEM_ID)
                    self.client_.fetch_loans(ITEM_ID)

                self.assertEqual(len(self.queries(path)), 1)

    def test_a_temporary_failure_is_retried_once(self) -> None:
        self.fake.fail("/investments", requests.ReadTimeout(), None, 500, 500)

        with self.assertRaises(pluggy.ProviderUnavailable):
            self.client_.fetch_investments(ITEM_ID)

        self.assertEqual(len(self.queries("/investments")), 4)

    def test_the_snapshot_has_the_positions_of_the_item(self) -> None:
        self.fake.accounts = [payloads.bank_account()]

        snapshot = self.client_.fetch_snapshot(ITEM_ID)

        self.assertEqual((len(snapshot.investments), len(snapshot.loans)), (3, 3))

    def test_the_holder_of_the_accounts_is_hidden_in_positions_and_contracts(self) -> None:
        self.fake.accounts = [payloads.bank_account()]
        self.fake.investments = [payloads.investment(name=f"CDB {payloads.HOLDER}", owner=None)]
        self.fake.loans = [payloads.loan(productName=f"Crédito {payloads.HOLDER}")]

        snapshot = self.client_.fetch_snapshot(ITEM_ID)

        self.assertEqual(snapshot.investments[0].name, "CDB titular")
        self.assertEqual(snapshot.loans[0].product_name, "Crédito titular")

    def test_the_holder_of_a_position_is_hidden_in_the_contracts_too(self) -> None:
        """CA-24.23: sem ``owner`` nas contas, o nome visto nas posições ainda é escondido."""
        self.fake.accounts = [payloads.bank_account(owner=None)]
        self.fake.investments = [
            payloads.investment(name="CDB Fulano Secreto", owner="Fulano Secreto")
        ]
        self.fake.loans = [payloads.loan(productName="Crédito Fulano Secreto")]

        snapshot = self.client_.fetch_snapshot(ITEM_ID)

        self.assertEqual(snapshot.investments[0].name, "CDB titular")
        self.assertEqual(snapshot.loans[0].product_name, "Crédito titular")

    def test_the_holder_of_a_contract_row_is_hidden_in_the_product(self) -> None:
        self.fake.loans = [
            payloads.loan(productName="Crédito Fulano Secreto", owner="Fulano Secreto")
        ]

        (loan,) = self.client_.fetch_loans(ITEM_ID)

        self.assertEqual(loan.product_name, "Crédito titular")


class InvestmentRecordTests(AdapterTestCase):
    def one(self, **extra: Any) -> records.InvestmentData:
        self.fake.investments = [payloads.investment(**extra)]
        (item,) = self.client_.fetch_investments(ITEM_ID)
        return item

    def test_the_values_are_decimals_and_the_dates_civil(self) -> None:
        item = self.one()

        self.assertEqual(
            item,
            records.InvestmentData(
                provider_id="inv-1",
                name="CDB DI",
                investment_type="FIXED_INCOME",
                subtype="CDB",
                status="ACTIVE",
                currency="BRL",
                amount_original=Decimal("2000.00"),
                amount_gross=Decimal("2102.80"),
                income_tax=Decimal("23.13"),
                financial_tax=Decimal("0.00"),
                balance=Decimal("2079.67"),
                amount_withdrawal=Decimal("2079.67"),
                amount_profit=None,
                quantity=Decimal("200000.00000000"),
                unit_value=Decimal("0.01051400"),
                issuer="Banco Exemplo",
                rate=Decimal("103.00000000"),
                rate_type="CDI",
                rate_periodicity="DAILY",
                fixed_annual_rate=None,
                reference_date=date(2026, 12, 23),
                issue_date=date(2025, 6, 10),
                purchase_date=date(2025, 6, 10),
                due_date=date(2030, 6, 10),
                grace_period_date=None,
                is_active=True,
            ),
        )

    def test_an_instant_is_read_in_sao_paulo_and_midnight_utc_is_the_written_day(self) -> None:
        item = self.one(date="2026-12-24T01:30:00.000Z", dueDate="2030-06-10")

        self.assertEqual(item.reference_date, date(2026, 12, 23))
        self.assertEqual(item.due_date, date(2030, 6, 10))

    def test_redeemed_and_pending_positions_are_not_active(self) -> None:
        for status, active in (
            ("ACTIVE", True),
            ("TOTAL_WITHDRAWAL", False),
            ("PENDING", False),
            (None, True),
        ):
            with self.subTest(status=status):
                self.assertEqual(self.one(status=status).is_active, active)

    def test_unknown_codes_fall_back_safely(self) -> None:
        item = self.one(
            type="algo livre",
            subtype=f"CDB {payloads.HOLDER}",
            status="x" * 60,
            rateType=7,
            ratePeriodicity="ao dia",
            currencyCode=None,
        )

        self.assertEqual(item.investment_type, "OTHER")
        self.assertEqual(
            (item.subtype, item.status, item.rate_type, item.rate_periodicity), ("", "", "", "")
        )
        self.assertEqual(item.currency, "BRL")

    def test_the_free_text_is_filtered_and_truncated(self) -> None:
        item = self.one(
            name=f"CDB {payloads.HOLDER} {payloads.ASSET_CODE} " + "x" * 200,
            issuer=f"Banco {payloads.CPF} {payloads.ASSET_NUMBER}",
        )

        self.assertEqual(len(item.name), 120)
        self.assertTrue(item.name.startswith("CDB titular *** x"))
        self.assertEqual(item.issuer, "Banco *** ***")

    def test_a_ticker_or_a_year_in_the_name_is_not_taken_for_an_identifier(self) -> None:
        item = self.one(name="PETR4 2030", code="PETR4", number="2030")

        self.assertEqual(item.name, "PETR4 2030")

    def test_a_position_without_optional_values(self) -> None:
        item = self.one(
            amountOriginal=None,
            amount=None,
            taxes=None,
            taxes2=None,
            amountWithdrawal=None,
            quantity=None,
            value=None,
            rate=None,
            issuer=None,
            name=None,
            date=None,
            dueDate=None,
        )

        self.assertIsNone(item.amount_original)
        self.assertIsNone(item.amount_gross)
        self.assertIsNone(item.quantity)
        self.assertIsNone(item.due_date)
        self.assertEqual((item.name, item.issuer), ("", ""))

    def test_a_value_that_rounds_up_to_the_column_limit_is_refused(self) -> None:
        with self.assertRaises(pluggy.ProviderBadResponse):
            records._money("999999999999.995")
        with self.assertRaises(pluggy.ProviderBadResponse):
            records._rate("99999999.999999995")

    def test_an_invalid_position_is_refused(self) -> None:
        cases: tuple[dict[str, Any], ...] = (
            {"balance": None},
            {"balance": "muito"},
            {"amount": True},
            {"rate": "NaN"},
            {"rate": 10**12},
            {"quantity": 10**20},
            {"id": ""},
        )
        for extra in cases:
            with self.subTest(extra=extra), self.assertRaises(pluggy.ProviderBadResponse):
                self.one(**extra)

    def test_nothing_that_identifies_comes_out(self) -> None:
        """CA-24.23."""
        item = self.one()

        text = repr(item)
        for secret in payloads.IDENTIFIERS:
            self.assertNotIn(secret, text)


class LoanRecordTests(AdapterTestCase):
    def one(self, **extra: Any) -> records.LoanData:
        self.fake.loans = [payloads.loan(**extra)]
        # Em produção o filtro vem das contas (``fetch_snapshot``).
        (item,) = self.client_.fetch_loans(ITEM_ID, records.Redactor([payloads.HOLDER]))
        return item

    def test_the_contract_with_balance_installments_and_rate(self) -> None:
        """CA-24.20."""
        self.assertEqual(
            self.one(),
            records.LoanData(
                provider_id="emp-1",
                product_name="Crédito pessoal",
                loan_type="CREDITO_PESSOAL_SEM_CONSIGNACAO",
                kind="LOAN",
                currency="BRL",
                contract_amount=Decimal("5000.00"),
                outstanding_balance=Decimal("3200.50"),
                total_remaining_amount=None,
                next_installment_amount=None,
                cet=Decimal("0.28400000"),
                interest_rate=Decimal("0.25170000"),
                interest_rate_type="PRE_FIXED",
                interest_rate_periodicity="YEARLY",
                installment_periodicity="MONTHLY",
                contract_date=date(2026, 3, 2),
                due_date=date(2028, 3, 10),
                first_installment_due_date=date(2026, 4, 10),
                settlement_date=None,
                total_installments=24,
                paid_installments=9,
                due_installments=14,
                past_due_installments=1,
                remaining_installments=15,
            ),
        )

    def test_a_balance_that_was_not_informed_is_not_zero(self) -> None:
        self.assertIsNone(self.one(payments={}).outstanding_balance)
        self.assertIsNone(self.one(payments=None).outstanding_balance)
        self.assertEqual(
            self.one(payments={"contractOutstandingBalance": 0}).outstanding_balance,
            Decimal("0.00"),
        )

    def test_total_remaining_and_next_installment_when_the_provider_sends_them(self) -> None:
        item = self.one(
            payments={"contractOutstandingBalance": 10, "totalRemainingAmount": 12.5},
            installments={"nextInstallmentAmount": 2},
        )

        self.assertEqual(item.total_remaining_amount, Decimal("12.50"))
        self.assertEqual(item.next_installment_amount, Decimal("2.00"))

    def test_the_post_fixed_rate_when_there_is_no_pre_fixed_one(self) -> None:
        item = self.one(
            interestRates=[
                {"preFixedRate": 0, "postFixedRate": 0},
                {"preFixedRate": 0, "postFixedRate": 1.1, "taxPeriodicity": "AA"},
            ]
        )

        self.assertEqual(
            (item.interest_rate, item.interest_rate_type, item.interest_rate_periodicity),
            (Decimal("1.10000000"), "POST_FIXED", "AA"),
        )

    def test_without_a_rate_there_is_none(self) -> None:
        cases: tuple[Any, ...] = (None, [], [{}], [{"preFixedRate": 0, "postFixedRate": 0}])
        for rates in cases:
            with self.subTest(rates=rates):
                item = self.one(interestRates=rates)

                self.assertEqual((item.interest_rate, item.interest_rate_type), (None, ""))

    def test_zeroed_or_absent_installments(self) -> None:
        zeroed = self.one(
            installments={
                "totalNumberOfInstallments": 0,
                "paidInstallments": 0,
                "dueInstallments": 0,
                "pastDueInstallments": 0,
            }
        )
        absent = self.one(installments=None)

        self.assertEqual((zeroed.total_installments, zeroed.remaining_installments), (0, 0))
        self.assertEqual((absent.total_installments, absent.remaining_installments), (None, None))

    def test_the_codes_and_the_product_are_filtered(self) -> None:
        item = self.one(
            type="algo livre",
            kind=None,
            installmentPeriodicity="por mês",
            productName=f"Empréstimo {payloads.HOLDER} {payloads.CONTRACT_NUMBER}",
        )

        self.assertEqual((item.loan_type, item.kind, item.installment_periodicity), ("", "", ""))
        self.assertEqual(item.product_name, "Empréstimo titular ***")

    def test_a_long_open_finance_type_fits(self) -> None:
        code = "CAPITAL_GIRO_PRAZO_VENCIMENTO_SUPERIOR_365_DIAS"

        self.assertEqual(self.one(type=code).loan_type, code)

    def test_nothing_that_identifies_comes_out(self) -> None:
        """CA-24.23."""
        text = repr(self.one())

        for secret in payloads.IDENTIFIERS:
            self.assertNotIn(secret, text)
