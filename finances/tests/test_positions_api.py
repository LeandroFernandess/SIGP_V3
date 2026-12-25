"""``investments/``, ``loans/`` e o patrimônio na Visão geral (CA-24.18 a 24.23)."""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from finances.providers import pluggy_passport as pluggy
from finances.tests import factories, payloads
from finances.tests.support import FinancesTestCase
from finances.tests.test_sync import standard_provider

SUMMARY = "/api/v1/finances/summary/"
INVESTMENTS = "/api/v1/finances/investments/"
LOANS = "/api/v1/finances/loans/"
D = Decimal


class MirrorTestCase(FinancesTestCase):
    """O provedor proibido: as telas só leem o espelho (CA-24.22)."""

    def setUp(self) -> None:
        super().setUp()
        patcher = mock.patch.object(
            pluggy.PluggyClient, "_send", side_effect=AssertionError("GET não chama o provedor")
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def get(self, url: str, **query):
        response = self.api.get(url, query)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()


class InvestmentListTests(MirrorTestCase):
    def test_a_position_with_values_labels_and_rate(self) -> None:
        """CA-24.18 e CA-24.22."""
        position = factories.investment(self.owner, quantity=D("200000"), unit_value=D("0.010514"))

        (row,) = self.get(INVESTMENTS)["results"]

        self.assertEqual(
            row,
            {
                "id": position.pk,
                "name": "CDB DI",
                "investment_type": "FIXED_INCOME",
                "type_label": "Renda fixa",
                "subtype": "CDB",
                "subtype_label": "CDB",
                "status": "ACTIVE",
                "status_label": "Ativa",
                "is_active": True,
                "currency": "BRL",
                "issuer": "Banco Exemplo",
                "amount_original": "2000.00",
                "amount_gross": "2102.80",
                "income_tax": "23.13",
                "financial_tax": "0.00",
                "balance": "2079.67",
                "amount_withdrawal": None,
                "gross_profit": "102.80",
                "gross_profit_pct": "5.14",
                "net_profit": "79.67",
                "net_profit_pct": "3.98",
                "quantity": "200000.00000000",
                "unit_value": "0.01051400",
                "rate_type": "CDI",
                "rate_type_label": "CDI",
                "rate_text": "103% do CDI",
                "rate_periodicity_label": "Diária",
                "reference_date": "2026-12-23",
                "issue_date": None,
                "purchase_date": None,
                "due_date": "2030-06-10",
                "grace_period_date": None,
            },
        )

    def test_the_redeemed_one_is_labeled_and_comes_after_the_active(self) -> None:
        factories.investment(
            self.owner, name="Velho", status="TOTAL_WITHDRAWAL", is_active=False, balance=D(0)
        )
        factories.investment(self.owner, name="Menor", balance=D("1.00"))
        factories.investment(self.owner, name="Maior", balance=D("9.00"))
        factories.investment(self.other, name="Alheio")

        rows = self.get(INVESTMENTS)["results"]

        self.assertEqual([row["name"] for row in rows], ["Maior", "Menor", "Velho"])
        self.assertEqual(rows[-1]["status_label"], "Resgatada")
        self.assertFalse(rows[-1]["is_active"])

    def test_a_position_without_name_or_status(self) -> None:
        factories.investment(self.owner, name="", status="", subtype="")

        (row,) = self.get(INVESTMENTS)["results"]

        self.assertEqual(
            (row["name"], row["status_label"], row["subtype_label"]),
            ("Renda fixa", "Não informada", ""),
        )

    def test_it_is_paginated_and_the_queries_do_not_grow(self) -> None:
        factories.investment(self.owner)
        with CaptureQueriesContext(connection) as one:
            self.get(INVESTMENTS)
        for _ in range(24):
            factories.investment(self.owner)
        with CaptureQueriesContext(connection) as many:
            body = self.get(INVESTMENTS)

        self.assertEqual(len(many), len(one))
        self.assertEqual((body["count"], len(body["results"])), (25, 20))
        self.assertEqual(len(self.get(INVESTMENTS, page=2)["results"]), 5)


class LoanListTests(MirrorTestCase):
    def test_a_contract_with_balance_installments_and_rate(self) -> None:
        """CA-24.20 e CA-24.22."""
        loan = factories.loan(
            self.owner,
            total_installments=24,
            paid_installments=9,
            due_installments=14,
            past_due_installments=1,
            remaining_installments=15,
            interest_rate=D("0.2517"),
            interest_rate_type="PRE_FIXED",
            interest_rate_periodicity="YEARLY",
            installment_periodicity="MONTHLY",
            cet=D("0.284"),
            next_installment_amount=D("250.00"),
        )

        (row,) = self.get(LOANS)["results"]

        self.assertEqual(
            row,
            {
                "id": loan.pk,
                "product_name": "Crédito pessoal",
                "loan_type": "CREDITO_PESSOAL_SEM_CONSIGNACAO",
                "loan_type_label": "Crédito pessoal sem consignação",
                "kind": "LOAN",
                "kind_label": "Empréstimo",
                "currency": "BRL",
                "contract_amount": "5000.00",
                "outstanding_balance": "3200.00",
                "total_remaining_amount": None,
                "next_installment_amount": "250.00",
                "cet_percent": "28.40",
                "rate_text": "25,17% ao ano · pré-fixada",
                "installment_periodicity_label": "Mensal",
                "contract_date": None,
                "due_date": None,
                "first_installment_due_date": None,
                "settlement_date": None,
                "total_installments": 24,
                "paid_installments": 9,
                "past_due_installments": 1,
                "remaining_installments": 15,
            },
        )

    def test_without_balance_rate_or_cet_they_are_null_and_never_zero(self) -> None:
        factories.loan(
            self.owner,
            product_name="",
            loan_type="CHEQUE_ESPECIAL",
            outstanding_balance=None,
            cet=D(0),
        )

        (row,) = self.get(LOANS)["results"]

        self.assertEqual(row["product_name"], "Cheque especial")
        self.assertIsNone(row["outstanding_balance"])
        self.assertIsNone(row["cet_percent"])
        self.assertEqual(row["rate_text"], "")

    def test_only_the_owners_contracts_paginated(self) -> None:
        for _ in range(21):
            factories.loan(self.owner)
        factories.loan(self.other)

        body = self.get(LOANS)

        self.assertEqual((body["count"], len(body["results"])), (21, 20))


class SummaryTests(MirrorTestCase):
    def test_the_net_worth_and_the_two_blocks(self) -> None:
        """CA-24.19 e CA-24.21."""
        factories.account(self.owner, balance=D("1500.00"))
        factories.card(self.owner, balance=D("900.00"))
        soon = timezone.localdate() + timedelta(days=10)
        cdb = factories.investment(self.owner, due_date=soon)
        factories.loan(self.owner)

        body = self.get(SUMMARY)

        note = body["net_worth"].pop("note")
        self.assertIn("app do banco", note)
        self.assertEqual(
            body["net_worth"],
            {
                "total": "-520.33",
                "bank_balance": "1500.00",
                "investments_balance": "2079.67",
                "card_debt": "900.00",
                "loan_debt": "3200.00",
            },
        )
        self.assertEqual(
            body["investments"],
            {
                "amount_original": "2000.00",
                "amount_gross": "2102.80",
                "income_tax": "23.13",
                "financial_tax": "0.00",
                "estimated_tax": "23.13",
                "balance": "2079.67",
                "gross_profit": "102.80",
                "gross_profit_pct": "5.14",
                "net_profit": "79.67",
                "net_profit_pct": "3.98",
                "active_count": 1,
                "withdrawn_count": 0,
                "pending_count": 0,
                "by_type": [
                    {
                        "value": "FIXED_INCOME",
                        "label": "Renda fixa",
                        "balance": "2079.67",
                        "share_pct": "100.00",
                    }
                ],
                "by_indexer": [
                    {"value": "CDI", "label": "CDI", "balance": "2079.67", "share_pct": "100.00"}
                ],
                "upcoming_maturities": [
                    {
                        "id": cdb.pk,
                        "name": "CDB DI",
                        "due_date": soon.isoformat(),
                        "balance": "2079.67",
                        "days_left": 10,
                    }
                ],
            },
        )
        self.assertEqual(
            body["loans"],
            {
                "contract_amount": "5000.00",
                "outstanding_balance": "3200.00",
                "count": 1,
                "without_balance_count": 0,
            },
        )

    def test_the_sync_state_has_the_new_counts(self) -> None:
        factories.sync_state(self.owner, status="OK", investments_count=4, loans_count=1)

        body = self.get("/api/v1/finances/sync/")

        self.assertEqual((body["investments_count"], body["loans_count"]), (4, 1))


class PrivacyTests(FinancesTestCase):
    """CA-24.23."""

    def test_the_answers_after_a_sync_have_no_identifier(self) -> None:
        fake = self.use_provider(standard_provider())
        fake.investments[0]["name"] = f"CDB {payloads.HOLDER} {payloads.ASSET_CODE}"
        with mock.patch.dict(pluggy._clients, clear=True):
            self.assertEqual(self.api.post("/api/v1/finances/sync/").status_code, 200)

        text = "".join(self.api.get(url).content.decode() for url in (SUMMARY, INVESTMENTS, LOANS))

        self.assertIn("CDB titular ***", text)
        for secret in (*payloads.SENSITIVE, *payloads.IDENTIFIERS):
            self.assertNotIn(secret, text)
