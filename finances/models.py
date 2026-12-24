"""Espelho local do Open Finance (PRD RF24 e §10.2).

Só o que a tela precisa: nunca CPF, nome do titular, número completo de conta ou cartão
nem dados de pagador ou recebedor (RF24.11). Sem ``admin.py`` (RF23.3, CA-24.16).

Valores guardam o sinal e o tipo que o provedor manda (RF24.9); a tela é que os
apresenta como entrada ou saída.
"""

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

    class Meta(OwnedModel.Meta):
        verbose_name = "estado da sincronização"
        verbose_name_plural = "estados da sincronização"
        constraints = [
            models.UniqueConstraint(fields=["owner"], name="finances_sync_state_owner_unique")
        ]

    def __str__(self) -> str:
        """Identificadores só."""
        return f"{self.owner_id}:{self.pk}"
