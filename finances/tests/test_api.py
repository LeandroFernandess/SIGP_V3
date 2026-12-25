"""``/api/v1/finances/``: leituras do espelho e o botão Atualizar (RF24.12)."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from unittest import mock

from django.core.cache import cache
from django.utils import timezone

from accounts.tests.api import csrf_client
from finances import services
from finances.models import FinanceSyncState, FinanceTransaction
from finances.providers import pluggy_passport as pluggy
from finances.tests import factories, payloads
from finances.tests.support import FinancesTestCase
from finances.tests.test_sync import standard_provider

SUMMARY = "/api/v1/finances/summary/"
ACCOUNTS = "/api/v1/finances/accounts/"
TRANSACTIONS = "/api/v1/finances/transactions/"
BILLS = "/api/v1/finances/bills/"
INSTALLMENTS = "/api/v1/finances/installments/"
SYNC = "/api/v1/finances/sync/"


class MirrorTestCase(FinancesTestCase):
    """O espelho preenchido e o provedor proibido (CA-24.2)."""

    def setUp(self) -> None:
        super().setUp()
        patcher = mock.patch.object(
            pluggy.PluggyClient, "_send", side_effect=AssertionError("GET não chama o provedor")
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.bank = factories.account(self.owner, balance=Decimal("1500.00"))
        self.savings = factories.account(
            self.owner, name="Poupança", subtype="SAVINGS_ACCOUNT", balance=Decimal("500.50")
        )
        self.card = factories.card(self.owner)
        self.bill = factories.bill(self.card, total_amount=Decimal("512.34"))
        self.purchase = factories.transaction(
            self.card,
            bill=self.bill,
            amount=Decimal("57.90"),
            description="Mercado do Bairro",
            card_last4="1111",
            date=date(2026, 12, 3),
            category="Groceries",
        )
        self.payment = factories.transaction(
            self.card,
            bill=self.bill,
            amount=Decimal("-300.00"),
            transaction_type="CREDIT",
            description="Pagamento recebido",
            card_last4="1111",
            date=date(2026, 12, 9),
        )
        self.pending = factories.transaction(
            self.card,
            status="PENDING",
            amount=Decimal("80.00"),
            description="Padaria",
            card_last4="2222",
            date=date(2026, 12, 20),
        )
        self.pix = factories.transaction(
            self.bank,
            amount=Decimal("-25.00"),
            description="PIX enviado",
            payment_method="PIX",
            date=date(2026, 11, 30),
        )

    def get(self, url: str, **query):
        response = self.api.get(url, query)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()


class ReadTests(MirrorTestCase):
    def test_the_summary(self) -> None:
        factories.sync_state(
            self.owner,
            status="ERROR",
            error_code="provider_rate_limited",
            last_attempt_at=timezone.now(),
            last_success_at=timezone.now() - timedelta(days=1),
            accounts_count=3,
        )

        body = self.get(SUMMARY)

        self.assertEqual(
            set(body),
            {
                "sync",
                "bank_balance_total",
                "bank_accounts",
                "cards",
                "upcoming_due",
                "net_worth",
                "investments",
                "loans",
            },
        )
        self.assertEqual(body["bank_balance_total"], "2000.50")
        self.assertEqual([a["name"] for a in body["bank_accounts"]], ["Conta corrente", "Poupança"])
        (card,) = body["cards"]
        self.assertEqual(card["balance"], "900.00")
        self.assertEqual(card["open_bill_estimate"], "80.00")
        self.assertIn("estimativa", card["open_bill_note"].lower())
        self.assertIn("app do banco", card["open_bill_note"])
        self.assertEqual(card["used_credit_limit"], "900.00")
        self.assertEqual(body["sync"]["status"], "ERROR")
        self.assertEqual(body["sync"]["status_label"], "Falhou")
        self.assertIn("423", body["sync"]["error_message"])
        self.assertEqual(body["sync"]["accounts_count"], 3)

    def test_the_summary_of_an_empty_mirror(self) -> None:
        FinanceTransaction.objects.all().delete()
        self.card.delete()
        self.bank.delete()
        self.savings.delete()

        body = self.get(SUMMARY)

        self.assertEqual(body["bank_balance_total"], "0.00")
        self.assertEqual((body["bank_accounts"], body["cards"], body["upcoming_due"]), ([], [], []))
        self.assertIsNone(body["sync"]["status"])
        self.assertIsNone(body["sync"]["last_success_at"])
        self.assertEqual(body["sync"]["error_message"], "")

    def test_a_run_that_died_is_shown_as_interrupted(self) -> None:
        factories.sync_state(
            self.owner, status="RUNNING", last_attempt_at=timezone.now() - timedelta(hours=1)
        )

        body = self.get(SYNC)

        self.assertEqual((body["status"], body["error_code"]), ("ERROR", "sync_interrupted"))

    def test_a_recent_run_is_in_progress(self) -> None:
        factories.sync_state(self.owner, status="RUNNING", last_attempt_at=timezone.now())

        self.assertEqual(self.get(SYNC)["status_label"], "Em andamento")

    def test_the_accounts_come_complete(self) -> None:
        for index in range(25):
            factories.account(self.owner, name=f"Conta {index:02d}")

        body = self.get(ACCOUNTS)

        self.assertEqual(len(body), 28)
        card = next(a for a in body if a["account_type"] == "CREDIT")
        self.assertEqual(
            set(card),
            {
                "id",
                "account_type",
                "account_type_label",
                "subtype",
                "subtype_label",
                "name",
                "number_last4",
                "balance",
                "currency",
                "credit_brand",
                "credit_level",
                "credit_limit",
                "used_credit_limit",
                "available_credit_limit",
                "minimum_payment",
                "balance_due_date",
                "is_active",
                "inactive_note",
                "open_bill_estimate",
                "open_bill_note",
                "card_finals",
            },
        )
        self.assertEqual(card["subtype_label"], "Cartão de crédito")
        self.assertEqual(card["card_finals"], ["1111", "2222"])

    def test_the_statement_is_newest_first_with_the_original_signs(self) -> None:
        # CA-24.10: o valor e o tipo saem como o banco mandou.
        body = self.get(TRANSACTIONS)

        self.assertEqual(body["count"], 4)
        self.assertEqual(
            [row["description"] for row in body["results"]],
            ["Padaria", "Pagamento recebido", "Mercado do Bairro", "PIX enviado"],
        )
        payment = body["results"][1]
        self.assertEqual(
            (payment["amount"], payment["transaction_type"], payment["status"]),
            ("-300.00", "CREDIT", "POSTED"),
        )
        self.assertEqual(
            payment["account"],
            {
                "id": self.card.pk,
                "name": "Cartão principal",
                "account_type": "CREDIT",
                "number_last4": "1111",
            },
        )
        self.assertTrue(payment["has_bill"])
        self.assertFalse(body["results"][0]["has_bill"])
        self.assertEqual(body["results"][3]["payment_method"], "PIX")
        self.assertEqual(body["results"][0]["status_label"], "Pendente")

    def test_same_date_breaks_the_tie_by_id(self) -> None:
        later = factories.transaction(self.bank, date=date(2026, 12, 20), description="Depois")

        first = self.get(TRANSACTIONS)["results"][0]

        self.assertEqual(first["id"], later.pk)

    def test_each_filter(self) -> None:
        # CA-24.11: inclusive o final do cartão.
        cases: dict[str, tuple[dict[str, Any], list[str]]] = {
            "account": ({"account": self.bank.pk}, ["PIX enviado"]),
            "period": (
                {"from": "2026-12-03", "to": "2026-12-09"},
                ["Pagamento recebido", "Mercado do Bairro"],
            ),
            "from": ({"from": "2026-12-10"}, ["Padaria"]),
            "search": ({"search": "  mercado "}, ["Mercado do Bairro"]),
            "status": ({"status": "PENDING"}, ["Padaria"]),
            "final": ({"card_last4": "1111"}, ["Pagamento recebido", "Mercado do Bairro"]),
            "combined": ({"card_last4": "1111", "search": "pag"}, ["Pagamento recebido"]),
            "nothing": ({"account": 999999}, []),
        }
        for name, (query, expected) in cases.items():
            with self.subTest(name=name):
                body = self.get(TRANSACTIONS, **query)
                self.assertEqual([row["description"] for row in body["results"]], expected)

    def test_another_owners_account_returns_nothing(self) -> None:
        foreign = factories.account(self.other)
        factories.transaction(foreign, description="de outra pessoa")

        self.assertEqual(self.get(TRANSACTIONS, account=foreign.pk)["results"], [])
        self.assertNotIn("de outra pessoa", str(self.get(TRANSACTIONS)))

    def test_invalid_filters_are_refused_on_the_field(self) -> None:
        cases: dict[str, dict[str, Any]] = {
            "from": {"from": "31/12/2026"},
            "to": {"from": "2026-12-10", "to": "2026-12-01"},
            "status": {"status": "X"},
            "card_last4": {"card_last4": "12a4"},
            "account": {"account": 10**30},
            "search": {"search": "a" * 101},
        }
        for field, query in cases.items():
            with self.subTest(field=field):
                response = self.api.get(TRANSACTIONS, query)
                self.assertEqual(response.status_code, 400, response.content)
                self.assertIn(field, response.json()["fields"])

    def test_the_statement_has_twenty_per_page_without_more_queries(self) -> None:
        for index in range(30):
            factories.transaction(self.bank, description=f"item {index}")

        first = self.get(TRANSACTIONS)
        second = self.get(TRANSACTIONS, page=2)

        self.assertEqual(
            (first["count"], len(first["results"]), len(second["results"])), (34, 20, 14)
        )
        with self.assertNumQueries(3):
            self.api.get(TRANSACTIONS)

    def test_the_bill_total_is_the_providers_not_the_sum(self) -> None:
        """CA-24.8."""
        body = self.get(BILLS)

        (bill,) = body["results"]
        self.assertEqual(bill["total_amount"], "512.34")
        self.assertEqual(bill["transactions_count"], 2)
        self.assertNotEqual(
            Decimal(bill["total_amount"]), self.purchase.amount + self.payment.amount
        )
        self.assertEqual(bill["account"]["name"], "Cartão principal")

        detail = self.get(f"{BILLS}{self.bill.pk}/")

        self.assertEqual(detail["total_amount"], "512.34")
        self.assertEqual(
            [row["id"] for row in detail["transactions"]], [self.payment.pk, self.purchase.pk]
        )

    def test_the_bills_come_newest_due_first_with_their_details(self) -> None:
        newer = factories.bill(
            self.card,
            due_date=date(2027, 1, 10),
            payments=[{"valueType": "FULL_PAYMENT", "amount": "1.00"}],
            finance_charges=[{"type": "OTHER", "amount": "2.00", "currencyCode": "BRL"}],
        )

        body = self.get(BILLS)

        self.assertEqual([b["id"] for b in body["results"]], [newer.pk, self.bill.pk])
        self.assertEqual(
            body["results"][0]["payments"],
            [
                {
                    "value_type": "FULL_PAYMENT",
                    "payment_date": None,
                    "payment_mode": None,
                    "amount": "1.00",
                    "currency_code": None,
                }
            ],
        )
        self.assertEqual(
            body["results"][0]["finance_charges"],
            [{"type": "OTHER", "amount": "2.00", "currency_code": "BRL"}],
        )

    def test_the_bills_can_be_filtered_by_card(self) -> None:
        other_card = factories.card(self.owner, name="Outro")
        other_bill = factories.bill(other_card)

        body = self.get(BILLS, account=other_card.pk)

        self.assertEqual([b["id"] for b in body["results"]], [other_bill.pk])
        self.assertEqual(self.api.get(BILLS, {"account": "x"}).status_code, 400)

    def test_the_bill_list_does_not_grow_in_queries(self) -> None:
        for _ in range(5):
            factories.bill(self.card)

        with self.assertNumQueries(3):
            self.api.get(BILLS)

    def test_another_owners_bill_does_not_exist(self) -> None:
        foreign = factories.bill(factories.card(self.other))

        for url in (f"{BILLS}{foreign.pk}/", f"{BILLS}999999/", f"{BILLS}{10**30}/"):
            with self.subTest(url=url):
                self.assertEqual(self.api.get(url).status_code, 404)
        self.assertNotIn(foreign.pk, [b["id"] for b in self.get(BILLS)["results"]])

    def test_the_installment_groups_are_paginated(self) -> None:
        # CA-24.12.
        for index in range(22):
            factories.transaction(
                self.card,
                description=f"Compra {index:02d}",
                installment_number=1,
                total_installments=3,
                purchase_date=date(2026, 12, 1),
                card_last4="1111",
            )

        body = self.get(INSTALLMENTS)

        self.assertEqual((body["count"], len(body["results"])), (22, 20))
        group = body["results"][0]
        self.assertEqual(
            set(group),
            {
                "id",
                "description",
                "account",
                "card_last4",
                "total_installments",
                "amount",
                "purchase_date",
                "found",
                "paid",
                "remaining",
                "next_dates",
                "installments",
            },
        )
        self.assertEqual(
            set(group["installments"][0]),
            {"number", "date", "amount", "status", "status_label", "is_forecast"},
        )


class SyncApiTests(FinancesTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.fake = self.use_provider(standard_provider())
        patcher = mock.patch.dict(pluggy._clients, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_the_button_updates_the_mirror_and_returns_the_state(self) -> None:
        response = self.api.post(SYNC)

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual((body["status"], body["transactions_count"]), ("OK", 3))
        self.assertEqual(self.api.get(SYNC).json(), body)

    def test_reading_the_state_does_not_call_the_provider(self) -> None:
        self.api.get(SYNC)

        self.assertEqual(self.fake.calls, [])

    def test_twice_within_five_minutes_is_429_without_calling_the_provider(self) -> None:
        """CA-24.14."""
        self.api.post(SYNC)
        calls = len(self.fake.calls)
        state = FinanceSyncState.objects.values().get()

        response = self.api.post(SYNC)

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["code"], "sync_rate_limited")
        self.assertRegex(response.json()["detail"], r"(5 minutos|4 minutos e \d+ segundos?)")
        self.assertIn(response["Retry-After"], ("299", "300"))
        self.assertEqual(len(self.fake.calls), calls)
        self.assertEqual(FinanceSyncState.objects.values().get(), state)

    def test_it_works_again_after_the_wait(self) -> None:
        self.api.post(SYNC)
        cache.delete(services.cooldown_key(self.owner))

        self.assertEqual(self.api.post(SYNC).status_code, 200)

    def test_a_failure_also_counts_for_the_wait(self) -> None:
        self.fake.fail("/accounts", 423)
        self.api.post(SYNC)

        self.assertEqual(self.api.post(SYNC).status_code, 429)
        self.assertEqual(self.fake.paths().count("/accounts"), 1)

    def test_provider_failures_answer_with_the_code_and_keep_the_state(self) -> None:
        import requests

        cases = (
            (423, "provider_rate_limited", 503),
            (403, "provider_auth_error", 502),
            (404, "provider_error", 502),
            ([500, 500], "provider_unavailable", 502),
            ([requests.ReadTimeout(), requests.ReadTimeout()], "provider_timeout", 504),
            (None, "provider_bad_response", 502),
        )
        for outcome, code, status in cases:
            with self.subTest(code=code):
                cache.delete(services.cooldown_key(self.owner))
                if outcome is None:
                    from finances.tests.support import response as fake_response

                    self.fake.fail("/accounts", fake_response(200, raw="x"))
                else:
                    self.fake.fail(
                        "/accounts", *(outcome if isinstance(outcome, list) else [outcome])
                    )

                answer = self.api.post(SYNC)

                self.assertEqual(answer.status_code, status, answer.content)
                self.assertEqual(answer.json()["code"], code)
                self.assertNotIn("detalhe interno", answer.content.decode())
                state = self.api.get(SYNC).json()
                self.assertEqual((state["status"], state["error_code"]), ("ERROR", code))
                self.assertEqual(state["error_message"], answer.json()["detail"])

    def test_an_internal_failure_is_a_500_without_details(self) -> None:
        self.api.raise_request_exception = False
        with mock.patch("finances.sync._save", side_effect=RuntimeError("segredo interno")):
            answer = self.api.post(SYNC)

        self.assertEqual(answer.status_code, 500)
        self.assertNotIn("segredo interno", answer.content.decode())
        self.assertEqual(self.api.get(SYNC).json()["error_code"], "internal_error")

    def test_a_run_already_in_progress_is_409_and_does_not_cost_the_wait(self) -> None:
        from finances import sync

        cache.add(sync.lock_key(self.owner), "outra", 60)

        response = self.api.post(SYNC)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "sync_in_progress")
        self.assertIsNone(cache.get(services.cooldown_key(self.owner)))

    def test_saving_requires_csrf(self) -> None:
        client, _ = csrf_client()
        client.force_login(self.owner)

        response = client.post(SYNC)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")
        self.assertEqual(self.fake.calls, [])

    def test_the_answers_have_no_sensitive_data(self) -> None:
        """CA-24.13."""
        self.fake.transactions["conta-1"].append(
            payloads.transaction("t-nome", description=f"PIX {payloads.HOLDER} {payloads.CPF}")
        )
        self.api.post(SYNC)
        bill_id = self.api.get(BILLS).json()["results"][0]["id"]

        text = "".join(
            self.api.get(url).content.decode()
            for url in (
                SUMMARY,
                ACCOUNTS,
                TRANSACTIONS,
                BILLS,
                f"{BILLS}{bill_id}/",
                INSTALLMENTS,
                SYNC,
            )
        )

        for secret in (*payloads.SENSITIVE, "chave-de-api", "segredo-do-cliente", "item-de-teste"):
            self.assertNotIn(secret, text)
