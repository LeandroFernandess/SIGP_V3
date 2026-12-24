"""Entrada e saída de ``/api/v1/finances/`` (PRD §11.2).

Valores saem como texto decimal e com o sinal original; a tela é que apresenta entrada
ou saída. Códigos vêm com o rótulo em português.
"""

from typing import Any

from rest_framework import serializers

from finances.models import (
    FinanceAccount,
    FinanceBill,
    FinanceSyncState,
    FinanceTransaction,
)

#: Teto de um ``bigint``: acima disso o filtro nem chega ao banco.
MAX_ID = 2**63 - 1
SEARCH_MAX_LENGTH = 100


def _money(**extra: Any) -> serializers.DecimalField:
    return serializers.DecimalField(max_digits=16, decimal_places=2, read_only=True, **extra)


class AccountSerializer(serializers.Serializer[Any]):
    """Uma conta ou cartão, com o que a tela calcula."""

    id = serializers.IntegerField(read_only=True)
    account_type = serializers.ChoiceField(
        choices=FinanceAccount.AccountType.choices, read_only=True
    )
    account_type_label = serializers.CharField(read_only=True)
    subtype = serializers.CharField(read_only=True)
    subtype_label = serializers.CharField(read_only=True)
    name = serializers.CharField(read_only=True)
    number_last4 = serializers.CharField(read_only=True, help_text="Só os 4 últimos dígitos.")
    balance = _money(help_text="Saldo da conta ou saldo devedor do cartão.")
    currency = serializers.CharField(read_only=True)
    credit_brand = serializers.CharField(read_only=True)
    credit_level = serializers.CharField(read_only=True)
    credit_limit = _money(allow_null=True)
    used_credit_limit = _money(allow_null=True)
    available_credit_limit = _money(allow_null=True)
    minimum_payment = _money(allow_null=True)
    balance_due_date = serializers.DateField(read_only=True, allow_null=True)
    is_active = serializers.BooleanField(read_only=True)
    inactive_note = serializers.CharField(read_only=True, help_text="Vazio se estiver ativo.")
    open_bill_estimate = _money(
        allow_null=True, help_text="Fatura aberta estimada; nula em conta bancária."
    )
    open_bill_note = serializers.CharField(read_only=True)
    card_finals = serializers.ListField(
        child=serializers.CharField(),
        read_only=True,
        help_text="Finais de cartão vistos nos lançamentos.",
    )


class AccountRefSerializer(serializers.Serializer[Any]):
    """O bastante para identificar a conta de um registro."""

    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(read_only=True)
    account_type = serializers.ChoiceField(
        choices=FinanceAccount.AccountType.choices, read_only=True
    )
    number_last4 = serializers.CharField(read_only=True)


class TransactionSerializer(serializers.ModelSerializer[FinanceTransaction]):
    """Um lançamento, com o sinal e o tipo que o provedor mandou."""

    account = AccountRefSerializer(read_only=True)
    has_bill = serializers.SerializerMethodField()
    transaction_type_label = serializers.CharField(
        source="get_transaction_type_display", read_only=True
    )
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = FinanceTransaction
        fields = (
            "id",
            "date",
            "description",
            "amount",
            "transaction_type",
            "transaction_type_label",
            "status",
            "status_label",
            "category",
            "payment_method",
            "installment_number",
            "total_installments",
            "purchase_date",
            "card_last4",
            "bill_forecast_date",
            "has_bill",
            "account",
        )
        read_only_fields = fields

    def get_has_bill(self, obj: FinanceTransaction) -> bool:
        """Se o lançamento está numa fatura fechada do espelho."""
        return obj.bill_id is not None


class BillPaymentSerializer(serializers.Serializer[Any]):
    """Um pagamento de fatura, como o banco informou."""

    value_type = serializers.CharField(
        source="valueType", read_only=True, default=None, allow_null=True
    )
    payment_date = serializers.DateField(
        source="paymentDate", read_only=True, default=None, allow_null=True
    )
    payment_mode = serializers.CharField(
        source="paymentMode", read_only=True, default=None, allow_null=True
    )
    amount = serializers.CharField(read_only=True, default=None, allow_null=True)
    currency_code = serializers.CharField(
        source="currencyCode", read_only=True, default=None, allow_null=True
    )


class BillChargeSerializer(serializers.Serializer[Any]):
    """Um encargo da fatura."""

    type = serializers.CharField(read_only=True, default=None, allow_null=True)
    amount = serializers.CharField(read_only=True, default=None, allow_null=True)
    currency_code = serializers.CharField(
        source="currencyCode", read_only=True, default=None, allow_null=True
    )


class BillSerializer(serializers.ModelSerializer[FinanceBill]):
    """Uma fatura fechada. ``total_amount`` é o do provedor, nunca a soma."""

    account = AccountRefSerializer(read_only=True)
    payments = BillPaymentSerializer(many=True, read_only=True)
    finance_charges = BillChargeSerializer(many=True, read_only=True)
    transactions_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = FinanceBill
        fields: tuple[str, ...] = (
            "id",
            "account",
            "due_date",
            "closing_date",
            "total_amount",
            "minimum_payment",
            "allows_installments",
            "payments",
            "finance_charges",
            "transactions_count",
        )
        read_only_fields = fields


class BillDetailSerializer(BillSerializer):
    """A fatura com os lançamentos agrupados nela."""

    transactions = TransactionSerializer(many=True, read_only=True)

    class Meta(BillSerializer.Meta):
        fields = (*BillSerializer.Meta.fields, "transactions")
        read_only_fields = fields


class InstallmentSerializer(serializers.Serializer[Any]):
    """Uma parcela encontrada."""

    number = serializers.IntegerField(read_only=True)
    date = serializers.DateField(read_only=True)
    amount = _money()
    status = serializers.ChoiceField(choices=FinanceTransaction.Status.choices, read_only=True)
    status_label = serializers.CharField(read_only=True)
    is_forecast = serializers.BooleanField(read_only=True, help_text="Parcela prevista.")


class InstallmentGroupSerializer(serializers.Serializer[Any]):
    """Um agrupamento **provável** de compra parcelada."""

    id = serializers.IntegerField(read_only=True)
    description = serializers.CharField(read_only=True)
    account = AccountRefSerializer(read_only=True)
    card_last4 = serializers.CharField(read_only=True, allow_null=True)
    total_installments = serializers.IntegerField(read_only=True)
    amount = _money(help_text="Valor da parcela.")
    purchase_date = serializers.DateField(read_only=True, allow_null=True)
    found = serializers.IntegerField(read_only=True, help_text="Parcelas encontradas.")
    paid = serializers.IntegerField(read_only=True, help_text="Última parcela lançada.")
    remaining = serializers.IntegerField(read_only=True)
    next_dates = serializers.ListField(child=serializers.DateField(), read_only=True)
    installments = InstallmentSerializer(many=True, read_only=True)


class SyncStateSerializer(serializers.Serializer[Any]):
    """Situação da sincronização; nula antes da primeira."""

    status = serializers.ChoiceField(
        choices=FinanceSyncState.Status.choices, read_only=True, allow_null=True
    )
    status_label = serializers.CharField(read_only=True, allow_null=True)
    last_attempt_at = serializers.DateTimeField(read_only=True, allow_null=True)
    last_success_at = serializers.DateTimeField(read_only=True, allow_null=True)
    error_code = serializers.CharField(read_only=True)
    error_message = serializers.CharField(read_only=True)
    accounts_count = serializers.IntegerField(read_only=True)
    transactions_count = serializers.IntegerField(read_only=True)
    bills_count = serializers.IntegerField(read_only=True)


class DueDateSerializer(serializers.Serializer[Any]):
    """Um vencimento à frente."""

    kind = serializers.ChoiceField(choices=("bill", "card"), read_only=True)
    account_id = serializers.IntegerField(read_only=True)
    account_name = serializers.CharField(read_only=True)
    number_last4 = serializers.CharField(read_only=True)
    due_date = serializers.DateField(read_only=True)
    amount = _money(allow_null=True, help_text="Total da fatura fechada; nulo no cartão.")
    bill_id = serializers.IntegerField(read_only=True, allow_null=True)


class SummarySerializer(serializers.Serializer[Any]):
    """A Visão geral."""

    sync = SyncStateSerializer(read_only=True)
    bank_balance_total = _money()
    bank_accounts = AccountSerializer(many=True, read_only=True)
    cards = AccountSerializer(many=True, read_only=True)
    upcoming_due = DueDateSerializer(many=True, read_only=True)


class TransactionFilterSerializer(serializers.Serializer[Any]):
    """Filtros do extrato."""

    account = serializers.IntegerField(required=False, min_value=1, max_value=MAX_ID)
    to = serializers.DateField(required=False, help_text="Último dia do período.")
    search = serializers.CharField(required=False, allow_blank=True, max_length=SEARCH_MAX_LENGTH)
    status = serializers.ChoiceField(choices=FinanceTransaction.Status.choices, required=False)
    card_last4 = serializers.RegexField(
        r"^[0-9]{4}$", required=False, error_messages={"invalid": "Informe 4 dígitos."}
    )

    def get_fields(self) -> dict[str, serializers.Field[Any, Any, Any, Any]]:
        """``from`` é palavra reservada do Python e não pode ser atributo."""
        fields = super().get_fields()
        fields["from"] = serializers.DateField(required=False, help_text="Primeiro dia.")
        return fields

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """O fim não vem antes do começo."""
        start, end = attrs.get("from"), attrs.get("to")
        if start and end and end < start:
            raise serializers.ValidationError(
                {"to": "A data final precisa ser igual ou posterior à inicial."}
            )
        return attrs


class BillFilterSerializer(serializers.Serializer[Any]):
    """Filtro das faturas."""

    account = serializers.IntegerField(required=False, min_value=1, max_value=MAX_ID)
