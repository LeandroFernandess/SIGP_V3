"""Regras das Finanças (RF24): configuração, o que a tela calcula e a carência.

Tudo lê do espelho, sempre filtrado pelo dono; nada aqui chama o provedor.
"""

import math
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.cache import cache
from django.db.models import Count, Exists, OuterRef, Q, QuerySet, Sum
from django.utils import timezone

from accounts.models import User
from finances import labels
from finances.models import (
    FinanceAccount,
    FinanceBill,
    FinanceInvestment,
    FinanceLoan,
    FinanceSyncState,
    FinanceTransaction,
)
from finances.providers.errors import MESSAGES

SECTION_KEY = "finances"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
WITHDRAWN = "TOTAL_WITHDRAWAL"
PENDING = "PENDING"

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
NET_WORTH_NOTE = (
    "Estimativa do SIGP com o que foi sincronizado: saldo das contas, mais o valor líquido "
    "dos investimentos, menos o saldo devedor dos cartões e dos empréstimos. Contrato sem "
    "saldo devedor informado não entra. O app do banco é a fonte oficial."
)
NO_INDEXER_LABEL = "Sem indexador"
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
    investments_count: int
    loans_count: int


@dataclass(frozen=True)
class AllocationSlice:
    """Quanto do valor líquido está num tipo ou indexador."""

    value: str
    label: str
    balance: Decimal
    #: Nulo quando não há valor a repartir.
    share_pct: Decimal | None


@dataclass(frozen=True)
class Maturity:
    """O vencimento à frente de uma posição ativa."""

    id: int
    name: str
    due_date: date
    balance: Decimal
    days_left: int


@dataclass(frozen=True)
class InvestmentTotals:
    """Os números das posições ativas; resgatadas e pendentes só são contadas."""

    amount_original: Decimal
    amount_gross: Decimal
    income_tax: Decimal
    financial_tax: Decimal
    estimated_tax: Decimal
    balance: Decimal
    gross_profit: Decimal
    gross_profit_pct: Decimal | None
    net_profit: Decimal
    net_profit_pct: Decimal | None
    active_count: int
    withdrawn_count: int
    pending_count: int
    by_type: list[AllocationSlice]
    by_indexer: list[AllocationSlice]
    upcoming_maturities: list[Maturity]


@dataclass(frozen=True)
class LoanTotals:
    """Os números dos contratos."""

    contract_amount: Decimal
    #: Nulo quando há contratos e nenhum informa o saldo.
    outstanding_balance: Decimal | None
    count: int
    without_balance_count: int


@dataclass(frozen=True)
class NetWorth:
    """Patrimônio líquido estimado e as parcelas dele (RF24.16)."""

    total: Decimal
    bank_balance: Decimal
    investments_balance: Decimal
    card_debt: Decimal
    loan_debt: Decimal
    note: str


@dataclass(frozen=True)
class Summary:
    """A Visão geral."""

    sync: SyncView
    bank_balance_total: Decimal
    bank_accounts: list[AccountOverview]
    cards: list[AccountOverview]
    upcoming_due: list[DueDate]
    net_worth: NetWorth
    investments: InvestmentTotals
    loans: LoanTotals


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
        investments_count=state.investments_count,
        loans_count=state.loans_count,
    )


def summary(user: User) -> Summary:
    """O que a Visão geral mostra."""
    today = timezone.localdate()
    accounts = accounts_for(user)
    banks = [a for a in accounts if a.account_type == FinanceAccount.AccountType.BANK]
    cards = [a for a in accounts if a.account_type == FinanceAccount.AccountType.CREDIT]
    bank_total = sum((a.balance for a in banks), ZERO)
    investments = investment_totals(user, today)
    loans = loan_totals(user)
    return Summary(
        sync=sync_view(user),
        bank_balance_total=bank_total,
        bank_accounts=banks,
        cards=cards,
        upcoming_due=upcoming_due(user, today),
        net_worth=_net_worth(bank_total, cards, investments, loans),
        investments=investments,
        loans=loans,
    )


def _net_worth(
    bank_total: Decimal,
    cards: list[AccountOverview],
    investments: InvestmentTotals,
    loans: LoanTotals,
) -> NetWorth:
    """Contas + investimentos - cartões - empréstimos. Crédito no cartão não é dívida."""
    card_debt = sum((max(card.balance, ZERO) for card in cards), ZERO)
    loan_debt = loans.outstanding_balance or ZERO
    return NetWorth(
        total=bank_total + investments.balance - card_debt - loan_debt,
        bank_balance=bank_total,
        investments_balance=investments.balance,
        card_debt=card_debt,
        loan_debt=loan_debt,
        note=NET_WORTH_NOTE,
    )


def percent(part: Decimal | None, whole: Decimal | None) -> Decimal | None:
    """``part`` em % de ``whole``, com duas casas; nulo sem base para dividir."""
    if part is None or not whole:
        return None
    return (part * 100 / whole).quantize(CENT, rounding=ROUND_HALF_UP)


def gross_profit(position: FinanceInvestment) -> Decimal | None:
    """Bruto menos aplicado (RF24.14); sem o bruto informado, o líquido faz as vezes dele."""
    if position.amount_original is None:
        return None
    gross = position.balance if position.amount_gross is None else position.amount_gross
    return gross - position.amount_original


def net_profit(position: FinanceInvestment) -> Decimal | None:
    """O ``amountProfit`` do provedor, quando vem; senão, líquido menos aplicado."""
    if position.amount_profit is not None:
        return position.amount_profit
    if position.amount_original is None:
        return None
    return position.balance - position.amount_original


def investment_name(position: FinanceInvestment) -> str:
    """O nome do banco ou, sem ele, o do tipo."""
    return (
        position.name
        or labels.label(labels.INVESTMENT_SUBTYPES, position.subtype)
        or labels.label(labels.INVESTMENT_TYPES, position.investment_type)
    )


def loan_name(loan: FinanceLoan) -> str:
    """O produto ou, sem ele, a modalidade."""
    return loan.product_name or labels.label(labels.LOAN_TYPES, loan.loan_type) or "Contrato"


def _number(value: Decimal) -> str:
    """``103.00000000`` → ``"103"``; ``5.5`` → ``"5,5"``."""
    return format(value.normalize(), "f").replace(".", ",")


def investment_rate_text(position: FinanceInvestment) -> str:
    """``"103% do CDI"``, ``"100% do IPCA + 5,5% ao ano"``; vazio se o banco não informa."""
    rate, code, fixed = position.rate, position.rate_type, position.fixed_annual_rate
    indexer = labels.label(labels.RATE_TYPES, code)
    if rate and code:
        text = f"{_number(rate)}% {labels.RATE_ARTICLES.get(code, 'do')} {indexer}"
    elif rate:
        text = f"{_number(rate)}%"
    else:
        text = indexer
    if fixed:
        spread = f"{_number(fixed)}% ao ano"
        text = f"{text} + {spread}" if text else spread
    return text


def loan_percent(rate: Decimal | None) -> Decimal | None:
    """Taxa de contrato vem como fração; zero é "não informada"."""
    if not rate:
        return None
    return (rate * 100).quantize(CENT, rounding=ROUND_HALF_UP)


def loan_rate_text(loan: FinanceLoan) -> str:
    """``"151,82% ao ano · pré-fixada"``."""
    rate = loan_percent(loan.interest_rate)
    if rate is None:
        return ""
    period = labels.LOAN_RATE_PERIODS.get(loan.interest_rate_periodicity, "")
    text = " ".join(filter(None, (f"{_number(rate)}%", period)))
    kind = labels.label(labels.LOAN_RATE_TYPES, loan.interest_rate_type)
    return " · ".join(filter(None, (text, kind)))


def _allocation(
    positions: Iterable[FinanceInvestment],
    code_of: str,
    names: dict[str, str],
    unnamed: str,
    total: Decimal,
) -> list[AllocationSlice]:
    """O líquido somado por código, do maior para o menor."""
    sums: dict[str, Decimal] = {}
    for position in positions:
        code = getattr(position, code_of)
        sums[code] = sums.get(code, ZERO) + position.balance
    slices = [
        AllocationSlice(code, labels.label(names, code) or unnamed, value, percent(value, total))
        for code, value in sums.items()
    ]
    return sorted(slices, key=lambda item: (-item.balance, item.label))


def investment_totals(user: User, today: date) -> InvestmentTotals:
    """Somas, rendimento, alocação e vencimentos das posições ativas."""
    positions = list(FinanceInvestment.objects.for_user(user).order_by("due_date", "id"))
    active = [p for p in positions if p.is_active]
    balance = sum((p.balance for p in active), ZERO)
    income_tax = sum((p.income_tax or ZERO for p in active), ZERO)
    financial_tax = sum((p.financial_tax or ZERO for p in active), ZERO)
    # Cada percentual divide pelo aplicado das mesmas posições que entraram no rendimento:
    # posição sem aplicado informado não entra em nenhum dos dois lados.
    gross = [
        (value, position.amount_original)
        for position in active
        if position.amount_original is not None and (value := gross_profit(position)) is not None
    ]
    net = [
        (value, position.amount_original)
        for position in active
        if position.amount_original is not None and (value := net_profit(position)) is not None
    ]
    gross_total = sum((value for value, _ in gross), ZERO)
    net_total = sum((value for value, _ in net), ZERO)
    return InvestmentTotals(
        amount_original=sum((p.amount_original or ZERO for p in active), ZERO),
        amount_gross=sum(
            (p.balance if p.amount_gross is None else p.amount_gross for p in active), ZERO
        ),
        income_tax=income_tax,
        financial_tax=financial_tax,
        estimated_tax=income_tax + financial_tax,
        balance=balance,
        gross_profit=gross_total,
        gross_profit_pct=percent(gross_total, sum((base or ZERO for _, base in gross), ZERO)),
        net_profit=net_total,
        net_profit_pct=percent(net_total, sum((base or ZERO for _, base in net), ZERO)),
        active_count=len(active),
        withdrawn_count=sum(p.status == WITHDRAWN for p in positions),
        pending_count=sum(p.status == PENDING for p in positions),
        by_type=_allocation(active, "investment_type", labels.INVESTMENT_TYPES, "Outro", balance),
        by_indexer=_allocation(active, "rate_type", labels.RATE_TYPES, NO_INDEXER_LABEL, balance),
        upcoming_maturities=[
            Maturity(p.pk, investment_name(p), p.due_date, p.balance, (p.due_date - today).days)
            for p in active
            if p.due_date and p.due_date >= today
        ],
    )


def loan_totals(user: User) -> LoanTotals:
    """Contratado e saldo devedor de todos os contratos do espelho."""
    loans = list(FinanceLoan.objects.for_user(user))
    informed = [n.outstanding_balance for n in loans if n.outstanding_balance is not None]
    return LoanTotals(
        contract_amount=sum((n.contract_amount or ZERO for n in loans), ZERO),
        outstanding_balance=None if loans and not informed else sum(informed, ZERO),
        count=len(loans),
        without_balance_count=len(loans) - len(informed),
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
