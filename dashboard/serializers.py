"""Saída de ``/api/v1/dashboard/``."""

from typing import Any

from rest_framework import serializers


class DashboardCardSerializer(serializers.Serializer[Any]):
    """O cartão de uma seção ativa."""

    key = serializers.CharField(read_only=True)
    # ``label`` é o nome do campo no contrato e esconde o atributo do DRF.
    label = serializers.CharField(read_only=True)  # type: ignore[assignment]
    icon = serializers.CharField(read_only=True, help_text="Nome do ícone SVG da SPA.")
    path = serializers.CharField(read_only=True, help_text="Rota da SPA.")
    count = serializers.IntegerField(
        read_only=True,
        allow_null=True,
        help_text="O número do resumo; nulo quando o resumo não é uma contagem.",
    )
    summary = serializers.CharField(read_only=True, help_text="Linha pronta para exibir.")


class DashboardSerializer(serializers.Serializer[Any]):
    """Os cartões, na ordem do catálogo."""

    cards = DashboardCardSerializer(many=True, read_only=True)
