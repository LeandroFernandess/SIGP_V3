"""Espelho local do Open Finance (PRD RF24 e §10.2).

Só o que a tela precisa: nunca CPF, nome do titular, número completo de conta ou cartão
nem dados de pagador ou recebedor (RF24.11). Sem ``admin.py`` (RF23.3, CA-24.16).

Valores guardam o sinal e o tipo que o provedor manda (RF24.9); a tela é que os
apresenta como entrada ou saída.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from base.models import OwnedModel

#: Tamanhos usados também por quem higieniza o que vem do provedor.
PROVIDER_ID_LENGTH = 64
NAME_LENGTH = 120
SHORT_LENGTH = 40
DESCRIPTION_LENGTH = 255
CATEGORY_LENGTH = 100
PAYMENT_METHOD_LENGTH = 30
CARD_DIGITS = 4
#: Modalidades de crédito do Open Finance passam de 40 caracteres.
CODE_LENGTH = 80

#: Tipo, para o mypy, de um ``DecimalField`` anulável criado por função.
type _OptionalDecimal = models.DecimalField[str | float | Decimal | None, Decimal | None]


class FinanceAccount(OwnedModel):
    """Conta bancária ou cartão de crédito."""

    class AccountType(models.TextChoices):
        """Tipo do provedor."""

        BANK = "BANK", "Conta bancária"
        CREDIT = "CREDIT", "Cartão de crédito"

    provider_id = models.CharField("id no provedor", max_length=PROVIDER_ID_LENGTH)
    account_type = models.CharField("tipo", max_length=6, choices=AccountType)
    subtype = models.CharField("subtipo", max_length=SHORT_LENGTH, blank=True)
    name = models.CharField("nome", max_length=NAME_LENGTH)
    number_last4 = models.CharField("final", max_length=CARD_DIGITS, blank=True)
    balance = models.DecimalField("saldo", max_digits=14, decimal_places=2)
    currency = models.CharField("moeda", max_length=3, default="BRL")
    credit_brand = models.CharField("bandeira", max_length=SHORT_LENGTH, blank=True)
    credit_level = models.CharField("nível", max_length=SHORT_LENGTH, blank=True)
    credit_limit = models.DecimalField(
        "limite", max_digits=14, decimal_places=2, null=True, blank=True
    )
    available_credit_limit = models.DecimalField(
        "limite disponível", max_digits=14, decimal_places=2, null=True, blank=True
    )
    minimum_payment = models.DecimalField(
        "pagamento mínimo", max_digits=14, decimal_places=2, null=True, blank=True
    )
    balance_due_date = models.DateField("vencimento", null=True, blank=True)
    is_active = models.BooleanField("ativa", default=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "conta"
        verbose_name_plural = "contas"
        ordering = ("account_type", "name", "id")  # type: ignore[assignment]  # base: um campo só
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "provider_id"], name="finances_account_owner_provider_unique"
            )
        ]
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "account_type"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem nome, saldo ou final."""
        return f"{self.owner_id}:{self.pk}"


class FinanceBill(OwnedModel):
    """Fatura fechada de um cartão. O total é sempre o ``totalAmount`` do provedor."""

    provider_id = models.CharField("id no provedor", max_length=PROVIDER_ID_LENGTH)
    account = models.ForeignKey(
        FinanceAccount, on_delete=models.CASCADE, related_name="bills", verbose_name="cartão"
    )
    due_date = models.DateField("vencimento")
    closing_date = models.DateField("fechamento", null=True, blank=True)
    total_amount = models.DecimalField("total", max_digits=14, decimal_places=2)
    minimum_payment = models.DecimalField(
        "pagamento mínimo", max_digits=14, decimal_places=2, null=True, blank=True
    )
    allows_installments = models.BooleanField("permite parcelar", null=True, blank=True)
    payments = models.JSONField("pagamentos", default=list, blank=True)
    finance_charges = models.JSONField("encargos", default=list, blank=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "fatura"
        verbose_name_plural = "faturas"
        ordering = ("-due_date", "-id")  # type: ignore[assignment]  # base: um campo só
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "provider_id"], name="finances_bill_owner_provider_unique"
            )
        ]
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "account", "-due_date"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem valores."""
        return f"{self.owner_id}:{self.pk}"

    def clean(self) -> None:
        """Confere se a fatura é do mesmo dono do cartão."""
        super().clean()
        if self.account.owner_id != self.owner_id:
            raise ValidationError("A fatura precisa ser do mesmo dono do cartão.")


class FinanceTransaction(OwnedModel):
    """Um lançamento do extrato, com o sinal que o provedor mandou."""

    class TransactionType(models.TextChoices):
        """Tipo do provedor."""

        CREDIT = "CREDIT", "Crédito"
        DEBIT = "DEBIT", "Débito"

    class Status(models.TextChoices):
        """Situação no banco."""

        POSTED = "POSTED", "Lançado"
        PENDING = "PENDING", "Pendente"

    provider_id = models.CharField("id no provedor", max_length=PROVIDER_ID_LENGTH)
    account = models.ForeignKey(
        FinanceAccount,
        on_delete=models.CASCADE,
        related_name="transactions",
        verbose_name="conta",
    )
    # Apagar uma fatura não apaga lançamentos: só desfaz o agrupamento.
    bill = models.ForeignKey(
        FinanceBill,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
        verbose_name="fatura",
    )
    description = models.CharField("descrição", max_length=DESCRIPTION_LENGTH, blank=True)
    amount = models.DecimalField("valor", max_digits=14, decimal_places=2)
    transaction_type = models.CharField("tipo", max_length=6, choices=TransactionType)
    status = models.CharField("situação", max_length=7, choices=Status)
    date = models.DateField("data")
    category = models.CharField("categoria", max_length=CATEGORY_LENGTH, blank=True)
    payment_method = models.CharField("meio", max_length=PAYMENT_METHOD_LENGTH, blank=True)
    installment_number = models.PositiveIntegerField("parcela", null=True, blank=True)
    total_installments = models.PositiveIntegerField("total de parcelas", null=True, blank=True)
    purchase_date = models.DateField("data da compra", null=True, blank=True)
    card_last4 = models.CharField(  # noqa: DJ001 - nulo quando não é de cartão (§10.2)
        "final do cartão", max_length=CARD_DIGITS, null=True, blank=True
    )
    bill_forecast_date = models.DateField("fatura prevista", null=True, blank=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "lançamento"
        verbose_name_plural = "lançamentos"
        ordering = ("-date", "-id")  # type: ignore[assignment]  # base: um campo só
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "provider_id"],
                name="finances_transaction_owner_provider_unique",
            )
        ]
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "account", "-date"]),
            models.Index(fields=["owner", "bill"]),
            models.Index(fields=["owner", "status"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem descrição, valor ou final."""
        return f"{self.owner_id}:{self.pk}"

    def clean(self) -> None:
        """Confere o dono da conta e da fatura, e a conta da fatura."""
        super().clean()
        if self.account.owner_id != self.owner_id:
            raise ValidationError("O lançamento precisa ser do mesmo dono da conta.")
        if self.bill is not None and (
            self.bill.owner_id != self.owner_id or self.bill.account_id != self.account_id
        ):
            raise ValidationError("A fatura precisa ser da mesma conta e do mesmo dono.")


def _money_field(verbose_name: str) -> _OptionalDecimal:
    """Um valor que o provedor pode não informar."""
    return models.DecimalField(verbose_name, max_digits=14, decimal_places=2, null=True, blank=True)


def _rate_field(verbose_name: str) -> _OptionalDecimal:
    """Uma taxa, com as casas que o provedor manda."""
    return models.DecimalField(verbose_name, max_digits=16, decimal_places=8, null=True, blank=True)


class FinanceInvestment(OwnedModel):
    """Uma posição de investimento, como o banco a informa (RF24.14).

    ``balance`` é o valor líquido e ``amount_gross`` o bruto. Sem nome do titular, CNPJ do
    emissor, código, ISIN, número nem metadados.
    """

    provider_id = models.CharField("id no provedor", max_length=PROVIDER_ID_LENGTH)
    name = models.CharField("nome", max_length=NAME_LENGTH, blank=True)
    investment_type = models.CharField("tipo", max_length=SHORT_LENGTH)
    subtype = models.CharField("subtipo", max_length=SHORT_LENGTH, blank=True)
    status = models.CharField("situação", max_length=SHORT_LENGTH, blank=True)
    currency = models.CharField("moeda", max_length=3, default="BRL")
    amount_original = _money_field("valor aplicado")
    amount_gross = _money_field("valor bruto")
    income_tax = _money_field("imposto de renda")
    financial_tax = _money_field("IOF")
    balance = models.DecimalField("valor líquido", max_digits=14, decimal_places=2)
    amount_withdrawal = _money_field("disponível para saque")
    amount_profit = _money_field("rendimento informado")
    quantity = models.DecimalField(
        "quantidade", max_digits=24, decimal_places=8, null=True, blank=True
    )
    unit_value = models.DecimalField(
        "valor da cota", max_digits=20, decimal_places=8, null=True, blank=True
    )
    issuer = models.CharField("emissor", max_length=NAME_LENGTH, blank=True)
    rate = _rate_field("taxa sobre o indexador")
    rate_type = models.CharField("indexador", max_length=SHORT_LENGTH, blank=True)
    rate_periodicity = models.CharField("periodicidade", max_length=SHORT_LENGTH, blank=True)
    fixed_annual_rate = _rate_field("taxa fixa ao ano")
    reference_date = models.DateField("data de referência", null=True, blank=True)
    issue_date = models.DateField("emissão", null=True, blank=True)
    purchase_date = models.DateField("aplicação", null=True, blank=True)
    due_date = models.DateField("vencimento", null=True, blank=True)
    grace_period_date = models.DateField("carência", null=True, blank=True)
    is_active = models.BooleanField("ativa", default=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "investimento"
        verbose_name_plural = "investimentos"
        ordering = ("-is_active", "-balance", "name", "id")  # type: ignore[assignment]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "provider_id"],
                name="finances_investment_owner_provider_unique",
            )
        ]
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "status"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem nome ou valores."""
        return f"{self.owner_id}:{self.pk}"


class FinanceLoan(OwnedModel):
    """Um contrato de empréstimo ou financiamento (RF24.15).

    Sem número do contrato, IPOC, CNPJ consignante, garantias, pagamentos ou encargos.
    """

    provider_id = models.CharField("id no provedor", max_length=PROVIDER_ID_LENGTH)
    product_name = models.CharField("produto", max_length=NAME_LENGTH, blank=True)
    loan_type = models.CharField("modalidade", max_length=CODE_LENGTH, blank=True)
    kind = models.CharField("espécie", max_length=SHORT_LENGTH, blank=True)
    currency = models.CharField("moeda", max_length=3, default="BRL")
    contract_amount = _money_field("valor contratado")
    outstanding_balance = _money_field("saldo devedor")
    total_remaining_amount = _money_field("total restante")
    next_installment_amount = _money_field("próxima parcela")
    cet = _rate_field("custo efetivo total")
    interest_rate = _rate_field("taxa de juros")
    interest_rate_type = models.CharField("pré ou pós", max_length=SHORT_LENGTH, blank=True)
    interest_rate_periodicity = models.CharField(
        "periodicidade da taxa", max_length=SHORT_LENGTH, blank=True
    )
    installment_periodicity = models.CharField(
        "periodicidade das parcelas", max_length=SHORT_LENGTH, blank=True
    )
    contract_date = models.DateField("contratação", null=True, blank=True)
    due_date = models.DateField("vencimento", null=True, blank=True)
    first_installment_due_date = models.DateField("primeira parcela", null=True, blank=True)
    settlement_date = models.DateField("liquidação", null=True, blank=True)
    total_installments = models.PositiveIntegerField("parcelas", null=True, blank=True)
    paid_installments = models.PositiveIntegerField("pagas", null=True, blank=True)
    due_installments = models.PositiveIntegerField("a vencer", null=True, blank=True)
    past_due_installments = models.PositiveIntegerField("em atraso", null=True, blank=True)
    remaining_installments = models.PositiveIntegerField("restantes", null=True, blank=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "empréstimo"
        verbose_name_plural = "empréstimos"
        ordering = ("-contract_date", "-id")  # type: ignore[assignment]  # base: um campo só
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "provider_id"], name="finances_loan_owner_provider_unique"
            )
        ]
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "kind"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem produto ou valores."""
        return f"{self.owner_id}:{self.pk}"


class FinanceSyncState(OwnedModel):
    """Situação da sincronização: só estado e contagens, sem payload."""

    class Status(models.TextChoices):
        """Resultado da última tentativa."""

        OK = "OK", "Concluída"
        ERROR = "ERROR", "Falhou"
        RUNNING = "RUNNING", "Em andamento"

    last_attempt_at = models.DateTimeField("última tentativa", null=True, blank=True)
    last_success_at = models.DateTimeField("último sucesso", null=True, blank=True)
    status = models.CharField("situação", max_length=7, choices=Status, blank=True)
    error_code = models.CharField("código do erro", max_length=SHORT_LENGTH, blank=True)
    accounts_count = models.PositiveIntegerField("contas", default=0)
    transactions_count = models.PositiveIntegerField("lançamentos", default=0)
    bills_count = models.PositiveIntegerField("faturas", default=0)
    investments_count = models.PositiveIntegerField("investimentos", default=0)
    loans_count = models.PositiveIntegerField("empréstimos", default=0)

    class Meta(OwnedModel.Meta):
        verbose_name = "estado da sincronização"
        verbose_name_plural = "estados da sincronização"
        constraints = [
            models.UniqueConstraint(fields=["owner"], name="finances_sync_state_owner_unique")
        ]

    def __str__(self) -> str:
        """Identificadores só."""
        return f"{self.owner_id}:{self.pk}"
