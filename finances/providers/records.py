"""Do payload cru da Pluggy ao que o SIGP pode guardar (RF24.11, CA-24.13).

Daqui para dentro só existem os campos destas classes: CPF, nome do titular, número
completo de conta ou cartão, ``paymentData`` de pagador e recebedor e dispositivo ficam
para trás. O texto livre do banco (a descrição) ainda é filtrado: o extrato real traz o
nome do titular e números longos.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

from finances import models
from finances.providers.errors import ProviderBadResponse

#: ``TransactionData`` tem um campo ``date``, que esconderia o tipo.
Day = date
SAO_PAULO = ZoneInfo("America/Sao_Paulo")
CENT = Decimal("0.01")
#: ``Decimal(14, 2)``.
MONEY_LIMIT = Decimal(10) ** 12
#: No lugar de um número que pode ser documento, conta ou cartão.
HIDDEN_NUMBER = "***"
HIDDEN_NAME = "titular"

_NUMBERS = re.compile(
    r"\d{2}\.\d{3}\.\d{3}/\d{4}-?\d{2}"  # CNPJ
    r"|\d{3}\.\d{3}\.\d{3}-?\d{2}"  # CPF
    r"|(?:\d{4}[ .-]+){3}\d{1,7}"  # cartão, com espaço, hífen, ponto ou repetidos
    r"|\d{5,}-[0-9Xx](?![0-9A-Za-z])"  # conta com dígito
    r"|\d{8,}"
)
#: CNPJ e CPF com espaço, ponto ou hífen em qualquer posição, ou só em algumas (e
#: separadores repetidos, como ``123  456``). Fica à parte de ``_NUMBERS``: numa
#: alternação única, um padrão tiraria o trecho do outro.
_SPACED_DOCUMENTS = re.compile(
    r"(?<!\d)(?:\d{2}[ .-]*\d{3}[ .-]*\d{3}[ ./-]*\d{4}[ .-]*\d{2}"  # CNPJ
    r"|\d{3}[ .-]*\d{3}[ .-]*\d{3}[ .-]*\d{2})(?!\d)"  # CPF
)
_WORD = re.compile(r"\w+")
_CONNECTORS = frozenset({"da", "das", "de", "do", "dos", "e"})
#: O que sobra de um conector quando o banco corta no meio dele ("JOAO D").
_CUT_CONNECTOR = "d"
_CODE = re.compile(r"[A-Z][A-Z0-9_]*")
#: Casas e tetos de quantidades e taxas (``Decimal(24, 8)`` e ``Decimal(16, 8)``).
FINE = Decimal("0.00000001")
QUANTITY_LIMIT = Decimal(10) ** 16
UNIT_LIMIT = Decimal(10) ** 12
RATE_LIMIT = Decimal(10) ** 8
#: Abaixo disto é ticker ("PETR4") ou ano, que fazem parte do nome.
MIN_IDENTIFIER = 8
#: Situações em que a posição não entra nos totais (RF24.14).
INACTIVE_STATUSES = frozenset({"TOTAL_WITHDRAWAL", "PENDING"})
PRE_FIXED = "PRE_FIXED"
POST_FIXED = "POST_FIXED"


def _plain(text: str) -> str:
    """Sem acento e sem diferença de caixa."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _hide_numbers(text: str) -> str:
    """Troca a união dos trechos casados: nada do que um padrão acha sobra pelo outro."""
    found = sorted(
        match.span()
        for pattern in (_NUMBERS, _SPACED_DOCUMENTS)
        for match in pattern.finditer(text)
    )
    spans: list[tuple[int, int]] = []
    for start, end in found:
        if spans and start < spans[-1][1]:
            spans[-1] = (spans[-1][0], max(spans[-1][1], end))
        else:
            spans.append((start, end))
    for start, end in reversed(spans):
        text = f"{text[:start]}{HIDDEN_NUMBER}{text[end:]}"
    return text


class Redactor:
    """Tira do texto livre o nome do titular e os números que identificam alguém.

    Os nomes vêm de ``owner`` das contas e só vivem em memória, durante a leitura.
    O banco corta descrições longas, então um nome pela metade também é reconhecido.
    Um primeiro nome seguido de outro sobrenome é outra pessoa e fica.
    """

    def __init__(self, holders: Iterable[str] = ()) -> None:
        """Separa cada nome em primeiro nome e restante."""
        self._names = tuple(holders)
        self._holders = []
        for holder in self._names:
            words = [_plain(word) for word in _WORD.findall(holder)]
            if words:
                self._holders.append((words[0], frozenset(words[1:]) - _CONNECTORS))

    def also(self, holders: Iterable[str]) -> Redactor:
        """Um filtro com mais nomes a esconder."""
        return Redactor((*self._names, *holders))

    def __call__(self, text: str) -> str:
        """O texto sem os nomes e números."""
        for first, others in self._holders:
            text = self._without_name(text, first, others)
        return _hide_numbers(text)

    @staticmethod
    def _without_name(text: str, first: str, others: frozenset[str]) -> str:
        words = list(_WORD.finditer(text))
        spans: list[tuple[int, int]] = []
        index = 0
        while index < len(words):
            if _plain(words[index].group()) != first:
                index += 1
                continue
            last = index
            named = False
            for position in range(index + 1, len(words)):
                word = _plain(words[position].group())
                if word in _CONNECTORS:
                    continue
                if any(other.startswith(word) for other in others):
                    last, named = position, True
                elif word != _CUT_CONNECTOR or position != len(words) - 1:
                    break
            else:
                # O texto acaba no nome: foi cortado (até num conector), ou é só o
                # primeiro nome.
                last, named = len(words) - 1, True
            if named:
                spans.append((words[index].start(), words[last].end()))
            index = last + 1
        for start, end in reversed(spans):
            text = f"{text[:start]}{HIDDEN_NAME}{text[end:]}"
        return text


@dataclass(frozen=True)
class AccountData:
    """Uma conta higienizada."""

    provider_id: str
    account_type: str
    subtype: str
    name: str
    number_last4: str
    balance: Decimal
    currency: str
    credit_brand: str
    credit_level: str
    credit_limit: Decimal | None
    available_credit_limit: Decimal | None
    minimum_payment: Decimal | None
    balance_due_date: date | None
    #: Situação do cartão no provedor (``ACTIVE``, ``BLOCKED``, ``CANCELLED``).
    status: str


@dataclass(frozen=True)
class TransactionData:
    """Um lançamento higienizado, com o sinal original."""

    provider_id: str
    description: str
    amount: Decimal
    transaction_type: str
    status: str
    date: Day
    category: str
    payment_method: str
    installment_number: int | None
    total_installments: int | None
    purchase_date: Day | None
    card_last4: str | None
    bill_id: str
    bill_forecast_date: Day | None


@dataclass(frozen=True)
class BillData:
    """Uma fatura fechada higienizada."""

    provider_id: str
    due_date: date
    closing_date: date | None
    total_amount: Decimal
    minimum_payment: Decimal | None
    allows_installments: bool | None
    payments: list[dict[str, str]]
    finance_charges: list[dict[str, str]]


@dataclass(frozen=True)
class InvestmentData:
    """Uma posição higienizada: ``balance`` é o líquido e ``amount_gross`` o bruto."""

    provider_id: str
    name: str
    investment_type: str
    subtype: str
    status: str
    currency: str
    amount_original: Decimal | None
    amount_gross: Decimal | None
    income_tax: Decimal | None
    financial_tax: Decimal | None
    balance: Decimal
    amount_withdrawal: Decimal | None
    amount_profit: Decimal | None
    quantity: Decimal | None
    unit_value: Decimal | None
    issuer: str
    rate: Decimal | None
    rate_type: str
    rate_periodicity: str
    fixed_annual_rate: Decimal | None
    reference_date: date | None
    issue_date: date | None
    purchase_date: date | None
    due_date: date | None
    grace_period_date: date | None
    is_active: bool


@dataclass(frozen=True)
class LoanData:
    """Um contrato de crédito higienizado. Taxas como vêm: fração (0,25 = 25%)."""

    provider_id: str
    product_name: str
    loan_type: str
    kind: str
    currency: str
    contract_amount: Decimal | None
    outstanding_balance: Decimal | None
    total_remaining_amount: Decimal | None
    next_installment_amount: Decimal | None
    cet: Decimal | None
    interest_rate: Decimal | None
    interest_rate_type: str
    interest_rate_periodicity: str
    installment_periodicity: str
    contract_date: date | None
    due_date: date | None
    first_installment_due_date: date | None
    settlement_date: date | None
    total_installments: int | None
    paid_installments: int | None
    due_installments: int | None
    past_due_installments: int | None
    remaining_installments: int | None


def items(payload: Any) -> list[Mapping[str, Any]]:
    """Devolve a lista de registros, venha ela solta ou em ``results``."""
    if isinstance(payload, Mapping):
        payload = payload.get("results")
    if not isinstance(payload, list) or not all(isinstance(item, Mapping) for item in payload):
        raise ProviderBadResponse
    return payload


def holder_names(accounts: Iterable[Mapping[str, Any]]) -> list[str]:
    """Os nomes a esconder; não saem do adaptador."""
    return [name for item in accounts if isinstance(name := item.get("owner"), str)]


def account(item: Mapping[str, Any], redact: Redactor) -> AccountData:
    """Uma conta de ``GET /accounts``."""
    account_type = item.get("type")
    if account_type not in models.FinanceAccount.AccountType.values:
        raise ProviderBadResponse
    credit = item.get("creditData") if account_type == "CREDIT" else None
    credit = credit if isinstance(credit, Mapping) else {}
    return AccountData(
        provider_id=_identifier(item.get("id")),
        account_type=account_type,
        subtype=_code(item.get("subtype"), models.SHORT_LENGTH),
        name=_text(redact(_string(item.get("name"))), models.NAME_LENGTH),
        number_last4=_last_digits(item.get("number")) or "",
        balance=_required_money(item.get("balance")),
        currency=_code(item.get("currencyCode"), 3) or "BRL",
        credit_brand=_text(_string(credit.get("brand")), models.SHORT_LENGTH),
        credit_level=_text(_string(credit.get("level")), models.SHORT_LENGTH),
        credit_limit=_money(credit.get("creditLimit")),
        available_credit_limit=_money(credit.get("availableCreditLimit")),
        minimum_payment=_money(credit.get("minimumPayment")),
        balance_due_date=_civil_date(credit.get("balanceDueDate")),
        status=_code(credit.get("status"), models.SHORT_LENGTH),
    )


def transaction(item: Mapping[str, Any], redact: Redactor) -> TransactionData:
    """Um lançamento de ``GET /v2/transactions``."""
    metadata = item.get("creditCardMetadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}
    payment = item.get("paymentData")
    payment = payment if isinstance(payment, Mapping) else {}
    transaction_type = item.get("type")
    status = item.get("status") or "POSTED"
    moment = _local_date(item.get("date"))
    if (
        transaction_type not in models.FinanceTransaction.TransactionType.values
        or status not in models.FinanceTransaction.Status.values
        or moment is None
    ):
        raise ProviderBadResponse
    # Compra em outra moeda: o banco informa também o valor na moeda da conta, que é o
    # que entra no extrato e na fatura.
    converted = item.get("amountInAccountCurrency")
    bill_id = metadata.get("billId")
    return TransactionData(
        provider_id=_identifier(item.get("id")),
        description=_text(redact(_string(item.get("description"))), models.DESCRIPTION_LENGTH),
        amount=_required_money(item.get("amount") if converted is None else converted),
        transaction_type=transaction_type,
        status=status,
        date=moment,
        category=_text(redact(_string(item.get("category"))), models.CATEGORY_LENGTH),
        payment_method=_code(payment.get("paymentMethod"), models.PAYMENT_METHOD_LENGTH),
        installment_number=_positive(metadata.get("installmentNumber")),
        total_installments=_positive(metadata.get("totalInstallments")),
        purchase_date=_local_date(metadata.get("purchaseDate")),
        card_last4=_last_digits(metadata.get("cardNumber"), exactly=True),
        bill_id=_text(_string(bill_id), models.PROVIDER_ID_LENGTH),
        bill_forecast_date=_month(metadata.get("billForecastDate")),
    )


def bill(item: Mapping[str, Any]) -> BillData:
    """Uma fatura de ``GET /bills``. Datas de fatura são civis: só se corta a data."""
    due_date = _civil_date(item.get("dueDate"))
    if due_date is None:
        raise ProviderBadResponse
    allows = item.get("allowsInstallments")
    return BillData(
        provider_id=_identifier(item.get("id")),
        due_date=due_date,
        closing_date=_civil_date(item.get("billClosingDate")),
        total_amount=_required_money(item.get("totalAmount")),
        minimum_payment=_money(item.get("minimumPaymentAmount")),
        allows_installments=allows if isinstance(allows, bool) else None,
        payments=[
            _detail(
                payment,
                codes=("valueType", "paymentMode", "currencyCode"),
                dates=("paymentDate",),
            )
            for payment in _list(item.get("payments"))
        ],
        finance_charges=[
            _detail(charge, codes=("type", "currencyCode"))
            for charge in _list(item.get("financeCharges"))
        ],
    )


def investment(item: Mapping[str, Any], redact: Redactor) -> InvestmentData:
    """Uma posição de ``GET /investments``."""
    identifiers = [item.get(key) for key in ("code", "isin", "number", "issuerCNPJ")]
    status = _code(item.get("status"), models.SHORT_LENGTH)
    return InvestmentData(
        provider_id=_identifier(item.get("id")),
        name=_free_text(item.get("name"), redact, identifiers),
        investment_type=_code(item.get("type"), models.SHORT_LENGTH) or "OTHER",
        subtype=_code(item.get("subtype"), models.SHORT_LENGTH),
        status=status,
        currency=_code(item.get("currencyCode"), 3) or "BRL",
        amount_original=_money(item.get("amountOriginal")),
        amount_gross=_money(item.get("amount")),
        income_tax=_money(item.get("taxes")),
        financial_tax=_money(item.get("taxes2")),
        balance=_required_money(item.get("balance")),
        amount_withdrawal=_money(item.get("amountWithdrawal")),
        amount_profit=_money(item.get("amountProfit")),
        quantity=_decimal(item.get("quantity"), FINE, QUANTITY_LIMIT),
        unit_value=_decimal(item.get("value"), FINE, UNIT_LIMIT),
        issuer=_free_text(item.get("issuer"), redact, identifiers),
        rate=_rate(item.get("rate")),
        rate_type=_code(item.get("rateType"), models.SHORT_LENGTH),
        rate_periodicity=_code(item.get("ratePeriodicity"), models.SHORT_LENGTH),
        fixed_annual_rate=_rate(item.get("fixedAnnualRate")),
        reference_date=_calendar_date(item.get("date")),
        issue_date=_calendar_date(item.get("issueDate")),
        purchase_date=_calendar_date(item.get("purchaseDate")),
        due_date=_calendar_date(item.get("dueDate")),
        grace_period_date=_calendar_date(item.get("gracePeriodDate")),
        is_active=status not in INACTIVE_STATUSES,
    )


def loan(item: Mapping[str, Any], redact: Redactor) -> LoanData:
    """Um contrato de ``GET /loans``."""
    identifiers = [item.get(key) for key in ("contractNumber", "ipocCode", "cnpjConsignee")]
    payments = _mapping(item.get("payments"))
    installments = _mapping(item.get("installments"))
    rate, rate_type, periodicity = _interest(item.get("interestRates"))
    due = _count(installments.get("dueInstallments"))
    past_due = _count(installments.get("pastDueInstallments"))
    # ``contractRemainingNumber`` é prazo, na unidade dele: restantes são as não pagas.
    unpaid = None if due is None and past_due is None else (due or 0) + (past_due or 0)
    return LoanData(
        provider_id=_identifier(item.get("id")),
        product_name=_free_text(item.get("productName"), redact, identifiers),
        loan_type=_code(item.get("type"), models.CODE_LENGTH),
        kind=_code(item.get("kind"), models.SHORT_LENGTH),
        currency=_code(item.get("currencyCode"), 3) or "BRL",
        contract_amount=_money(item.get("contractAmount")),
        outstanding_balance=_money(payments.get("contractOutstandingBalance")),
        # A API pública não documenta onde vêm estes dois; aceitos onde fariam sentido.
        total_remaining_amount=_money(_first("totalRemainingAmount", item, payments, installments)),
        next_installment_amount=_money(
            _first("nextInstallmentAmount", item, payments, installments)
        ),
        cet=_rate(item.get("CET")),
        interest_rate=rate,
        interest_rate_type=rate_type,
        interest_rate_periodicity=periodicity,
        installment_periodicity=_code(item.get("installmentPeriodicity"), models.SHORT_LENGTH),
        contract_date=_calendar_date(item.get("contractDate")),
        due_date=_calendar_date(item.get("dueDate")),
        first_installment_due_date=_calendar_date(item.get("firstInstallmentDueDate")),
        settlement_date=_calendar_date(item.get("settlementDate")),
        total_installments=_count(installments.get("totalNumberOfInstallments")),
        paid_installments=_count(installments.get("paidInstallments")),
        due_installments=due,
        past_due_installments=past_due,
        remaining_installments=unpaid,
    )


def _interest(value: Any) -> tuple[Decimal | None, str, str]:
    """Escolhe a primeira taxa informada: pré-fixada ou, sem ela, pós-fixada."""
    for entry in _list(value if isinstance(value, list) else None):
        for key, kind in (("preFixedRate", PRE_FIXED), ("postFixedRate", POST_FIXED)):
            if rate := _rate(entry.get(key)):
                periodicity = _code(entry.get("taxPeriodicity"), models.SHORT_LENGTH)
                return rate, kind, periodicity
    return None, "", ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _first(key: str, *sources: Mapping[str, Any]) -> Any:
    return next((source[key] for source in sources if source.get(key) is not None), None)


def _free_text(value: Any, redact: Redactor, identifiers: Iterable[Any]) -> str:
    """Nome de posição ou produto: sem titular, números e identificadores do registro."""
    text = _string(value)
    for identifier in identifiers:
        if isinstance(identifier, str) and len(identifier) >= MIN_IDENTIFIER:
            text = text.replace(identifier, HIDDEN_NUMBER)
    return _text(redact(text), models.NAME_LENGTH)


def _list(value: Any) -> list[Mapping[str, Any]]:
    return [entry for entry in value if isinstance(entry, Mapping)] if value else []


def _detail(
    entry: Mapping[str, Any], *, codes: tuple[str, ...], dates: tuple[str, ...] = ()
) -> dict[str, str]:
    """Só as chaves permitidas; ``additionalInfo`` e identificadores saem."""
    result = {key: code for key in codes if (code := _code(entry.get(key), models.SHORT_LENGTH))}
    for key in dates:
        if moment := _civil_date(entry.get(key)):
            result[key] = moment.isoformat()
    if (amount := _money(entry.get("amount"))) is not None:
        result["amount"] = str(amount)
    return result


def _identifier(value: Any) -> str:
    if not isinstance(value, str) or not 0 < len(value) <= models.PROVIDER_ID_LENGTH:
        raise ProviderBadResponse
    return value


def _string(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _text(value: str, length: int) -> str:
    """Cabe na coluna; o PostgreSQL recusa o byte nulo."""
    return value.replace("\x00", "").strip()[:length]


def _code(value: Any, length: int) -> str:
    """Um código em maiúsculas (``PIX``, ``CHECKING_ACCOUNT``); texto livre não passa."""
    if isinstance(value, str) and len(value) <= length and _CODE.fullmatch(value):
        return value
    return ""


def _money(value: Any) -> Decimal | None:
    return _decimal(value, CENT, MONEY_LIMIT)


def _rate(value: Any) -> Decimal | None:
    return _decimal(value, FINE, RATE_LIMIT)


def _decimal(value: Any, quantum: Decimal, limit: Decimal) -> Decimal | None:
    """Um número do provedor como ``Decimal``, nas casas e no teto da coluna."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ProviderBadResponse
    try:
        number = Decimal(str(value))
        if not number.is_finite():
            raise ProviderBadResponse
        # Arredonda antes de conferir o teto: o que sobe para o limite não pode passar.
        rounded = number.quantize(quantum, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ProviderBadResponse from None
    if not rounded.is_finite() or abs(rounded) >= limit:
        raise ProviderBadResponse
    return rounded


def _required_money(value: Any) -> Decimal:
    number = _money(value)
    if number is None:
        raise ProviderBadResponse
    return number


def _civil_date(value: Any) -> date | None:
    """Lê a data escrita, sem converter fuso."""
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _local_date(value: Any) -> date | None:
    """Um instante vira a data em São Paulo; uma data sem hora fica como veio."""
    if not isinstance(value, str) or len(value) <= 10:
        return _civil_date(value)
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    if moment.tzinfo is None:
        return moment.date()
    return moment.astimezone(SAO_PAULO).date()


def _calendar_date(value: Any) -> date | None:
    """Meia-noite em UTC é um dia escrito; outro instante vira o dia em São Paulo."""
    if isinstance(value, str) and value[10:].startswith("T00:00:00"):
        if value.endswith(("Z", "+00:00")):
            return _civil_date(value)
    return _local_date(value)


def _month(value: Any) -> date | None:
    """``"YYYY-MM"`` vira o primeiro dia do mês."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        return None
    return _civil_date(f"{value}-01")


def _count(value: Any) -> int | None:
    """Uma contagem de parcelas; zero é uma informação."""
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100_000:
        return None
    return value


def _positive(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 < value <= 10_000:
        return None
    return value


def _last_digits(value: Any, *, exactly: bool = False) -> str | None:
    """Os quatro últimos dígitos; com ``exactly``, só se houver pelo menos quatro."""
    digits = re.sub(r"[^0-9]", "", _string(value))[-models.CARD_DIGITS :]
    if not digits or (exactly and len(digits) < models.CARD_DIGITS):
        return None
    return digits
