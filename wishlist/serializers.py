"""Entrada e saída de ``/api/v1/wishlist/`` (PRD §11.2)."""

from decimal import Decimal
from typing import Any

from django.db import models
from rest_framework import serializers

from base.serializers import ChoiceSerializer, HttpUrlField, IntegerChoiceSerializer
from wishlist.models import LINK_MAX_LENGTH, WishlistItem


class WishlistOrdering(models.TextChoices):
    """Ordens da listagem (não é gravado): valor da API e rótulo em português."""

    PRIORITY = "priority", "Prioridade"
    PRICE = "price", "Menor preço"
    PRICE_DESC = "-price", "Maior preço"


class WishlistItemSerializer(serializers.ModelSerializer[WishlistItem]):
    """Um desejo. O preço vai e volta como texto decimal, nunca como ``float``."""

    link = HttpUrlField(max_length=LINK_MAX_LENGTH, required=False, allow_blank=True)
    estimated_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0"),
        required=False,
        allow_null=True,
    )
    priority_label = serializers.CharField(source="get_priority_display", read_only=True)

    class Meta:
        model = WishlistItem
        fields = (
            "id",
            "title",
            "description",
            "link",
            "estimated_price",
            "priority",
            "priority_label",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("created_at", "updated_at")


class WishlistFilterSerializer(serializers.Serializer[Any]):
    """Parâmetros da listagem."""

    ordering = serializers.ChoiceField(
        choices=WishlistOrdering.choices,
        required=False,
        help_text="Sem o parâmetro, por prioridade e título.",
    )


class WishlistSummarySerializer(serializers.Serializer[Any]):
    """A soma dos preços de todos os desejos do usuário."""

    # Sem teto de dígitos: a soma pode passar do tamanho de um preço.
    total = serializers.DecimalField(max_digits=None, decimal_places=2, read_only=True)
    count = serializers.IntegerField(read_only=True)
    priced = serializers.IntegerField(read_only=True, help_text="Quantos têm preço.")


class WishlistOptionsSerializer(serializers.Serializer[Any]):
    """Prioridades e ordens, na ordem de exibição."""

    priorities = IntegerChoiceSerializer(many=True, read_only=True)
    orderings = ChoiceSerializer(many=True, read_only=True)
