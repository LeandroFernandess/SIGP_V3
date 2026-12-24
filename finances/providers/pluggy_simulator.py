"""Pluggy de mentira, para testes e E2E (``PLUGGY_SIMULATED=true``).

Faz o papel da API: o adaptador é o de verdade, com autenticação, cursor e higienização.
Os dados são inventados e seguem o que o RF24 precisa mostrar; as datas são relativas a
hoje, para haver parcelas futuras. Os payloads trazem CPF, titular, número completo e
pagador e recebedor falsos, para provar que nada disso sai do adaptador.
"""

import calendar
import json
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any
from urllib.parse import parse_qsl, urlsplit

import requests
from django.utils import timezone

HOLDER = "Titular Fictício"
CPF = "000.000.000-00"
ACCOUNT_NUMBER = "12345678901-4"
CARD_NUMBER = "5555444433331111"
PAYER = "Pagador Inventado"
RECEIVER = "Recebedor Inventado"
DOCUMENT = "11.222.333/0001-81"
#: O que não pode aparecer em nada do SIGP.
SENSITIVE = (CPF, HOLDER, "12345678901", CARD_NUMBER, PAYER, RECEIVER, DOCUMENT)

CHECKING = "sim-conta-corrente"
SAVINGS = "sim-poupanca"
MAIN_CARD = "sim-cartao-principal"
SPARE_CARD = "sim-cartao-reserva"
FINALS = ("1111", "2222", "3333", "4444")
#: Pequena, para o cursor passar por várias páginas.
PAGE_SIZE = 10
#: Faturas fechadas do cartão principal, da mais antiga para a mais nova.
CLOSED_BILLS = 3


class SimulatedPluggy:
    """Responde como ``https://api.pluggy.ai``."""

    api_key = "chave-simulada"

    def __init__(self, today: Callable[[], date] = timezone.localdate) -> None:
        """``today`` fixa a data nos testes."""
        self._today = today

    def request(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        """Responde com a mesma assinatura de ``requests.request``."""
        parts = urlsplit(url)
        params = dict(parse_qsl(parts.query)) | (kwargs.get("params") or {})
        if method == "POST" and parts.path == "/auth":
            return _answer(200, {"apiKey": self.api_key})
        if (kwargs.get("headers") or {}).get("X-API-KEY") != self.api_key:
            return _answer(401, {"message": "chave ausente"})
        if parts.path == "/accounts":
            return _answer(200, self._accounts())
        if parts.path == "/v2/transactions":
            rows = self._transactions(params.get("accountId", ""))
            start = int(params.get("cursor", 0))
            end = start + PAGE_SIZE
            following = str(end) if end < len(rows) else None
            return _answer(200, {"results": rows[start:end], "next": following})
        if parts.path == "/bills":
            return _answer(200, {"results": self._bills(params.get("accountId", ""))})
        return _answer(404, {"message": "rota desconhecida"})

    def _month(self, offset: int, day: int) -> date:
        """O dia ``day`` do mês a ``offset`` meses do atual."""
        today = self._today()
        year, month = divmod(today.year * 12 + today.month - 1 + offset, 12)
        return date(year, month + 1, min(day, calendar.monthrange(year, month + 1)[1]))

    def _accounts(self) -> list[dict[str, Any]]:
        def account(identifier: str, **extra: Any) -> dict[str, Any]:
            return {
                "id": identifier,
                "currencyCode": "BRL",
                "owner": HOLDER,
                "taxNumber": CPF,
                **extra,
            }

        def bank(identifier: str, subtype: str, name: str, balance: float) -> dict[str, Any]:
            return account(
                identifier,
                type="BANK",
                subtype=subtype,
                name=name,
                number=ACCOUNT_NUMBER,
                balance=balance,
                bankData={"transferNumber": f"033/0001/{ACCOUNT_NUMBER}"},
                creditData=None,
            )

        def card(
            identifier: str, name: str, number: str, balance: float, **credit: Any
        ) -> dict[str, Any]:
            return account(
                identifier,
                type="CREDIT",
                subtype="CREDIT_CARD",
                name=name,
                number=number,
                balance=balance,
                bankData=None,
                creditData={
                    "brand": "MASTERCARD",
                    "status": "ACTIVE",
                    "disaggregatedCreditLimits": [{"identificationNumber": CARD_NUMBER}],
                    "additionalCards": [{"number": CARD_NUMBER, "holderName": HOLDER}],
                    **credit,
                },
            )

        return [
            bank(CHECKING, "CHECKING_ACCOUNT", "Conta corrente", 3456.78),
            bank(SAVINGS, "SAVINGS_ACCOUNT", "Poupança", 1200.0),
            card(
                MAIN_CARD,
                "Cartão principal",
                FINALS[0],
                2815.4,
                level="BLACK",
                creditLimit=8000.0,
                availableCreditLimit=5184.6,
                minimumPayment=422.31,
                balanceDueDate=self._month(1, 10).isoformat(),
            ),
            card(
                SPARE_CARD,
                "Cartão reserva",
                "9999",
                0,
                level="GOLD",
                creditLimit=0.01,
                availableCreditLimit=0.01,
                minimumPayment=0,
                balanceDueDate=None,
            ),
        ]

    def _transactions(self, account: str) -> list[dict[str, Any]]:
        if account == CHECKING:
            return self._checking()
        if account == SAVINGS:
            return [
                _row(
                    f"sim-poup-{i}", "Rendimento da poupança", 6.2 + i, self._month(-i, 1), "CREDIT"
                )
                for i in range(3)
            ]
        if account == MAIN_CARD:
            return self._card()
        return []

    def _checking(self) -> list[dict[str, Any]]:
        today = self._today()
        rows = [
            _row(
                "sim-cc-salario",
                "Crédito de salário",
                7500.0,
                today - timedelta(days=4),
                "CREDIT",
                method="TED",
            ),
            _row(
                "sim-cc-pix-proprio",
                f"PIX ENVIADO {HOLDER.upper()} {ACCOUNT_NUMBER}",
                -250.0,
                today - timedelta(days=2),
                "DEBIT",
                method="PIX",
            ),
        ]
        rows += [
            _row(
                f"sim-cc-{i}",
                f"Pagamento de conta {i:02d}",
                -(40.0 + i),
                today - timedelta(days=3 * i + 5),
                "DEBIT",
                method="BOLETO",
            )
            for i in range(24)
        ]
        return rows

    def _card(self) -> list[dict[str, Any]]:
        today = self._today()
        rows: list[dict[str, Any]] = []
        for index, offset in enumerate(range(-CLOSED_BILLS, 0)):
            bill = f"sim-fatura-{index}"
            when = self._month(offset, 5)
            rows += [
                _card_row(f"sim-m{index}", "Mercado do Bairro", 312.45, when, FINALS[0], bill),
                _card_row(f"sim-p{index}", "Posto Avenida", 180.0, when, FINALS[1], bill),
                _card_row(f"sim-a{index}", "Assinatura de música", 21.9, when, FINALS[2], bill),
                _card_row(f"sim-pg{index}", "Pagamento recebido", -900.0, when, FINALS[0], bill),
            ]
        # Compra em 10 vezes: três já faturadas, a quarta na fatura aberta, o resto adiante.
        bought = self._month(-CLOSED_BILLS, 3)
        for number in range(1, 11):
            offset = number - 1 - CLOSED_BILLS
            billed = number <= CLOSED_BILLS
            when = self._month(offset, 5) if number != CLOSED_BILLS + 1 else today
            rows.append(
                _card_row(
                    f"sim-eletro-{number}",
                    "Loja de Eletrônicos",
                    129.9,
                    when,
                    FINALS[1],
                    f"sim-fatura-{number - 1}" if billed else "",
                    status="POSTED" if billed else "PENDING",
                    installment=(number, 10, bought),
                )
            )
        # Compra em 4 vezes, a primeira na última fatura fechada.
        bought = self._month(-1, 2)
        for number in range(1, 5):
            billed = number == 1
            when = self._month(number - 2, 6) if number != 2 else today
            rows.append(
                _card_row(
                    f"sim-curso-{number}",
                    "Curso de Idiomas",
                    89.0,
                    when,
                    FINALS[3],
                    f"sim-fatura-{CLOSED_BILLS - 1}" if billed else "",
                    status="POSTED" if billed else "PENDING",
                    installment=(number, 4, bought),
                )
            )
        rows += [
            _card_row(
                "sim-pend-1", "Padaria Central", 34.5, today, FINALS[0], "", status="PENDING"
            ),
            _card_row("sim-pend-2", "Farmácia", 78.2, today, FINALS[3], "", status="PENDING"),
        ]
        return rows

    def _bills(self, account: str) -> list[dict[str, Any]]:
        if account != MAIN_CARD:
            return []
        totals = (1043.19, 1120.55, 1248.73)
        return [
            {
                "id": f"sim-fatura-{index}",
                "dueDate": f"{self._month(offset + 1, 10).isoformat()}T00:00:00.000Z",
                "billClosingDate": f"{self._month(offset + 1, 1).isoformat()}T00:00:00.000Z",
                "totalAmount": totals[index],
                "minimumPaymentAmount": round(totals[index] * 0.15, 2),
                "allowsInstallments": True,
                "payments": [
                    {
                        "id": f"sim-pagamento-{index}",
                        "valueType": "FULL_PAYMENT",
                        "paymentDate": f"{self._month(offset + 1, 9).isoformat()}T00:00:00.000Z",
                        "paymentMode": "DEBIT_ACCOUNT",
                        "amount": totals[index],
                        "currencyCode": "BRL",
                    }
                ],
                "financeCharges": [
                    {
                        "id": f"sim-encargo-{index}",
                        "type": "OTHER",
                        "amount": 0,
                        "currencyCode": "BRL",
                        "additionalInfo": f"contrato de {HOLDER}",
                    }
                ],
            }
            for index, offset in enumerate(range(-CLOSED_BILLS, 0))
        ]


def _row(
    identifier: str,
    description: str,
    amount: float,
    when: date,
    transaction_type: str,
    *,
    status: str = "POSTED",
    method: str = "",
) -> dict[str, Any]:
    party = {
        "accountNumber": ACCOUNT_NUMBER,
        "routingNumber": "033",
        "documentNumber": {"type": "CNPJ", "value": DOCUMENT},
    }
    return {
        "id": identifier,
        "description": description,
        "amount": amount,
        "currencyCode": "BRL",
        # Meio-dia em UTC cai no mesmo dia em São Paulo.
        "date": f"{when.isoformat()}T12:00:00.000Z",
        "category": "Transfers" if method else "Shopping",
        "status": status,
        "type": transaction_type,
        "paymentData": {
            "paymentMethod": method,
            "payer": {**party, "name": PAYER},
            "receiver": {**party, "name": RECEIVER},
        }
        if method
        else None,
        "creditCardMetadata": None,
    }


def _card_row(
    identifier: str,
    description: str,
    amount: float,
    when: date,
    final: str,
    bill: str,
    *,
    status: str = "POSTED",
    installment: tuple[int, int, date] | None = None,
) -> dict[str, Any]:
    # No cartão, compra é DEBIT positivo e pagamento é CREDIT negativo.
    row = _row(
        identifier, description, amount, when, "DEBIT" if amount > 0 else "CREDIT", status=status
    )
    metadata: dict[str, Any] = {
        "cardNumber": final,
        "billForecastDate": f"{when.year:04d}-{when.month:02d}",
    }
    if bill:
        metadata["billId"] = bill
    if installment:
        number, total, bought = installment
        metadata |= {
            "installmentNumber": number,
            "totalInstallments": total,
            "purchaseDate": f"{bought.isoformat()}T12:00:00.000Z",
        }
    return row | {"creditCardMetadata": metadata}


def _answer(status: int, body: Any) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body, ensure_ascii=False).encode()
    response.headers["content-type"] = "application/json"
    response.encoding = "utf-8"
    return response
