"""Sincronização do espelho (RF24.4): tudo ou nada, repetível sem duplicar.

Lê tudo do provedor antes de gravar. Uma falha deixa o espelho como estava e anota o
código dela no estado; o que saiu da janela do provedor continua guardado. Toda
gravação passa pela trava da seção: desativá-la apaga os dados, e uma sincronização em
curso não os recria.
"""

import logging
import uuid
from dataclasses import asdict
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.db import models
from django.utils import timezone

from accounts.models import User
from finances import services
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
from sections import registry
from sections.services import SectionInactive, section_write

logger = logging.getLogger("finances")

#: Uma execução por vez; a trava vence sozinha se o processo morrer no meio.
LOCK_SECONDS = 10 * 60
#: Código gravado quando a falha é do SIGP, e não do provedor.
INTERNAL_ERROR = "internal_error"
#: Cartão sem lançamentos com limite até este valor é marcado como inativo.
IDLE_CARD_LIMIT = 1
BLOCKED_STATUSES = frozenset({"BLOCKED", "CANCELLED"})


def lock_key(owner: User) -> str:
    """Chave da trava de execução no cache do banco."""
    return f"finances:sync:running:{owner.pk}"


def sync_finances(owner: User, client: pluggy.PluggyClient | None = None) -> FinanceSyncState:
    """Atualiza o espelho de ``owner`` com o que o provedor tem.

    Raises:
        NotFinancesOwner: não é o dono das Finanças.
        FinancesNotConfigured: faltam as credenciais; o provedor não é chamado.
        SyncInProgress: outra execução em andamento.
        SectionInactive: a seção não está ativa.
        ProviderError: falha do provedor; o espelho não muda.
        SyncFailed: falha interna; o espelho não muda.

    """
    if not registry.is_section_owner(owner):
        raise NotFinancesOwner
    if not services.is_configured():
        raise FinancesNotConfigured
    token = uuid.uuid4().hex
    if not cache.add(lock_key(owner), token, LOCK_SECONDS):
        raise SyncInProgress
    try:
        return _run(owner, client or pluggy.get_client())
    finally:
        if cache.get(lock_key(owner)) == token:
            cache.delete(lock_key(owner))


def _run(owner: User, client: pluggy.PluggyClient) -> FinanceSyncState:
    # Antes de chamar o provedor: recusa a seção desativada e deixa a tentativa visível.
    _record(owner, status=FinanceSyncState.Status.RUNNING, last_attempt_at=timezone.now())
    try:
        snapshot = client.fetch_snapshot(settings.PLUGGY_ITEM_ID)
        state = _save(owner, snapshot)
    except SectionInactive:
        raise
    except pluggy.ProviderError as error:
        _fail(owner, error.code)
        raise
    except Exception as error:
        _fail(owner, INTERNAL_ERROR)
        raise SyncFailed(type(error).__name__) from None
    _log(logging.INFO, owner, state)
    return state


def _record(owner: User, **fields: Any) -> FinanceSyncState:
    with section_write(owner, services.SECTION_KEY):
        state, _ = FinanceSyncState.objects.update_or_create(owner=owner, defaults=fields)
    return state


def _fail(owner: User, code: str) -> None:
    """Anota a falha sem tocar nas datas e contagens do último sucesso."""
    try:
        state = _record(owner, status=FinanceSyncState.Status.ERROR, error_code=code)
    except SectionInactive:
        return
    logger.warning(
        "finances.sync user=%s status=%s code=%s accounts=0 bills=0 transactions=0 "
        "investments=0 loans=0",
        owner.pk,
        state.status,
        code,
    )


def _log(level: int, owner: User, state: FinanceSyncState) -> None:
    logger.log(
        level,
        "finances.sync user=%s status=%s accounts=%s bills=%s transactions=%s "
        "investments=%s loans=%s",
        owner.pk,
        state.status,
        state.accounts_count,
        state.bills_count,
        state.transactions_count,
        state.investments_count,
        state.loans_count,
    )


def _save(owner: User, snapshot: pluggy.Snapshot) -> FinanceSyncState:
    """Grava o que foi lido e o estado de sucesso numa só transação."""
    with section_write(owner, services.SECTION_KEY):
        for data in snapshot.accounts:
            account = _save_account(
                owner, data, used=bool(snapshot.transactions.get(data.provider_id))
            )
            bills = _save_bills(owner, account, snapshot.bills.get(data.provider_id, ()))
            _save_transactions(
                owner, account, bills, snapshot.transactions.get(data.provider_id, ())
            )
        _save_positions(owner, FinanceInvestment, snapshot.investments)
        _save_positions(owner, FinanceLoan, snapshot.loans)
        state, _ = FinanceSyncState.objects.update_or_create(
            owner=owner,
            defaults={
                "status": FinanceSyncState.Status.OK,
                "error_code": "",
                "last_success_at": timezone.now(),
                "accounts_count": FinanceAccount.objects.for_user(owner).count(),
                "bills_count": FinanceBill.objects.for_user(owner).count(),
                "transactions_count": FinanceTransaction.objects.for_user(owner).count(),
                "investments_count": FinanceInvestment.objects.for_user(owner).count(),
                "loans_count": FinanceLoan.objects.for_user(owner).count(),
            },
        )
        return state


def _save_positions(
    owner: User,
    model: type[models.Model],
    items: tuple[pluggy.InvestmentData, ...] | tuple[pluggy.LoanData, ...],
) -> None:
    """Grava posições ou contratos; os campos são os do registro higienizado."""
    for data in items:
        values = asdict(data)
        model._default_manager.update_or_create(
            owner=owner, provider_id=values.pop("provider_id"), defaults=values
        )


def _is_active(data: pluggy.AccountData, *, used: bool) -> bool:
    """Inativo: cartão bloqueado ou cancelado, ou sem lançamentos e com limite mínimo."""
    if data.account_type != FinanceAccount.AccountType.CREDIT:
        return True
    if data.status in BLOCKED_STATUSES:
        return False
    idle = data.credit_limit is not None and data.credit_limit <= IDLE_CARD_LIMIT
    return used or not idle


def _save_account(owner: User, data: pluggy.AccountData, *, used: bool) -> FinanceAccount:
    fields = (
        "account_type",
        "subtype",
        "name",
        "number_last4",
        "balance",
        "currency",
        "credit_brand",
        "credit_level",
        "credit_limit",
        "available_credit_limit",
        "minimum_payment",
        "balance_due_date",
    )
    account, _ = FinanceAccount.objects.update_or_create(
        owner=owner,
        provider_id=data.provider_id,
        defaults={name: getattr(data, name) for name in fields}
        | {"is_active": _is_active(data, used=used)},
    )
    return account


def _save_bills(
    owner: User, account: FinanceAccount, items: tuple[pluggy.BillData, ...]
) -> dict[str, FinanceBill]:
    """Grava as faturas e devolve todas as da conta, inclusive as já guardadas.

    Raises:
        ProviderBadResponse: o provedor repetiu numa conta o id da fatura de outra. A
            fatura não muda de cartão; a transação em curso é desfeita.

    """
    fields = (
        "due_date",
        "closing_date",
        "total_amount",
        "minimum_payment",
        "allows_installments",
        "payments",
        "finance_charges",
    )
    for data in items:
        values = {name: getattr(data, name) for name in fields}
        # A conta só entra na criação.
        bill, _ = FinanceBill.objects.update_or_create(
            owner=owner,
            provider_id=data.provider_id,
            defaults=values,
            create_defaults=values | {"account": account},
        )
        if bill.account_id != account.pk:
            raise pluggy.ProviderBadResponse
    stored = FinanceBill.objects.for_user(owner).filter(account=account)
    return {bill.provider_id: bill for bill in stored}


def _save_transactions(
    owner: User,
    account: FinanceAccount,
    bills: dict[str, FinanceBill],
    items: tuple[pluggy.TransactionData, ...],
) -> None:
    fields = (
        "description",
        "amount",
        "transaction_type",
        "status",
        "date",
        "category",
        "payment_method",
        "installment_number",
        "total_installments",
        "purchase_date",
        "card_last4",
        "bill_forecast_date",
    )
    for data in items:
        bill = bills.get(data.bill_id)
        FinanceTransaction.objects.update_or_create(
            owner=owner,
            provider_id=data.provider_id,
            defaults={name: getattr(data, name) for name in fields}
            # Só a fatura do mesmo cartão (``bills`` já vem filtrado; a regra fica à vista).
            | {
                "account": account,
                "bill": bill if bill and bill.account_id == account.pk else None,
            },
        )
