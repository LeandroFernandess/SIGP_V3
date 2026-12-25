"""O adaptador da Pluggy contra HTTP simulado (RNF15, CA-24.4, CA-24.5 e CA-24.13)."""

import json
import logging
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlsplit

import requests
from django.test import SimpleTestCase, override_settings

from finances.providers import pluggy_passport as pluggy
from finances.providers import records
from finances.tests import payloads
from finances.tests.support import (
    CLIENT_ID,
    CLIENT_SECRET,
    ITEM_ID,
    FakePluggy,
    NoNetworkMixin,
    response,
)


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class AdapterTestCase(NoNetworkMixin, SimpleTestCase):
    def setUp(self) -> None:
        self.block_network()
        self.fake = FakePluggy()
        self.clock = Clock()
        self.sleeps: list[float] = []
        self.client_ = pluggy.PluggyClient(
            CLIENT_ID,
            CLIENT_SECRET,
            transport=self.fake.request,
            clock=self.clock,
            sleep=self.sleeps.append,
        )

    def accounts(self) -> tuple[pluggy.AccountData, ...]:
        return self.client_.fetch_accounts(ITEM_ID)[0]

    def transactions(self, account: str = "conta-1") -> tuple[pluggy.TransactionData, ...]:
        _, redactor = self.client_.fetch_accounts(ITEM_ID)
        return self.client_.fetch_transactions(account, redactor)

    def one_transaction(self, **extra: Any) -> pluggy.TransactionData:
        self.fake.accounts = [payloads.bank_account()]
        self.fake.transactions = {"conta-1": [payloads.transaction("t-1", **extra)]}
        (item,) = self.transactions()
        return item


class AuthenticationTests(AdapterTestCase):
    def test_it_authenticates_once_and_sends_the_key_on_each_read(self) -> None:
        self.accounts()
        self.client_.fetch_bills("cartao-1")

        self.assertEqual(self.fake.paths(), ["/auth", "/accounts", "/bills"])
        method, _, auth = self.fake.calls[0]
        self.assertEqual(method, "POST")
        self.assertEqual(auth["json"], {"clientId": CLIENT_ID, "clientSecret": CLIENT_SECRET})
        for _, _, call in self.fake.calls[1:]:
            self.assertEqual(call["headers"]["X-API-KEY"], "chave-de-api-1")
        for _, _, call in self.fake.calls:
            self.assertEqual(call["timeout"], (5, 30))
            self.assertFalse(call["allow_redirects"])
            self.assertTrue(call["url"].startswith("https://api.pluggy.ai/"))

    def test_the_key_is_renewed_before_it_expires(self) -> None:
        self.accounts()
        self.clock.now += 2 * 60 * 60 - 301
        self.accounts()
        self.assertEqual(self.fake.keys_issued, 1)

        self.clock.now += 2
        self.accounts()

        self.assertEqual(self.fake.keys_issued, 2)

    def test_a_401_authenticates_again_and_repeats_once(self) -> None:
        self.accounts()
        self.fake.fail("/accounts", 401)

        self.accounts()

        self.assertEqual(
            self.fake.paths(), ["/auth", "/accounts", "/accounts", "/auth", "/accounts"]
        )
        self.assertEqual(self.fake.calls[-1][2]["headers"]["X-API-KEY"], "chave-de-api-2")

    def test_a_second_401_is_an_authentication_error(self) -> None:
        self.fake.fail("/accounts", 401, 401)

        with self.assertRaises(pluggy.ProviderAuthError) as raised:
            self.accounts()

        self.assertEqual(raised.exception.code, "provider_auth_error")
        self.assertEqual(self.fake.paths().count("/accounts"), 2)
        self.assertEqual(self.fake.keys_issued, 2)

    def test_bad_credentials_are_an_authentication_error_without_retry(self) -> None:
        for status in (401, 403):
            with self.subTest(status=status):
                self.fake.calls.clear()
                self.fake.fail("/auth", status)

                with self.assertRaises(pluggy.ProviderAuthError):
                    self.accounts()

                self.assertEqual(self.fake.paths(), ["/auth"])

    def test_an_auth_answer_without_a_key_is_refused(self) -> None:
        self.fake.fail("/auth", response(200, {"apiKey": ""}))

        with self.assertRaises(pluggy.ProviderBadResponse):
            self.accounts()


class FailureTests(AdapterTestCase):
    def assert_fails(self, error: type[pluggy.ProviderError], code: str, calls: int) -> None:
        with self.assertRaises(error) as raised:
            self.accounts()
        self.assertEqual(raised.exception.code, code)
        self.assertEqual(self.fake.paths().count("/accounts"), calls)
        self.assertIsNone(raised.exception.__cause__)
        self.assertTrue(raised.exception.__suppress_context__ or not raised.exception.__context__)
        text = f"{raised.exception} {raised.exception!r}"
        for secret in ("detalhe interno", "chave-de-api", CLIENT_SECRET, ITEM_ID):
            self.assertNotIn(secret, text)

    def test_423_is_an_operational_limit_and_is_not_repeated(self) -> None:
        self.fake.fail("/accounts", 423, 423)

        self.assert_fails(pluggy.ProviderRateLimited, "provider_rate_limited", 1)
        self.assertEqual(self.sleeps, [])

    def test_temporary_statuses_are_retried_and_then_fail(self) -> None:
        for status in (429, 500, 502, 503, 504):
            with self.subTest(status=status):
                self.fake.calls.clear()
                self.sleeps.clear()
                self.fake.fail("/accounts", status, status)

                self.assert_fails(pluggy.ProviderUnavailable, "provider_unavailable", 2)
                self.assertEqual(len(self.sleeps), 1)

    def test_a_temporary_failure_followed_by_success_works(self) -> None:
        self.fake.accounts = [payloads.bank_account()]
        self.fake.fail("/accounts", 503)

        self.assertEqual(len(self.accounts()), 1)

    def test_a_timeout_is_retried_and_then_reported(self) -> None:
        for error in (requests.ReadTimeout("x"), requests.ConnectTimeout("x")):
            with self.subTest(error=type(error).__name__):
                self.fake.calls.clear()
                self.fake.fail("/accounts", error, error)

                self.assert_fails(pluggy.ProviderTimeout, "provider_timeout", 2)

    def test_a_network_failure_is_retried_and_then_unavailable(self) -> None:
        error = requests.ConnectionError(f"https://api.pluggy.ai/accounts?itemId={ITEM_ID}")
        self.fake.fail("/accounts", error, error)

        self.assert_fails(pluggy.ProviderUnavailable, "provider_unavailable", 2)

    def test_other_client_errors_are_not_retried(self) -> None:
        for status in (400, 404, 410, 418):
            with self.subTest(status=status):
                self.fake.calls.clear()
                self.fake.fail("/accounts", status)

                self.assert_fails(pluggy.ProviderError, "provider_error", 1)

    def test_a_403_is_an_authentication_problem(self) -> None:
        self.fake.fail("/accounts", 403)

        self.assert_fails(pluggy.ProviderAuthError, "provider_auth_error", 1)

    def test_a_redirect_is_not_followed(self) -> None:
        self.fake.fail("/accounts", response(302))

        self.assert_fails(pluggy.ProviderError, "provider_error", 1)

    def test_invalid_json_or_shape_is_a_bad_response(self) -> None:
        for answer in (
            response(200, raw="<html>erro</html>"),
            response(200, {"total": 3}),
            response(200, ["texto"]),
            response(200, [{"type": "BANK"}]),
            response(200, [payloads.bank_account(type="INVESTMENT")]),
            response(200, [payloads.bank_account(balance="muito")]),
            response(200, [payloads.bank_account(balance=None)]),
            response(200, [payloads.bank_account(balance=1e15)]),
        ):
            with self.subTest(answer=answer.text[:60]):
                self.fake.calls.clear()
                self.fake.fail("/accounts", answer)

                self.assert_fails(pluggy.ProviderBadResponse, "provider_bad_response", 1)


class PaginationTests(AdapterTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.fake.accounts = [payloads.bank_account()]

    def pages(self, *answers: Any) -> None:
        self.fake.fail("/v2/transactions", *answers)

    def page(self, ids: list[str], following: str | None) -> Any:
        return response(200, {"results": [payloads.transaction(i) for i in ids], "next": following})

    def queries(self) -> list[dict[str, Any]]:
        return [call["query"] for _, path, call in self.fake.calls if path == "/v2/transactions"]

    def test_an_opaque_cursor_is_sent_back_with_the_account(self) -> None:
        self.pages(
            self.page(["a", "b"], "abc=="), self.page(["c"], "/def+"), self.page(["d"], None)
        )

        ids = [item.provider_id for item in self.transactions()]

        self.assertEqual(ids, ["a", "b", "c", "d"])
        self.assertEqual(
            self.queries(),
            [
                {"accountId": "conta-1"},
                {"accountId": "conta-1", "cursor": "abc=="},
                {"accountId": "conta-1", "cursor": "/def+"},
            ],
        )

    def test_a_next_url_reuses_only_its_path_and_query(self) -> None:
        for following in (
            "https://outro.example.com/v2/transactions?accountId=conta-1&after=9",
            "/v2/transactions?accountId=conta-1&after=9",
            "v2/transactions?accountId=conta-1&after=9",
            "?after=9",
        ):
            with self.subTest(following=following):
                self.fake.calls.clear()
                self.pages(self.page(["a"], following), self.page(["b"], None))

                self.assertEqual(len(self.transactions()), 2)

                _, _, call = self.fake.calls[-1]
                self.assertTrue(call["url"].startswith("https://api.pluggy.ai/v2/transactions"))
                self.assertEqual(call["query"], {"accountId": "conta-1", "after": "9"})

    def test_a_next_url_to_another_path_is_refused(self) -> None:
        self.pages(self.page(["a"], "https://api.pluggy.ai/auth?x=1"))

        with self.assertRaises(pluggy.ProviderBadResponse):
            self.transactions()

    def test_an_empty_page_ends_the_reading(self) -> None:
        self.pages(self.page(["a"], "1"), self.page([], "2"))

        self.assertEqual(len(self.transactions()), 1)
        self.assertEqual(len(self.queries()), 2)

    def test_a_repeated_id_becomes_one_transaction(self) -> None:
        self.pages(self.page(["a", "a"], "1"), self.page(["a", "b"], None))

        self.assertEqual([item.provider_id for item in self.transactions()], ["a", "b"])

    def test_endless_pages_stop_at_the_limit_and_fail(self) -> None:
        self.pages(*[self.page([f"t{i}"], str(i)) for i in range(pluggy.MAX_PAGES + 5)])

        with self.assertRaises(pluggy.ProviderBadResponse):
            self.transactions()

        self.assertEqual(len(self.queries()), pluggy.MAX_PAGES)


class SanitizationTests(AdapterTestCase):
    def test_a_bank_account_keeps_only_what_the_screen_needs(self) -> None:
        self.fake.accounts = [payloads.bank_account()]

        (account,) = self.accounts()

        self.assertEqual(account.provider_id, "conta-1")
        self.assertEqual(account.account_type, "BANK")
        self.assertEqual(account.subtype, "CHECKING_ACCOUNT")
        self.assertEqual(account.number_last4, "9014")
        self.assertEqual(account.balance, Decimal("1234.56"))
        self.assertEqual(account.currency, "BRL")
        self.assertIsNone(account.credit_limit)
        self.assertIsNone(account.balance_due_date)
        self.assert_clean(account)

    def test_a_card_takes_the_credit_fields(self) -> None:
        self.fake.accounts = [payloads.credit_account()]

        (card,) = self.accounts()

        self.assertEqual(
            (card.credit_brand, card.credit_level, card.balance_due_date, card.status),
            ("MASTERCARD", "BLACK", date(2027, 1, 10), "ACTIVE"),
        )
        self.assertEqual(
            (card.credit_limit, card.available_credit_limit, card.minimum_payment),
            (Decimal("5000.00"), Decimal("4100.25"), Decimal("90.00")),
        )
        self.assert_clean(card)

    def test_missing_credit_values_stay_empty(self) -> None:
        self.fake.accounts = [
            payloads.credit_account(
                credit={"creditLimit": None, "balanceDueDate": None, "brand": None}
            )
        ]

        (card,) = self.accounts()

        self.assertIsNone(card.credit_limit)
        self.assertIsNone(card.balance_due_date)
        self.assertEqual(card.credit_brand, "")

    def test_the_account_list_may_come_wrapped(self) -> None:
        self.fake.fail("/accounts", response(200, {"results": [payloads.bank_account()]}))

        self.assertEqual(len(self.accounts()), 1)

    def test_the_utc_instant_becomes_the_sao_paulo_date(self) -> None:
        for moment, expected in (
            ("2026-12-10T02:59:00.000Z", date(2026, 12, 9)),
            ("2026-12-10T03:00:00.000Z", date(2026, 12, 10)),
            ("2026-12-10", date(2026, 12, 10)),
        ):
            with self.subTest(moment=moment):
                self.assertEqual(self.one_transaction(date=moment).date, expected)

    def test_the_card_metadata_is_read(self) -> None:
        item = self.one_transaction(creditCardMetadata=payloads.card_metadata())

        self.assertEqual(
            (item.installment_number, item.total_installments, item.card_last4, item.bill_id),
            (2, 5, "2222", "fatura-1"),
        )
        self.assertEqual(item.purchase_date, date(2026, 10, 2))
        self.assertEqual(item.bill_forecast_date, date(2027, 1, 1))

    def test_absent_or_odd_card_metadata_stays_empty(self) -> None:
        item = self.one_transaction(
            creditCardMetadata={
                "cardNumber": "12",
                "billForecastDate": "2027-13",
                "installmentNumber": 0,
                "totalInstallments": "abc",
            }
        )

        self.assertIsNone(item.card_last4)
        self.assertIsNone(item.bill_forecast_date)
        self.assertIsNone(item.installment_number)
        self.assertIsNone(item.total_installments)
        self.assertIsNone(item.purchase_date)
        self.assertEqual(item.bill_id, "")

    def test_a_long_card_number_leaves_only_the_last_four_digits(self) -> None:
        item = self.one_transaction(creditCardMetadata={"cardNumber": payloads.CARD_NUMBER})

        self.assertEqual(item.card_last4, "1111")

    def test_only_the_payment_method_comes_from_the_payment_data(self) -> None:
        item = self.one_transaction(paymentData=payloads.payment_data("PIX"))

        self.assertEqual(item.payment_method, "PIX")
        self.assert_clean(item)

    def test_a_payment_method_that_is_not_a_code_is_dropped(self) -> None:
        item = self.one_transaction(paymentData={"paymentMethod": payloads.HOLDER})

        self.assertEqual(item.payment_method, "")

    def test_the_sign_and_type_are_kept_as_the_provider_sent(self) -> None:
        purchase = self.one_transaction(amount=57.9, type="DEBIT", status="PENDING")
        payment = self.one_transaction(amount=-300.0, type="CREDIT")

        self.assertEqual(
            (purchase.amount, purchase.transaction_type, purchase.status),
            (Decimal("57.90"), "DEBIT", "PENDING"),
        )
        self.assertEqual((payment.amount, payment.transaction_type), (Decimal("-300.00"), "CREDIT"))

    def test_a_foreign_purchase_keeps_the_value_in_the_account_currency(self) -> None:
        item = self.one_transaction(amount=20.0, currencyCode="USD", amountInAccountCurrency=108.45)

        self.assertEqual(item.amount, Decimal("108.45"))

    def test_bank_descriptions_lose_the_holder_and_long_numbers(self) -> None:
        cases = {
            f"PIX ENVIADO {payloads.HOLDER}": "PIX ENVIADO titular",
            "TRANSF TITULAR FICTICIO EXEM": "TRANSF titular",
            "TRANSF Titular F": "TRANSF titular",
            "PIX TITULAR": "PIX titular",
            "PIX TITULAR SOUZA": "PIX TITULAR SOUZA",
            f"PAGTO {payloads.CPF}": "PAGTO ***",
            f"PAGTO {payloads.CPF_DIGITS}": "PAGTO ***",
            f"PAGTO {payloads.COUNTERPARTY_DOCUMENT}": "PAGTO ***",
            f"TED {payloads.ACCOUNT_NUMBER}": "TED ***",
            f"COMPRA {payloads.CARD_NUMBER}": "COMPRA ***",
            "TED AG 0001 CC 123456-7": "TED AG 0001 CC ***",
            "Loja 24 parcela 1/10 em 12/12/2026": "Loja 24 parcela 1/10 em 12/12/2026",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(self.one_transaction(description=raw).description, expected)

    def test_a_name_cut_after_a_connector_is_still_the_holder(self) -> None:
        redact = records.Redactor(["João da Silva"])
        cases = {
            "PIX JOAO DA": "PIX titular",
            "PIX JOAO D": "PIX titular",
            "PIX JOÃO DOS": "PIX titular",
            "PIX JOAO E": "PIX titular",
            "PIX JOAO DA SILVA": "PIX titular",
            # Com o texto seguindo adiante, é outra pessoa ou uma frase comum.
            "PIX JOAO DA PADARIA": "PIX JOAO DA PADARIA",
            "TAXA DE MANUTENCAO DA CONTA": "TAXA DE MANUTENCAO DA CONTA",
            "COMPRA NA CASA DO PAO DE": "COMPRA NA CASA DO PAO DE",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(redact(raw), expected)

    def test_documents_written_with_spaces_or_other_separators_are_hidden(self) -> None:
        redact = records.Redactor()
        cases = {
            "CPF 123 456 789 01": "CPF ***",
            "CPF 123.456.789 01": "CPF ***",
            "CPF 123-456-789-01": "CPF ***",
            "CPF 123456789 01": "CPF ***",
            "CPF 123  456  789  01": "CPF ***",
            "CNPJ 12  345  678  0001  90": "CNPJ ***",
            "COMPRA 5555.4444.3333.1111": "COMPRA ***",
            "CNPJ 12 345 678 0001 90": "CNPJ ***",
            "CNPJ 12 345 678/0001-90": "CNPJ ***",
            "CNPJ 12.345.678 0001-90": "CNPJ ***",
            "CNPJ 12-345-678-0001-90": "CNPJ ***",
            # O dígito da conta não pode sobrar como se o resto fosse um CPF.
            "TED 12345678901-4": "TED ***",
            "TED 033 12345678-4": "TED ***",
            "TED 554-26817354-3": "TED ***",
            # Datas, valores e parcelas ficam.
            "COMPRA 12/05/2026 R$ 1.234,56": "COMPRA 12/05/2026 R$ 1.234,56",
            "SALDO R$ 123.456.789,01": "SALDO R$ 123.456.789,01",
            "FATURA 2026-12-10 VALOR 100,00": "FATURA 2026-12-10 VALOR 100,00",
            "LOJA 100 PARCELA 02 12 2026": "LOJA 100 PARCELA 02 12 2026",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(redact(raw), expected)

    def test_the_category_loses_the_holder_and_the_document(self) -> None:
        item = self.one_transaction(category=f"Transfer {payloads.HOLDER} {payloads.CPF}")

        self.assertEqual(item.category, "Transfer titular ***")
        self.assertEqual(item.description, "Mercado do Bairro")
        self.assert_clean(item)

    def test_texts_fit_the_columns_and_carry_no_null_byte(self) -> None:
        item = self.one_transaction(description="a\x00" + "b" * 400, category="c" * 300)

        self.assertEqual(len(item.description), 255)
        self.assertNotIn("\x00", item.description)
        self.assertEqual(len(item.category), 100)

    def test_a_transaction_without_the_essentials_is_a_bad_response(self) -> None:
        for extra in ({"id": ""}, {"date": "ontem"}, {"amount": None}, {"type": "OTHER"}):
            with self.subTest(extra=extra), self.assertRaises(pluggy.ProviderBadResponse):
                self.one_transaction(**extra)

    def test_bills_keep_the_total_and_only_the_allowed_details(self) -> None:
        self.fake.bills = {"cartao-1": [payloads.bill()]}

        (bill,) = self.client_.fetch_bills("cartao-1")

        self.assertEqual(
            (bill.due_date, bill.closing_date, bill.total_amount, bill.minimum_payment),
            (date(2026, 12, 10), date(2026, 12, 1), Decimal("512.34"), Decimal("51.23")),
        )
        self.assertTrue(bill.allows_installments)
        self.assertEqual(
            bill.payments,
            [
                {
                    "valueType": "FULL_PAYMENT",
                    "paymentDate": "2026-12-09",
                    "paymentMode": "DEBIT_ACCOUNT",
                    "amount": "512.34",
                    "currencyCode": "BRL",
                }
            ],
        )
        self.assertEqual(
            bill.finance_charges, [{"type": "OTHER", "amount": "3.00", "currencyCode": "BRL"}]
        )
        self.assert_clean(bill)

    def test_a_bill_without_optional_fields_is_accepted(self) -> None:
        self.fake.bills = {
            "cartao-1": [
                {"id": "f", "dueDate": "2026-12-10", "totalAmount": "10", "payments": None}
            ]
        }

        (bill,) = self.client_.fetch_bills("cartao-1")

        self.assertEqual(
            (bill.closing_date, bill.minimum_payment, bill.allows_installments, bill.payments),
            (None, None, None, []),
        )

    def test_the_snapshot_reads_everything_and_bills_only_for_cards(self) -> None:
        self.fake.accounts = [payloads.bank_account(), payloads.credit_account()]
        self.fake.transactions = {"conta-1": [payloads.transaction("t-1")]}
        self.fake.bills = {"cartao-1": [payloads.bill()]}

        snapshot = self.client_.fetch_snapshot(ITEM_ID)

        self.assertEqual([a.provider_id for a in snapshot.accounts], ["conta-1", "cartao-1"])
        self.assertEqual(len(snapshot.transactions["conta-1"]), 1)
        self.assertEqual(snapshot.transactions["cartao-1"], ())
        self.assertEqual(list(snapshot.bills), ["cartao-1"])
        bill_calls = [c for _, p, c in self.fake.calls if p == "/bills"]
        self.assertEqual([c["query"] for c in bill_calls], [{"accountId": "cartao-1"}])

    def assert_clean(self, record: object) -> None:
        text = repr(record)
        for secret in payloads.SENSITIVE:
            self.assertNotIn(secret, text)


class SharedClientTests(SimpleTestCase):
    """A ``apiKey`` vive no processo: um cliente por credencial."""

    def test_the_same_credentials_share_one_client(self) -> None:
        with override_settings(
            PLUGGY_CLIENT_ID="a", PLUGGY_CLIENT_SECRET="b", PLUGGY_SIMULATED=False
        ):
            first = pluggy.get_client()
            self.assertIs(pluggy.get_client(), first)
        with override_settings(
            PLUGGY_CLIENT_ID="a", PLUGGY_CLIENT_SECRET="outro", PLUGGY_SIMULATED=False
        ):
            self.assertIsNot(pluggy.get_client(), first)


class Handler(BaseHTTPRequestHandler):
    """Servidor local no lugar da Pluggy: sem transporte falso no meio."""

    delay = 0.0

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        self._send({"apiKey": "chave-de-api-real"})

    def do_GET(self) -> None:
        time.sleep(self.delay)
        self._send([payloads.bank_account()])

    def _send(self, body: Any) -> None:
        data = json.dumps(body).encode()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass  # o cliente desistiu (teste de tempo limite)

    def log_message(self, *args: object) -> None:
        pass


@contextmanager
def local_server(delay: float = 0.0, handler: type[Handler] = Handler) -> Iterator[str]:
    handler = type("Delayed", (handler,), {"delay": delay})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


class PagedHandler(Handler):
    """Duas páginas de extrato; ``next`` da primeira é o do teste."""

    following = ""
    queries: list[dict[str, list[str]]]

    def do_GET(self) -> None:
        parts = urlsplit(self.path)
        if parts.path != "/v2/transactions":
            self._send([payloads.bank_account()])
            return
        query = parse_qs(parts.query)
        self.queries.append(query)
        first = "after" not in query
        following = self.following.format(host=self.headers["Host"]) if first else None
        identifier = "a" if first else "b"
        self._send({"results": [payloads.transaction(identifier)], "next": following})


class LocalPaginationTests(SimpleTestCase):
    """O ``next`` nunca troca a conta: conferido no que o servidor recebe."""

    def read(self, following: str) -> tuple[list[str], list[dict[str, list[str]]]]:
        queries: list[dict[str, list[str]]] = []
        handler = type("Paged", (PagedHandler,), {"following": following, "queries": queries})
        with local_server(handler=handler) as url:
            client = pluggy.PluggyClient(CLIENT_ID, CLIENT_SECRET, base_url=url)
            try:
                found = client.fetch_transactions("conta-1", records.Redactor())
            finally:
                self.queries = queries
        return [item.provider_id for item in found], queries

    def test_a_next_of_another_account_is_refused_before_being_requested(self) -> None:
        for following in (
            "/v2/transactions?accountId=outra-conta&after=9",
            "http://{host}/v2/transactions?accountId=outra-conta&after=9",
            "?after=9&accountId=outra-conta",
            "/v2/transactions?accountId=conta-1&accountId=outra-conta&after=9",
        ):
            with self.subTest(following=following):
                with self.assertRaises(pluggy.ProviderBadResponse):
                    self.read(following)

                self.assertEqual(self.queries, [{"accountId": ["conta-1"]}])

    def test_a_next_of_the_same_account_keeps_paging(self) -> None:
        for following in (
            "/v2/transactions?accountId=conta-1&after=9",
            "http://{host}/v2/transactions?accountId=conta-1&after=9",
            "?after=9",
        ):
            with self.subTest(following=following):
                ids, queries = self.read(following)

                self.assertEqual(ids, ["a", "b"])
                self.assertEqual(queries[-1], {"accountId": ["conta-1"], "after": ["9"]})


class Records(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


class LocalServerTests(SimpleTestCase):
    def capture_everything(self) -> Records:
        records = Records()
        for name in ("", "urllib3", "urllib3.connectionpool"):
            logger = logging.getLogger(name)
            previous = logger.level
            logger.setLevel(logging.DEBUG)
            self.addCleanup(logger.setLevel, previous)
        logging.getLogger().addHandler(records)
        self.addCleanup(logging.getLogger().removeHandler, records)
        return records

    def test_debug_logs_have_no_item_id_key_or_secret(self) -> None:
        captured = self.capture_everything()
        with local_server() as url:
            client = pluggy.PluggyClient(CLIENT_ID, CLIENT_SECRET, base_url=url)
            client.fetch_accounts(ITEM_ID)

        logged = "\n".join(captured.messages)
        for secret in (ITEM_ID, CLIENT_SECRET, "chave-de-api-real", "itemId", CLIENT_ID):
            self.assertNotIn(secret, logged)

    def test_the_read_timeout_is_enforced(self) -> None:
        with local_server(delay=1.0) as url:
            client = pluggy.PluggyClient(
                CLIENT_ID, CLIENT_SECRET, base_url=url, timeout=(1, 0.1), sleep=lambda _: None
            )
            with self.assertRaises(pluggy.ProviderTimeout):
                client.fetch_accounts(ITEM_ID)
