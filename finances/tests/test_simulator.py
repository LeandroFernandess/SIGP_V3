"""A Pluggy simulada dos E2E cobre os casos que o RF24 precisa mostrar."""

from datetime import date
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, override_settings

from finances.providers import pluggy_passport as pluggy
from finances.providers.pluggy_simulator import HOLDER, SENSITIVE, SimulatedPluggy
from finances.tests.support import NoNetworkMixin

TODAY = date(2026, 12, 24)


class SimulatorTests(NoNetworkMixin, SimpleTestCase):
    def setUp(self) -> None:
        self.block_network()
        self.simulator = SimulatedPluggy(today=lambda: TODAY)
        self.calls: list[str] = []

        def send(method, url, **kwargs):
            self.calls.append(url)
            return self.simulator.request(method, url, **kwargs)

        self.client_ = pluggy.PluggyClient("x", "y", transport=send)
        self.snapshot = self.client_.fetch_snapshot("item")
        self.accounts = {a.provider_id: a for a in self.snapshot.accounts}

    def cards(self):
        return [a for a in self.snapshot.accounts if a.account_type == "CREDIT"]

    def test_there_are_two_bank_accounts_and_two_cards(self) -> None:
        self.assertEqual(
            [a.subtype for a in self.snapshot.accounts],
            ["CHECKING_ACCOUNT", "SAVINGS_ACCOUNT", "CREDIT_CARD", "CREDIT_CARD"],
        )

    def test_one_card_has_four_finals_and_the_other_is_idle(self) -> None:
        main, spare = self.cards()

        finals = {t.card_last4 for t in self.snapshot.transactions[main.provider_id]}
        self.assertEqual(len(finals), 4)
        self.assertEqual(self.snapshot.transactions[spare.provider_id], ())
        self.assertLessEqual(spare.credit_limit, Decimal("1.00"))

    def test_every_closed_bill_differs_from_the_sum_of_its_transactions(self) -> None:
        main = self.cards()[0]
        rows = self.snapshot.transactions[main.provider_id]
        bills = self.snapshot.bills[main.provider_id]

        self.assertGreaterEqual(len(bills), 3)
        for bill in bills:
            linked = [t.amount for t in rows if t.bill_id == bill.provider_id]
            self.assertTrue(linked, bill.provider_id)
            self.assertNotEqual(sum(linked), bill.total_amount)

    def test_the_open_bill_has_pending_purchases_without_a_bill(self) -> None:
        main = self.cards()[0]
        pending = [t for t in self.snapshot.transactions[main.provider_id] if t.status == "PENDING"]

        self.assertTrue(pending)
        self.assertTrue(all(not t.bill_id for t in pending))

    def test_installments_include_future_pending_ones(self) -> None:
        rows = self.snapshot.transactions[self.cards()[0].provider_id]
        installments = [t for t in rows if t.total_installments]

        self.assertTrue(any(t.status == "PENDING" and t.date > TODAY for t in installments))
        self.assertTrue(any(t.status == "POSTED" for t in installments))

    def test_there_is_enough_statement_for_two_pages(self) -> None:
        total = sum(len(rows) for rows in self.snapshot.transactions.values())

        self.assertGreater(total, 40)
        self.assertGreater(len([u for u in self.calls if "/v2/transactions" in u]), 3)

    def test_the_raw_payload_has_sensitive_data_that_never_comes_out(self) -> None:
        raw = self.simulator.request(
            "GET",
            "https://api.pluggy.ai/accounts",
            headers={"X-API-KEY": self.simulator.api_key},
        ).text
        self.assertIn(HOLDER, raw)
        text = repr(self.snapshot)
        for secret in SENSITIVE:
            self.assertNotIn(secret, text)

    def test_the_data_is_the_same_every_time(self) -> None:
        self.assertEqual(self.client_.fetch_snapshot("item"), self.snapshot)

    def test_a_read_without_the_key_is_refused(self) -> None:
        answer = self.simulator.request("GET", "https://api.pluggy.ai/accounts")

        self.assertEqual(answer.status_code, 401)

    def test_an_unknown_path_does_not_exist(self) -> None:
        answer = self.simulator.request(
            "GET",
            "https://api.pluggy.ai/transactions",
            headers={"X-API-KEY": self.simulator.api_key},
        )

        self.assertEqual(answer.status_code, 404)


class SimulatedSettingTests(NoNetworkMixin, SimpleTestCase):
    def test_the_shared_client_uses_the_simulator_and_needs_no_credentials(self) -> None:
        self.block_network()
        with (
            override_settings(PLUGGY_SIMULATED=True, PLUGGY_CLIENT_ID="", PLUGGY_CLIENT_SECRET=""),
            mock.patch.dict(pluggy._clients, clear=True),
        ):
            accounts, _ = pluggy.get_client().fetch_accounts("qualquer")

        self.assertEqual(len(accounts), 4)
