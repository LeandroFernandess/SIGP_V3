"""Entrada e saída de ``/api/v1/shopping/`` (PRD §11.2)."""

from typing import Any

from rest_framework import serializers

from base.serializers import ChoiceSerializer
from shopping.models import ShoppingItem

#: O maior inteiro que a coluna ``integer`` do PostgreSQL guarda.
MAX_QUANTITY = 2_147_483_647


class ShoppingItemSerializer(serializers.ModelSerializer[ShoppingItem]):
    """Um item. A compra muda só pelas ações ``purchase`` e ``unpurchase``."""

    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QUANTITY, required=False)
    category_label = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = ShoppingItem
        fields = (
            "id",
            "name",
            "quantity",
            "category",
            "category_label",
            "is_purchased",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("is_purchased", "created_at", "updated_at")


class ShoppingCountersSerializer(serializers.Serializer[Any]):
    """Totais dos itens do usuário."""

    total = serializers.IntegerField(read_only=True)
    pending = serializers.IntegerField(read_only=True)
    purchased = serializers.IntegerField(read_only=True)


class ShoppingOptionsSerializer(serializers.Serializer[Any]):
    """Categorias, na ordem do agrupamento."""

    categories = ChoiceSerializer(many=True, read_only=True)


class ClearPurchasedSerializer(serializers.Serializer[Any]):
    """Quantos itens comprados foram apagados."""

    removed = serializers.IntegerField(read_only=True)
