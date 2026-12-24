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
    r"|(?:\d{4}[ -]){3}\d{1,7}"  # cartão
    r"|\d{5,}-[0-9Xx](?![0-9A-Za-z])"  # conta com dígito
    r"|\d{8,}"
)
#: CNPJ e CPF com espaço, ponto ou hífen em qualquer posição, ou só em algumas. Fica à
#: parte de ``_NUMBERS``: numa alternação única, um padrão tiraria o trecho do outro.
_SPACED_DOCUMENTS = re.compile(
    r"(?<!\d)(?:\d{2}[ .-]?\d{3}[ .-]?\d{3}[ ./-]?\d{4}[ .-]?\d{2}"  # CNPJ
    r"|\d{3}[ .-]?\d{3}[ .-]?\d{3}[ .-]?\d{2})(?!\d)"  # CPF
)
_WORD = re.compile(r"\w+")
_CONNECTORS = frozenset({"da", "das", "de", "do", "dos", "e"})
#: O que sobra de um conector quando o banco corta no meio dele ("JOAO D").
_CUT_CONNECTOR = "d"
_CODE = re.compile(r"[A-Z][A-Z0-9_]*")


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
        self._holders = []
        for holder in holders:
            words = [_plain(word) for word in _WORD.findall(holder)]
            if words:
                self._holders.append((words[0], frozenset(words[1:]) - _CONNECTORS))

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
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ProviderBadResponse
    try:
        number = Decimal(str(value))
        if not number.is_finite() or abs(number) >= MONEY_LIMIT:
            raise ProviderBadResponse
        return number.quantize(CENT, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ProviderBadResponse from None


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


def _month(value: Any) -> date | None:
    """``"YYYY-MM"`` vira o primeiro dia do mês."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        return None
    return _civil_date(f"{value}-01")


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
