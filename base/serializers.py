"""Serializers compartilhados pelas apps de domínio (PRD §11.2)."""

from typing import Any

from django.db import models
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from base.validators import http_url_validator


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


@extend_schema_field(OpenApiTypes.URI)
class HttpUrlField(serializers.CharField):
    """Endereço que começa com ``http://`` ou ``https://``.

    Não é o ``URLField`` do DRF, que também aceita ``ftp``.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Aplica o validador de ``http`` e ``https``."""
        kwargs.setdefault("validators", [http_url_validator])
        super().__init__(**kwargs)


class IntegerChoiceSerializer(serializers.Serializer[Any]):
    """Como :class:`ChoiceSerializer`, para escolhas gravadas como número."""

    value = serializers.IntegerField(read_only=True)
    label = serializers.CharField(read_only=True)  # type: ignore[assignment]


def integer_choice_items(choices: type[models.IntegerChoices]) -> list[dict[str, Any]]:
    """Os pares de um ``IntegerChoices``, na ordem em que foram declarados."""
    return [{"value": value, "label": str(label)} for value, label in choices.choices]
