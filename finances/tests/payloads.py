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


#: Identificadores de posição e de contrato que o SIGP não guarda (CA-24.23).
ASSET_CODE = "CODIGO-SECRETO-A1"
ISIN = "BRSEGREDOXX9"
ASSET_NUMBER = "NUM-SECRETO-77"
CONTRACT_NUMBER = "CTR-SECRETO-001"
IPOC_CODE = "IPOC-SECRETO-002"
CONSIGNEE_CNPJ = "44.555.666/0001-72"
WARRANTY = "GARANTIA_SECRETA"
FEE_NAME = "Tarifa secreta"

IDENTIFIERS = (
    HOLDER,
    "Titular Fictício",
    COUNTERPARTY_DOCUMENT,
    ASSET_CODE,
    ISIN,
    ASSET_NUMBER,
    CONTRACT_NUMBER,
    IPOC_CODE,
    CONSIGNEE_CNPJ,
    WARRANTY,
    FEE_NAME,
)


def investment(identifier: str = "inv-1", **extra: Any) -> dict[str, Any]:
    """Os números do CA-24.18, com tudo o que o SIGP precisa descartar."""
    return {
        "id": identifier,
        "itemId": "item-de-teste-0000",
        "name": "CDB DI",
        "type": "FIXED_INCOME",
        "subtype": "CDB",
        "status": "ACTIVE",
        "currencyCode": "BRL",
        "amountOriginal": 2000,
        "amount": 2102.80,
        "taxes": 23.13,
        "taxes2": 0,
        "balance": 2079.67,
        "amountWithdrawal": 2079.67,
        "amountProfit": None,
        "quantity": 200000,
        "value": 0.010514,
        "issuer": "Banco Exemplo",
        "rate": 103,
        "rateType": "CDI",
        "ratePeriodicity": "DAILY",
        "fixedAnnualRate": None,
        "annualRate": None,
        "date": "2026-12-23T15:00:00.000Z",
        "issueDate": "2025-06-10T00:00:00.000Z",
        "purchaseDate": "2025-06-10T00:00:00.000Z",
        "dueDate": "2030-06-10T00:00:00.000Z",
        "gracePeriodDate": None,
        "owner": HOLDER,
        "issuerCNPJ": COUNTERPARTY_DOCUMENT,
        "code": ASSET_CODE,
        "isin": ISIN,
        "number": ASSET_NUMBER,
        "metadata": {"proposalNumber": CONTRACT_NUMBER},
        "institution": {"name": HOLDER, "number": ACCOUNT_NUMBER},
        **extra,
    }


def loan(identifier: str = "emp-1", **extra: Any) -> dict[str, Any]:
    return {
        "id": identifier,
        "itemId": "item-de-teste-0000",
        "kind": "LOAN",
        "type": "CREDITO_PESSOAL_SEM_CONSIGNACAO",
        "productName": "Crédito pessoal",
        "contractNumber": CONTRACT_NUMBER,
        "ipocCode": IPOC_CODE,
        "cnpjConsignee": CONSIGNEE_CNPJ,
        "currencyCode": "BRL",
        "contractAmount": 5000,
        "contractDate": "2026-03-02T00:00:00.000Z",
        "dueDate": "2028-03-10T00:00:00.000Z",
        "firstInstallmentDueDate": "2026-04-10T00:00:00.000Z",
        "settlementDate": None,
        "installmentPeriodicity": "MONTHLY",
        "CET": 0.284,
        "interestRates": [
            {
                "taxType": "EFFECTIVE",
                "interestRateType": "COMPOUND",
                "taxPeriodicity": "YEARLY",
                "preFixedRate": 0.2517,
                "postFixedRate": 0,
                "additionalInfo": FEE_NAME,
            }
        ],
        "installments": {
            "typeNumberOfInstallments": "MONTH",
            "totalNumberOfInstallments": 24,
            "typeContractRemaining": "MONTH",
            "contractRemainingNumber": 15,
            "paidInstallments": 9,
            "dueInstallments": 14,
            "pastDueInstallments": 1,
            "balloonPayments": [],
        },
        "payments": {
            "contractOutstandingBalance": 3200.5,
            "releases": [{"installmentId": FEE_NAME, "paidAmount": 250}],
        },
        "contractedFees": [{"name": FEE_NAME, "amount": 10}],
        "contractedFinanceCharges": [{"type": WARRANTY, "additionalInfo": FEE_NAME}],
        "warranties": [{"type": WARRANTY, "amount": 1}],
        **extra,
    }
