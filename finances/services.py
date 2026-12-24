"""Regras das Finanças (RF24): configuração, o que a tela calcula e a carência.

Tudo lê do espelho, sempre filtrado pelo dono; nada aqui chama o provedor.
"""

import math
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.db.models import Count, Exists, OuterRef, Q, QuerySet, Sum
from django.utils import timezone

from accounts.models import User
from finances.models import FinanceAccount, FinanceBill, FinanceSyncState, FinanceTransaction
from finances.providers.errors import MESSAGES

SECTION_KEY = "finances"
ZERO = Decimal("0.00")

#: Carência do botão Atualizar, por usuário.
SYNC_COOLDOWN_SECONDS = 5 * 60
#: Um ``RUNNING`` mais velho que isto é de um processo que morreu.
STALE_RUN = timedelta(minutes=10)
INTERRUPTED = "sync_interrupted"
ERROR_MESSAGES = MESSAGES | {
    "internal_error": "Não foi possível atualizar por um erro interno. Nada foi apagado.",
    INTERRUPTED: "A última atualização foi interrompida. Tente atualizar de novo.",
}

OPEN_BILL_NOTE = (
    "Estimativa: soma dos lançamentos pendentes ainda sem fatura, inclusive parcelas futuras "
    "já informadas pelo banco. O app do banco é a fonte oficial."
)
IDLE_CARD_NOTE = "Cartão sem transações e com limite mínimo — pode estar inativo."
BLOCKED_CARD_NOTE = "Cartão bloqueado ou cancelado no banco."
SUBTYPE_LABELS = {
    "CHECKING_ACCOUNT": "Conta corrente",
    "SAVINGS_ACCOUNT": "Poupança",
    "CREDIT_CARD": "Cartão de crédito",
}


def is_configured() -> bool:
    """Se há credenciais do Passport, ou o simulador de testes está ligado."""
    return bool(settings.PLUGGY_SIMULATED) or all(
        (settings.PLUGGY_CLIENT_ID, settings.PLUGGY_CLIENT_SECRET, settings.PLUGGY_ITEM_ID)
    )


@dataclass(frozen=True)
class AccountOverview:
    """Uma conta com o que a tela calcula sobre ela."""

    id: int
    account_type: str
    account_type_label: str
    subtype: str
    subtype_label: str
    name: str
    number_last4: str
    balance: Decimal
    currency: str
    credit_brand: str
    credit_level: str
    credit_limit: Decimal | None
    used_credit_limit: Decimal | None
    available_credit_limit: Decimal | None
    minimum_payment: Decimal | None
    balance_due_date: date | None
    is_active: bool
    inactive_note: str
    #: Só nos cartões.
    open_bill_estimate: Decimal | None
    open_bill_note: str
    card_finals: list[str]


@dataclass(frozen=True)
class DueDate:
    """Um vencimento à frente: de uma fatura fechada ou da conta do cartão."""

    kind: str
    account_id: int
    account_name: str
    number_last4: str
    due_date: date
    #: Só a fatura fechada tem total.
    amount: Decimal | None
    bill_id: int | None


@dataclass(frozen=True)
class SyncView:
    """O estado da sincronização como a tela o mostra."""

    status: str | None
    status_label: str | None
    last_attempt_at: datetime | None
    last_success_at: datetime | None
    error_code: str
    error_message: str
    accounts_count: int
    transactions_count: int
    bills_count: int


@dataclass(frozen=True)
class Summary:
    """A Visão geral."""

    sync: SyncView
    bank_balance_total: Decimal
    bank_accounts: list[AccountOverview]
    cards: list[AccountOverview]
    upcoming_due: list[DueDate]


@dataclass(frozen=True)
class Installment:
    """Uma parcela encontrada."""

    number: int
    date: date
    amount: Decimal
    status: str
    status_label: str
    #: Ainda por acontecer: pendente e com data à frente.
    is_forecast: bool


@dataclass(frozen=True)
class InstallmentGroup:
    """Uma compra parcelada **provável**, montada por semelhança (RF24.10)."""

    id: int
    description: str
    account: FinanceAccount
    card_last4: str | None
    total_installments: int
    amount: Decimal
    purchase_date: date | None
    found: int
    #: Número da última parcela já lançada.
    paid: int
    remaining: int
    next_dates: list[date]
    installments: list[Installment]


def accounts_for(user: User) -> list[AccountOverview]:
    """As contas do usuário, com a fatura aberta estimada de cada cartão."""
    pending = Q(
        transactions__status=FinanceTransaction.Status.PENDING, transactions__bill__isnull=True
    )
    accounts = (
        FinanceAccount.objects.for_user(user)
        .annotate(
            pending_total=Sum("transactions__amount", filter=pending),
            used=Exists(FinanceTransaction.objects.filter(account=OuterRef("pk"))),
        )
        .order_by("account_type", "name", "id")
    )
    finals: dict[int, list[str]] = {}
    rows = (
        FinanceTransaction.objects.for_user(user)
        .filter(card_last4__isnull=False)
        .values_list("account_id", "card_last4")
        .order_by("account_id", "card_last4")
        .distinct()
    )
    for account_id, final in rows:
        finals.setdefault(account_id, []).append(str(final))
    return [
        _overview(account, account.pending_total, account.used, finals.get(account.pk, []))
        for account in accounts
    ]


def _overview(
    account: FinanceAccount, pending: Decimal | None, used: bool, finals: list[str]
) -> AccountOverview:
    card = account.account_type == FinanceAccount.AccountType.CREDIT
    limit, available = account.credit_limit, account.available_credit_limit
    note = ""
    if not account.is_active:
        note = BLOCKED_CARD_NOTE if used else IDLE_CARD_NOTE
    return AccountOverview(
        id=account.pk,
        account_type=account.account_type,
        account_type_label=account.get_account_type_display(),
        subtype=account.subtype,
        subtype_label=SUBTYPE_LABELS.get(account.subtype, account.get_account_type_display()),
        name=account.name,
        number_last4=account.number_last4,
        balance=account.balance,
        currency=account.currency,
        credit_brand=account.credit_brand,
        credit_level=account.credit_level,
        credit_limit=limit,
        used_credit_limit=None if limit is None or available is None else limit - available,
        available_credit_limit=available,
        minimum_payment=account.minimum_payment,
        balance_due_date=account.balance_due_date,
        is_active=account.is_active,
        inactive_note=note,
        open_bill_estimate=(pending or ZERO) if card else None,
        open_bill_note=OPEN_BILL_NOTE if card else "",
        card_finals=finals,
    )


def upcoming_due(user: User, today: date) -> list[DueDate]:
    """Faturas fechadas a vencer e o vencimento de cada cartão ativo, sem repetir."""
    bills = FinanceBill.objects.for_user(user).filter(due_date__gte=today).select_related("account")
    result = [
        DueDate(
            "bill",
            bill.account_id,
            bill.account.name,
            bill.account.number_last4,
            bill.due_date,
            bill.total_amount,
            bill.pk,
        )
        for bill in bills
    ]
    listed = {(item.account_id, item.due_date) for item in result}
    cards = FinanceAccount.objects.for_user(user).filter(
        account_type=FinanceAccount.AccountType.CREDIT,
        is_active=True,
        balance_due_date__gte=today,
    )
    result += [
        DueDate(
            "card",
            card.pk,
            card.name,
            card.number_last4,
            card.balance_due_date,
            None,
            None,
        )
        for card in cards
        if card.balance_due_date and (card.pk, card.balance_due_date) not in listed
    ]
    return sorted(result, key=lambda item: (item.due_date, item.account_name, item.account_id))


def sync_view(user: User) -> SyncView:
    """O estado gravado; sem nenhum, tudo vazio."""
    state = FinanceSyncState.objects.for_user(user).first() or FinanceSyncState()
    status, code = state.status, state.error_code
    if (
        status == FinanceSyncState.Status.RUNNING
        and state.last_attempt_at
        and timezone.now() - state.last_attempt_at > STALE_RUN
    ):
        status, code = FinanceSyncState.Status.ERROR, INTERRUPTED
    return SyncView(
        status=status or None,
        status_label=FinanceSyncState.Status(status).label if status else None,
        last_attempt_at=state.last_attempt_at,
        last_success_at=state.last_success_at,
        error_code=code,
        error_message=ERROR_MESSAGES.get(code, ""),
        accounts_count=state.accounts_count,
        transactions_count=state.transactions_count,
        bills_count=state.bills_count,
    )


def summary(user: User) -> Summary:
    """O que a Visão geral mostra."""
    accounts = accounts_for(user)
    banks = [a for a in accounts if a.account_type == FinanceAccount.AccountType.BANK]
    return Summary(
        sync=sync_view(user),
        bank_balance_total=sum((a.balance for a in banks), ZERO),
        bank_accounts=banks,
        cards=[a for a in accounts if a.account_type == FinanceAccount.AccountType.CREDIT],
        upcoming_due=upcoming_due(user, timezone.localdate()),
    )


def filter_transactions(
    queryset: QuerySet[FinanceTransaction],
    *,
    account: int | None = None,
    start: date | None = None,
    end: date | None = None,
    search: str = "",
    status: str = "",
    card_last4: str = "",
) -> QuerySet[FinanceTransaction]:
    """Filtros do extrato; sem valor, o filtro não entra. O período é inclusivo."""
    if account is not None:
        queryset = queryset.filter(account_id=account)
    if start:
        queryset = queryset.filter(date__gte=start)
    if end:
        queryset = queryset.filter(date__lte=end)
    if search:
        queryset = queryset.filter(description__icontains=search)
    if status:
        queryset = queryset.filter(status=status)
    if card_last4:
        queryset = queryset.filter(card_last4=card_last4)
    return queryset


def bills_for(user: User) -> QuerySet[FinanceBill]:
    """Faturas do usuário com o cartão e a contagem de lançamentos, a mais nova primeiro."""
    return (
        FinanceBill.objects.for_user(user)
        .select_related("account")
        .annotate(transactions_count=Count("transactions"))
        .order_by("-due_date", "-id")
    )


def installment_groups(user: User, today: date) -> list[InstallmentGroup]:
    """Compras parceladas agrupadas por semelhança.

    A chave é conta, descrição normalizada, final do cartão, total de parcelas, valor
    da parcela e data da compra. Em andamento vêm primeiro, pela próxima data; as
    quitadas depois, da compra mais recente para a mais antiga.
    """
    rows = (
        FinanceTransaction.objects.for_user(user)
        .filter(
            account__account_type=FinanceAccount.AccountType.CREDIT,
            total_installments__gte=2,
            installment_number__isnull=False,
        )
        .select_related("account")
        .order_by("date", "id")
    )
    groups: dict[tuple[object, ...], list[FinanceTransaction]] = {}
    for row in rows:
        key = (
            row.account_id,
            _normalized(row.description),
            row.card_last4,
            row.total_installments,
            row.amount,
            row.purchase_date,
        )
        groups.setdefault(key, []).append(row)
    result = [_group(items, today) for items in groups.values()]
    return sorted(result, key=_group_order)


def _normalized(text: str) -> str:
    """Sem acento, caixa nem espaços repetidos."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(plain.split())


def _group(rows: Iterable[FinanceTransaction], today: date) -> InstallmentGroup:
    rows = list(rows)
    # Uma por número: a lançada vale mais que a pendente que ficou para trás.
    by_number: dict[int, FinanceTransaction] = {}
    for row in rows:
        number = row.installment_number or 0
        current = by_number.get(number)
        if current is None or current.status != FinanceTransaction.Status.POSTED:
            by_number[number] = row
    chosen = [by_number[number] for number in sorted(by_number)]
    installments = [
        Installment(
            number=row.installment_number or 0,
            date=row.date,
            amount=row.amount,
            status=row.status,
            status_label=row.get_status_display(),
            is_forecast=row.status == FinanceTransaction.Status.PENDING and row.date > today,
        )
        for row in chosen
    ]
    latest = chosen[-1]
    total = latest.total_installments or 0
    paid = max(
        (i.number for i in installments if i.status == FinanceTransaction.Status.POSTED),
        default=0,
    )
    return InstallmentGroup(
        id=min(row.pk for row in rows),
        description=latest.description,
        account=latest.account,
        card_last4=latest.card_last4,
        total_installments=total,
        amount=latest.amount,
        purchase_date=latest.purchase_date,
        found=len(installments),
        paid=paid,
        remaining=max(total - paid, 0),
        next_dates=sorted(
            i.date
            for i in installments
            if i.status == FinanceTransaction.Status.PENDING and i.date >= today
        ),
        installments=installments,
    )


def _group_order(group: InstallmentGroup) -> tuple[int, int, str, int]:
    if group.remaining:
        upcoming = group.next_dates[0] if group.next_dates else date.max
        return (0, upcoming.toordinal(), group.description, group.id)
    bought = group.purchase_date or group.installments[0].date
    return (1, -bought.toordinal(), group.description, group.id)


def cooldown_key(user: User) -> str:
    """Chave da carência no cache do banco."""
    return f"finances:sync:cooldown:{user.pk}"


def claim_sync_slot(user: User) -> int | None:
    """Reserva uma tentativa. Dentro da carência, devolve os segundos que faltam.

    A tentativa fica registrada antes de o provedor ser chamado: uma falha também
    espera.
    """
    key = cooldown_key(user)
    now = timezone.now().timestamp()
    if cache.add(key, now, SYNC_COOLDOWN_SECONDS):
        return None
    started = cache.get(key, now)
    return max(1, math.ceil(started + SYNC_COOLDOWN_SECONDS - now))


def release_sync_slot(user: User) -> None:
    """Devolve a tentativa que não chegou a chamar o provedor."""
    cache.delete(cooldown_key(user))


def human_wait(seconds: int) -> str:
    """``"4 minutos e 5 segundos"``."""
    minutes, rest = divmod(seconds, 60)
    parts = [
        f"{value} {noun}{'s' if value != 1 else ''}"
        for value, noun in ((minutes, "minuto"), (rest, "segundo"))
        if value
    ]
    return " e ".join(parts)
