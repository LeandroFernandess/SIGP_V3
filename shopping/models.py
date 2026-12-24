"""Itens de compra (PRD RF08 e §10.2). Dados privados: sem ``admin.py`` (RF23)."""

from django.db import models

from base.models import OwnedModel


class ShoppingItem(OwnedModel):
    """Um item a comprar."""

    class Category(models.TextChoices):
        """Onde o item entra. A ordem daqui é a do agrupamento na lista."""

        FOOD = "food", "Alimentos"
        DRINKS = "drinks", "Bebidas"
        CLEANING = "cleaning", "Limpeza"
        HYGIENE = "hygiene", "Higiene"
        PHARMACY = "pharmacy", "Farmácia"
        CLOTHING = "clothing", "Vestuário"
        ELECTRONICS = "electronics", "Eletrônicos"
        PETS = "pets", "Animais"
        OTHER = "other", "Outros"

    name = models.CharField("item", max_length=100)
    quantity = models.PositiveIntegerField("quantidade", default=1)
    category = models.CharField(
        "categoria", max_length=12, choices=Category, default=Category.OTHER
    )
    is_purchased = models.BooleanField("comprado", default=False)

    class Meta(OwnedModel.Meta):
        verbose_name = "item de compra"
        verbose_name_plural = "itens de compra"
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "is_purchased"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1), name="shopping_item_quantity_min"
            )
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"
