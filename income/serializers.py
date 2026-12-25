"""Entrada e saída de ``/api/v1/income/salary/`` (PRD §11.2)."""

from decimal import Decimal
from typing import Any

from rest_framework import serializers

#: O ``min_value`` do DRF falaria "maior ou igual a 0,01"; o salário precisa ser > 0.
POSITIVE_AMOUNT_MESSAGE = "Informe um valor maior que zero."


class SalaryUpdateSerializer(serializers.Serializer[Any]):
    """O salário enviado pelo cliente; o ``PUT`` grava o valor informado."""

    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        error_messages={"min_value": POSITIVE_AMOUNT_MESSAGE},
        help_text='Salário mensal em reais, como texto decimal (ex.: "4250.50").',
    )


class SalarySerializer(serializers.Serializer[Any]):
    """O salário gravado; ``amount`` nulo enquanto não houver (RF09)."""

    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, allow_null=True, read_only=True
    )
    updated_at = serializers.DateTimeField(allow_null=True, read_only=True)
