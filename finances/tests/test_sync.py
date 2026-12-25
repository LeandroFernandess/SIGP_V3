"""Sincronização: tudo ou nada, idempotente e sem dados pessoais (CA-24.5 a 24.7, 24.13)."""

import logging
from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from unittest import mock

from django.core.cache import cache
from django.db import DatabaseError, connection
from django.utils import timezone

from finances import sync
from finances.exceptions import (
    FinancesNotConfigured,
    NotFinancesOwner,
    SyncFailed,
    SyncInProgress,
)
from finances.models import (
    FinanceAccount,
    FinanceBill,
    FinanceInvestment,
    FinanceLoan,
    FinanceSyncState,
    FinanceTransaction,
)
from finances.providers import pluggy_passport as pluggy
from finances.tests import factories, payloads
from finances.tests.support import CLIENT_SECRET, ITEM_ID, FakePluggy, FinancesTestCase
from sections import services as sections

MIRROR = (FinanceAccount, FinanceBill, FinanceTransaction, FinanceInvestment, FinanceLoan)


def standard_provider() -> FakePluggy:
    fake = FakePluggy()
    fake.accounts = [
        payloads.bank_account("conta-1"),
        payloads.credit_account("cartao-1"),
    ]
    fake.transactions = {
        "conta-1": [
            payloads.transaction("t-banco", paymentData=payloads.payment_data("PIX"), amount=-80)
        ],
        "cartao-1": [
            payloads.transaction("t-fatura", creditCardMetadata=payloads.card_metadata()),
            payloads.transaction(
                "t-aberta",
                status="PENDING",
                creditCardMetadata={"cardNumber": "1111"},
                amount=40,
            ),
        ],
    }
    fake.bills = {"cartao-1": [payloads.bill("fatura-1")]}
    fake.investments = [
        payloads.investment("inv-1"),
        payloads.investment("inv-2", status="TOTAL_WITHDRAWAL", balance=0),
    ]
    fake.loans = [payloads.loan("emp-1")]
    return fake


def snapshot_of_the_mirror() -> list[list[Any]]:
    return [list(model.objects.order_by("pk").values()) for model in MIRROR]


class SyncTestCase(FinancesTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.fake = self.use_provider(standard_provider())
        patcher = mock.patch.dict(pluggy._clients, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_sync(self) -> FinanceSyncState:
        return sync.sync_finances(self.owner)

    def state(self) -> FinanceSyncState:
        return FinanceSyncState.objects.for_user(self.owner).get()


class SuccessTests(SyncTestCase):
    def test_it_mirrors_accounts_bills_and_transactions(self) -> None:
        before = timezone.now()

        state = self.run_sync()

        self.assertEqual(state.status, "OK")
        self.assertEqual(state.error_code, "")
        self.assertEqual(
            (state.accounts_count, state.bills_count, state.transactions_count), (2, 1, 3)
        )
        assert state.last_success_at and state.last_attempt_at  # noqa: S101 - estreita o tipo
        self.assertGreaterEqual(state.last_success_at, before)
        self.assertGreaterEqual(state.last_attempt_at, before)
        for model in MIRROR:
            self.assertEqual(set(model.objects.values_list("owner", flat=True)), {self.owner.pk})
        bill = FinanceBill.objects.get()
        self.assertEqual(bill.account.provider_id, "cartao-1")
        self.assertEqual(bill.total_amount, Decimal("512.34"))
        self.assertEqual(FinanceTransaction.objects.get(provider_id="t-fatura").bill, bill)
        self.assertIsNone(FinanceTransaction.objects.get(provider_id="t-aberta").bill)
        self.assertEqual(
            FinanceTransaction.objects.get(provider_id="t-banco").amount, Decimal("-80.00")
        )

    def test_running_it_again_changes_nothing_but_the_values_that_changed(self) -> None:
        self.run_sync()
        ids = {t.provider_id: t.pk for t in FinanceTransaction.objects.all()}
        self.fake.accounts[0]["balance"] = 10.5

        state = self.run_sync()

        self.assertEqual({t.provider_id: t.pk for t in FinanceTransaction.objects.all()}, ids)
        self.assertEqual(
            (state.accounts_count, state.bills_count, state.transactions_count), (2, 1, 3)
        )
        self.assertEqual(
            FinanceAccount.objects.get(provider_id="conta-1").balance, Decimal("10.50")
        )

    def test_what_left_the_provider_window_stays(self) -> None:
        self.run_sync()
        self.fake.transactions["cartao-1"] = []
        self.fake.bills["cartao-1"] = []

        state = self.run_sync()

        self.assertEqual((state.bills_count, state.transactions_count), (1, 3))

    def test_a_transaction_of_an_older_bill_still_links_to_it(self) -> None:
        self.run_sync()
        self.fake.bills["cartao-1"] = []
        self.fake.transactions["cartao-1"].append(
            payloads.transaction("t-atrasada", creditCardMetadata=payloads.card_metadata())
        )

        self.run_sync()

        item = FinanceTransaction.objects.get(provider_id="t-atrasada")
        self.assertEqual(item.bill, FinanceBill.objects.get(provider_id="fatura-1"))

    def test_an_unknown_bill_or_the_bill_of_another_card_is_not_linked(self) -> None:
        self.fake.accounts.append(payloads.credit_account("cartao-2"))
        self.fake.bills["cartao-2"] = [payloads.bill("fatura-2")]
        self.fake.transactions["cartao-1"] = [
            payloads.transaction(
                "t-outro", creditCardMetadata=payloads.card_metadata(billId="fatura-2")
            ),
            payloads.transaction(
                "t-nada", creditCardMetadata=payloads.card_metadata(billId="fatura-9")
            ),
        ]

        self.run_sync()

        for item in FinanceTransaction.objects.filter(provider_id__in=["t-outro", "t-nada"]):
            self.assertIsNone(item.bill, item.provider_id)

    def test_a_bill_of_another_card_already_stored_is_not_linked(self) -> None:
        # O cartão dono da fatura vem primeiro: no vínculo, ela já está no espelho.
        self.fake.accounts.insert(0, payloads.credit_account("cartao-2"))
        self.fake.bills["cartao-2"] = [payloads.bill("fatura-2")]
        self.fake.transactions["cartao-1"].append(
            payloads.transaction(
                "t-outro", creditCardMetadata=payloads.card_metadata(billId="fatura-2")
            )
        )

        self.run_sync()

        self.assertIsNone(FinanceTransaction.objects.get(provider_id="t-outro").bill)
        self.assertEqual(
            FinanceTransaction.objects.get(provider_id="t-fatura").bill,
            FinanceBill.objects.get(provider_id="fatura-1"),
        )

    def test_only_the_owners_rows_are_written_and_counted(self) -> None:
        foreign = factories.account(self.other, provider_id="conta-1", balance=Decimal("1.00"))

        state = self.run_sync()

        foreign.refresh_from_db()
        self.assertEqual(foreign.balance, Decimal("1.00"))
        self.assertEqual(state.accounts_count, 2)

    def test_the_inactive_card_rule(self) -> None:
        # CA-24.11.
        cases: dict[str, tuple[dict[str, Any], bool, bool]] = {
            "sem-uso-limite-minimo": ({"creditLimit": 0.01}, False, False),
            "sem-uso-limite-um-real": ({"creditLimit": 1}, False, False),
            "sem-uso-limite-maior": ({"creditLimit": 1.01}, False, True),
            "sem-uso-sem-limite": ({"creditLimit": None}, False, True),
            "com-uso-limite-minimo": ({"creditLimit": 0.01}, True, True),
            "bloqueado": ({"status": "BLOCKED"}, True, False),
            "cancelado": ({"status": "CANCELLED"}, True, False),
        }
        self.fake.accounts = [
            payloads.credit_account(name, credit=credit) for name, (credit, _, _) in cases.items()
        ]
        self.fake.accounts.append(payloads.bank_account("vazia"))
        self.fake.transactions = {
            name: [payloads.transaction(f"t-{name}")]
            for name, (_, used, _) in cases.items()
            if used
        }
        self.fake.bills = {}

        self.run_sync()

        active = dict(FinanceAccount.objects.values_list("provider_id", "is_active"))
        self.assertEqual(
            active, {name: expected for name, (_, _, expected) in cases.items()} | {"vazia": True}
        )


class PositionTests(SyncTestCase):
    """CA-24.17 e CA-24.20."""

    def counts(self, state: FinanceSyncState) -> tuple[int, int]:
        return state.investments_count, state.loans_count

    def test_it_mirrors_every_page_of_investments_and_loans_for_the_owner(self) -> None:
        self.fake.positions_page_size = 1
        self.fake.loans.append(payloads.loan("emp-2", payments={}))

        state = self.run_sync()

        self.assertEqual(self.counts(state), (2, 2))
        self.assertEqual(self.fake.paths().count("/investments"), 2)
        self.assertEqual(self.fake.paths().count("/loans"), 2)
        cdb = FinanceInvestment.objects.get(provider_id="inv-1")
        self.assertEqual(
            (cdb.owner, cdb.balance, cdb.amount_gross, cdb.is_active),
            (self.owner, Decimal("2079.67"), Decimal("2102.80"), True),
        )
        self.assertFalse(FinanceInvestment.objects.get(provider_id="inv-2").is_active)
        first, second = FinanceLoan.objects.order_by("provider_id")
        self.assertEqual(
            (first.owner, first.outstanding_balance, first.total_installments),
            (self.owner, Decimal("3200.50"), 24),
        )
        self.assertIsNone(second.outstanding_balance)

    def test_running_it_again_updates_without_duplicating(self) -> None:
        self.run_sync()
        ids = dict(FinanceInvestment.objects.values_list("provider_id", "pk"))
        loan = FinanceLoan.objects.get().pk
        self.fake.investments[0] = payloads.investment("inv-1", balance=2100)
        self.fake.loans[0] = payloads.loan("emp-1", payments={})

        state = self.run_sync()

        self.assertEqual(self.counts(state), (2, 1))
        self.assertEqual(dict(FinanceInvestment.objects.values_list("provider_id", "pk")), ids)
        self.assertEqual(
            FinanceInvestment.objects.get(provider_id="inv-1").balance, Decimal("2100.00")
        )
        updated = FinanceLoan.objects.get()
        self.assertEqual((updated.pk, updated.outstanding_balance), (loan, None))

    def test_what_left_the_provider_stays(self) -> None:
        self.run_sync()
        self.fake.investments = []
        self.fake.loans = []

        state = self.run_sync()

        self.assertEqual(self.counts(state), (2, 1))
        self.assertEqual(FinanceInvestment.objects.count(), 2)

    def test_the_counts_are_only_the_owners(self) -> None:
        foreign = factories.investment(self.other, provider_id="inv-1", balance=Decimal(1))
        factories.loan(self.other)

        state = self.run_sync()

        foreign.refresh_from_db()
        self.assertEqual(foreign.balance, Decimal(1))
        self.assertEqual(self.counts(state), (2, 1))


class FailureTests(SyncTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.run_sync()
        self.success = self.state().last_success_at
        self.mirror = snapshot_of_the_mirror()
        self.fake.calls.clear()
        # Novos dados no provedor: se algo fosse gravado, apareceria.
        self.fake.accounts[0]["balance"] = 1
        self.fake.transactions["conta-1"].append(payloads.transaction("t-novo"))

    def assert_untouched(self, code: str) -> None:
        state = self.state()
        self.assertEqual((state.investments_count, state.loans_count), (2, 1))
        self.assertEqual(snapshot_of_the_mirror(), self.mirror)
        self.assertEqual(state.status, "ERROR")
        self.assertEqual(state.error_code, code)
        self.assertEqual(state.last_success_at, self.success)
        self.assertEqual(
            (state.accounts_count, state.bills_count, state.transactions_count), (2, 1, 3)
        )
        assert state.last_attempt_at and self.success  # noqa: S101 - estreita o tipo
        self.assertGreater(state.last_attempt_at, self.success)

    def test_a_failure_in_the_middle_writes_nothing(self) -> None:
        """CA-24.7: contas e o primeiro extrato já lidos quando o segundo falha."""
        rows = self.fake.transactions["cartao-1"]
        self.fake.fail("/v2/transactions", None, 500, 500)

        with self.assertRaises(pluggy.ProviderUnavailable):
            self.run_sync()

        self.assertTrue(rows)
        self.assertEqual(self.fake.paths().count("/v2/transactions"), 3)
        self.assert_untouched("provider_unavailable")

    def test_a_failure_in_the_last_read_writes_nothing(self) -> None:
        self.fake.fail("/bills", 404)

        with self.assertRaises(pluggy.ProviderError):
            self.run_sync()

        self.assert_untouched("provider_error")

    def test_a_failure_in_the_loans_writes_nothing_of_the_rest(self) -> None:
        self.fake.investments.append(payloads.investment("inv-novo"))
        self.fake.fail("/loans", 423)

        with self.assertRaises(pluggy.ProviderRateLimited):
            self.run_sync()

        self.assert_untouched("provider_rate_limited")

    def test_a_database_failure_in_the_positions_rolls_back_the_statement(self) -> None:
        for model in (FinanceInvestment, FinanceLoan):
            with self.subTest(model=model.__name__):
                with (
                    mock.patch.object(
                        model.objects, "update_or_create", side_effect=DatabaseError("linha")
                    ),
                    self.assertRaises(SyncFailed),
                ):
                    self.run_sync()

                self.assert_untouched("internal_error")

    def test_the_operational_limit_is_not_retried_and_keeps_the_data(self) -> None:
        """CA-24.6."""
        self.fake.fail("/accounts", 423)

        with self.assertRaises(pluggy.ProviderRateLimited):
            self.run_sync()

        self.assertEqual(self.fake.paths().count("/accounts"), 1)
        self.assert_untouched("provider_rate_limited")

        self.run_sync()
        self.assertEqual(self.state().status, "OK")
        self.assertEqual(self.state().transactions_count, 4)

    def test_a_database_failure_rolls_everything_back(self) -> None:
        with (
            mock.patch.object(
                FinanceTransaction.objects,
                "update_or_create",
                side_effect=DatabaseError("Failing row contains (Mercado)"),
            ),
            self.assertRaises(SyncFailed) as raised,
        ):
            self.run_sync()

        # Só o nome do erro: o DETAIL do PostgreSQL traz a linha inteira.
        self.assertEqual(str(raised.exception), "DatabaseError")
        self.assertIsNone(raised.exception.__cause__)
        self.assertTrue(raised.exception.__suppress_context__)
        self.assert_untouched("internal_error")

    def test_a_bill_never_moves_to_another_card(self) -> None:
        """O mesmo id de fatura em outro cartão é inconsistência do provedor."""
        self.fake.accounts.append(payloads.credit_account("cartao-2"))
        self.fake.bills["cartao-2"] = [payloads.bill("fatura-1")]

        with self.assertRaises(pluggy.ProviderBadResponse):
            self.run_sync()

        self.assert_untouched("provider_bad_response")
        self.assertEqual(FinanceBill.objects.get().account.provider_id, "cartao-1")

    def test_the_lock_is_released_after_a_failure(self) -> None:
        self.fake.fail("/accounts", 423)
        with self.assertRaises(pluggy.ProviderRateLimited):
            self.run_sync()

        self.run_sync()


class GuardTests(SyncTestCase):
    def assert_nothing_happened(self) -> None:
        self.assertEqual(self.fake.calls, [])
        self.assertFalse(FinanceSyncState.objects.exists())
        self.assertFalse(FinanceAccount.objects.exists())

    def test_only_the_owner_can_be_synced(self) -> None:
        with self.assertRaises(NotFinancesOwner):
            sync.sync_finances(self.other)

        self.assert_nothing_happened()

    def test_without_credentials_the_provider_is_not_called(self) -> None:
        for name in ("PLUGGY_CLIENT_ID", "PLUGGY_CLIENT_SECRET", "PLUGGY_ITEM_ID"):
            with (
                self.subTest(name=name),
                self.settings(**{name: ""}),
                self.assertRaises(FinancesNotConfigured),
            ):
                self.run_sync()

        self.assert_nothing_happened()

    def test_a_disabled_section_is_never_written(self) -> None:
        sections.set_enabled_sections(self.owner, [])

        with self.assertRaises(sections.SectionInactive):
            self.run_sync()

        self.assert_nothing_happened()

    def test_disabling_during_the_reading_leaves_nothing_behind(self) -> None:
        """A desativação apaga (D-09); a sincronização em curso não recria nada."""
        original = self.fake.request

        def disable_midway(method, url, **kwargs):
            if url.endswith("/bills"):
                sections.set_enabled_sections(self.owner, [], confirm_delete=["finances"])
            return original(method, url, **kwargs)

        with (
            mock.patch("finances.providers.pluggy_passport.requests.request", disable_midway),
            self.assertRaises(sections.SectionInactive),
        ):
            self.run_sync()

        self.assertFalse(FinanceSyncState.objects.exists())
        self.assertFalse(FinanceAccount.objects.exists())

    def test_two_runs_at_once_are_refused(self) -> None:
        cache.add(sync.lock_key(self.owner), "outra-execução", 60)

        with self.assertRaises(SyncInProgress):
            self.run_sync()

        self.assert_nothing_happened()
        self.assertEqual(cache.get(sync.lock_key(self.owner)), "outra-execução")

    def test_the_lock_does_not_outlive_the_run(self) -> None:
        self.run_sync()

        self.assertIsNone(cache.get(sync.lock_key(self.owner)))


class PrivacyTests(SyncTestCase):
    """CA-24.13 e CA-24.4: nada sensível no banco nem no log."""

    def all_columns(self) -> str:
        rows = []
        with connection.cursor() as cursor:
            for model in (*MIRROR, FinanceSyncState):
                cursor.execute(f"SELECT * FROM {model._meta.db_table}")  # noqa: S608
                rows += cursor.fetchall()
            cursor.execute("SELECT cache_key, value FROM sigp_cache")
            rows += cursor.fetchall()
        return repr(rows)

    def test_the_database_has_no_sensitive_value_or_secret(self) -> None:
        self.fake.transactions["conta-1"].append(
            payloads.transaction("t-nome", description=f"PIX {payloads.HOLDER} {payloads.CPF}")
        )

        self.run_sync()

        stored = self.all_columns()
        secrets = (*payloads.SENSITIVE, *payloads.IDENTIFIERS)
        for secret in (*secrets, CLIENT_SECRET, ITEM_ID, "chave-de-api"):
            self.assertNotIn(secret, stored)

    def test_the_log_has_only_the_event_and_the_counts(self) -> None:
        with self.assertLogs(level=logging.DEBUG) as logs:
            self.run_sync()

        lines = [line for line in logs.output if "finances" in line]
        self.assertEqual(
            lines,
            [
                f"INFO:finances:finances.sync user={self.owner.pk} status=OK "
                "accounts=2 bills=1 transactions=3 investments=2 loans=1"
            ],
        )
        everything = "\n".join(logs.output)
        secrets = (*payloads.SENSITIVE, *payloads.IDENTIFIERS, "CDB DI", "Crédito pessoal")
        for secret in (*secrets, CLIENT_SECRET, ITEM_ID, "chave-de-api", "Mercado"):
            self.assertNotIn(secret, everything)

    def test_a_failure_logs_only_the_code(self) -> None:
        self.fake.fail("/accounts", 423)

        with (
            self.assertLogs("finances", level=logging.DEBUG) as logs,
            self.assertRaises(pluggy.ProviderRateLimited),
        ):
            self.run_sync()

        self.assertEqual(
            logs.output,
            [
                f"WARNING:finances:finances.sync user={self.owner.pk} status=ERROR "
                "code=provider_rate_limited accounts=0 bills=0 transactions=0 "
                "investments=0 loans=0"
            ],
        )


class RepeatedBillTests(SyncTestCase):
    def test_a_first_sync_with_one_bill_on_two_cards_writes_nothing(self) -> None:
        self.fake.accounts.append(payloads.credit_account("cartao-2"))
        self.fake.bills["cartao-2"] = [payloads.bill("fatura-1")]

        with self.assertRaises(pluggy.ProviderBadResponse):
            self.run_sync()

        self.assertEqual(snapshot_of_the_mirror(), [[] for _ in MIRROR])
        self.assertEqual(self.state().error_code, "provider_bad_response")


class StaleRunningTests(SyncTestCase):
    def test_an_old_running_state_is_replaced_by_the_new_run(self) -> None:
        factories.sync_state(
            self.owner, status="RUNNING", last_attempt_at=timezone.now() - timedelta(days=1)
        )

        state = self.run_sync()

        self.assertEqual(state.status, "OK")
        self.assertEqual(FinanceSyncState.objects.count(), 1)

    def test_the_dates_are_the_civil_ones(self) -> None:
        self.run_sync()

        self.assertEqual(FinanceBill.objects.get().due_date, date(2026, 12, 10))
