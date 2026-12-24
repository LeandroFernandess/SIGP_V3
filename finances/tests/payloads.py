"""Payloads crus no formato da Pluggy, inventados, com o que o SIGP precisa descartar."""

from typing import Any

#: Valores que nunca podem sair do adaptador (CA-24.13).
CPF = "000.000.000-00"
CPF_DIGITS = "00000000000"
HOLDER = "Titular Fictício Exemplo"
ACCOUNT_NUMBER = "12345678901-4"
CARD_NUMBER = "5555 4444 3333 1111"
COUNTERPARTY = "Recebedor Inventado Ltda"
COUNTERPARTY_DOCUMENT = "11.222.333/0001-81"
PAYER_ACCOUNT = "998877665"
DEVICE = "dispositivo-xyz-123456"

SENSITIVE = (
    CPF,
    CPF_DIGITS,
    HOLDER,
    "Titular Fictício",
    "12345678901",
    "5555444433331111",
    CARD_NUMBER,
    COUNTERPARTY,
    COUNTERPARTY_DOCUMENT,
    PAYER_ACCOUNT,
    DEVICE,
)


def bank_account(identifier: str = "conta-1", **extra: Any) -> dict[str, Any]:
    return {
        "id": identifier,
        "type": "BANK",
        "subtype": "CHECKING_ACCOUNT",
        "name": "Conta corrente",
        "number": ACCOUNT_NUMBER,
        "balance": 1234.56,
        "currencyCode": "BRL",
        "taxNumber": CPF,
        "owner": HOLDER,
        "bankData": {"transferNumber": f"033/0001/{ACCOUNT_NUMBER}"},
        "creditData": None,
        **extra,
    }


def credit_account(
    identifier: str = "cartao-1", *, credit: dict[str, Any] | None = None, **extra: Any
) -> dict[str, Any]:
    return {
        "id": identifier,
        "type": "CREDIT",
        "subtype": "CREDIT_CARD",
        "name": "Cartão principal",
        "number": "1111",
        "balance": 900.5,
        "currencyCode": "BRL",
        "taxNumber": CPF,
        "owner": HOLDER,
        "bankData": None,
        "creditData": {
            "level": "BLACK",
            "brand": "MASTERCARD",
            "balanceDueDate": "2027-01-10",
            "availableCreditLimit": 4100.25,
            "creditLimit": 5000,
            "minimumPayment": 90,
            "status": "ACTIVE",
            "disaggregatedCreditLimits": [{"identificationNumber": CARD_NUMBER}],
            "additionalCards": [{"number": CARD_NUMBER, "holderName": HOLDER}],
            **(credit or {}),
        },
        **extra,
    }


def transaction(identifier: str, **extra: Any) -> dict[str, Any]:
    return {
        "id": identifier,
        "description": "Mercado do Bairro",
        "descriptionRaw": f"Mercado {CPF}",
        "currencyCode": "BRL",
        "amount": 57.9,
        "amountInAccountCurrency": None,
        "date": "2026-12-15T15:30:00.000Z",
        "category": "Groceries",
        "status": "POSTED",
        "type": "DEBIT",
        "paymentData": None,
        "creditCardMetadata": None,
        **extra,
    }


def payment_data(method: str = "PIX") -> dict[str, Any]:
    party = {
        "name": COUNTERPARTY,
        "accountNumber": PAYER_ACCOUNT,
        "routingNumber": "033",
        "documentNumber": {"type": "CNPJ", "value": COUNTERPARTY_DOCUMENT},
    }
    return {
        "paymentMethod": method,
        "payer": {**party, "name": HOLDER, "documentNumber": {"type": "CPF", "value": CPF}},
        "receiver": party,
        "receiverReferenceId": DEVICE,
    }


def card_metadata(**extra: Any) -> dict[str, Any]:
    return {
        "cardNumber": "2222",
        "billId": "fatura-1",
        "purchaseDate": "2026-10-03T02:30:00.000Z",
        "installmentNumber": 2,
        "totalInstallments": 5,
        "billForecastDate": "2027-01",
        "payeeMCC": 5411,
        **extra,
    }


def bill(identifier: str = "fatura-1", **extra: Any) -> dict[str, Any]:
    return {
        "id": identifier,
        "dueDate": "2026-12-10T00:00:00.000Z",
        "billClosingDate": "2026-12-01T00:00:00.000Z",
        "totalAmount": 512.34,
        "minimumPaymentAmount": 51.23,
        "allowsInstallments": True,
        "payments": [
            {
                "id": "pagamento-1",
                "valueType": "FULL_PAYMENT",
                "paymentDate": "2026-12-09T00:00:00.000Z",
                "paymentMode": "DEBIT_ACCOUNT",
                "amount": 512.34,
                "currencyCode": "BRL",
                "payerName": HOLDER,
            }
        ],
        "financeCharges": [
            {
                "id": "encargo-1",
                "type": "OTHER",
                "amount": 3,
                "currencyCode": "BRL",
                "additionalInfo": f"ref {CPF}",
            }
        ],
        "createdAt": "2026-12-02T00:00:00.000Z",
        **extra,
    }
