"""Registros do espelho criados direto no banco, para os testes de leitura."""

from datetime import date
from decimal import Decimal
from itertools import count
from typing import Any

from accounts.models import User
from finances.models import FinanceAccount, FinanceBill, FinanceSyncState, FinanceTransaction

_ids = count(1)


def next_id(prefix: str) -> str:
    return f"{prefix}-{next(_ids)}"


def account(owner: User, **extra: Any) -> FinanceAccount:
    values: dict[str, Any] = {
        "provider_id": next_id("conta"),
        "account_type": FinanceAccount.AccountType.BANK,
        "subtype": "CHECKING_ACCOUNT",
        "name": "Conta corrente",
        "number_last4": "4321",
        "balance": Decimal("100.00"),
        "currency": "BRL",
    }
    return FinanceAccount.objects.create(owner=owner, **{**values, **extra})


def card(owner: User, **extra: Any) -> FinanceAccount:
    values: dict[str, Any] = {
        "account_type": FinanceAccount.AccountType.CREDIT,
        "subtype": "CREDIT_CARD",
        "name": "Cartão principal",
        "number_last4": "1111",
        "balance": Decimal("900.00"),
        "credit_brand": "MASTERCARD",
        "credit_level": "BLACK",
        "credit_limit": Decimal("5000.00"),
        "available_credit_limit": Decimal("4100.00"),
        "minimum_payment": Decimal("90.00"),
        "balance_due_date": date(2027, 1, 10),
    }
    return account(owner, **{**values, **extra})


def bill(card_account: FinanceAccount, **extra: Any) -> FinanceBill:
    values: dict[str, Any] = {
        "provider_id": next_id("fatura"),
        "due_date": date(2026, 12, 10),
        "closing_date": date(2026, 12, 1),
        "total_amount": Decimal("500.00"),
        "minimum_payment": Decimal("50.00"),
        "allows_installments": False,
        "payments": [],
        "finance_charges": [],
    }
    return FinanceBill.objects.create(
        owner=card_account.owner, account=card_account, **{**values, **extra}
    )


def transaction(account_: FinanceAccount, **extra: Any) -> FinanceTransaction:
    values: dict[str, Any] = {
        "provider_id": next_id("lancamento"),
        "description": "Lançamento",
        "amount": Decimal("10.00"),
        "transaction_type": FinanceTransaction.TransactionType.DEBIT,
        "status": FinanceTransaction.Status.POSTED,
        "date": date(2026, 12, 15),
    }
    return FinanceTransaction.objects.create(
        owner=account_.owner, account=account_, **{**values, **extra}
    )


def sync_state(owner: User, **extra: Any) -> FinanceSyncState:
    return FinanceSyncState.objects.create(owner=owner, **extra)
