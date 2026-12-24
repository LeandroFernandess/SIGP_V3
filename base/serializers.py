"""Serializers compartilhados pelas apps de domínio (PRD §11.2)."""

from typing import Any

from django.db import models
from rest_framework import serializers


class ChoiceSerializer(serializers.Serializer[Any]):
    """Uma escolha fixa: o valor gravado e o rótulo em português.

    A tela monta os seletores com isto, sem repetir a lista de rótulos.
    """

    value = serializers.CharField(read_only=True)
    # ``label`` é o nome do campo no contrato e esconde o atributo do DRF.
    label = serializers.CharField(read_only=True)  # type: ignore[assignment]


def choice_items(choices: type[models.TextChoices]) -> list[dict[str, str]]:
    """Os pares de um ``TextChoices``, na ordem em que foram declarados."""
    return [{"value": value, "label": str(label)} for value, label in choices.choices]
