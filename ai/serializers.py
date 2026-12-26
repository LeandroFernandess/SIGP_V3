"""Entrada e saída de ``/api/v1/ai/``."""

from typing import Any

from django.conf import settings
from rest_framework import serializers

from ai.exceptions import AIDisabled


class AIStatusSerializer(serializers.Serializer[Any]):
    """O que está ligado no servidor e o que a pessoa aceitou."""

    ai_enabled = serializers.BooleanField(read_only=True)
    health_ai_enabled = serializers.BooleanField(
        read_only=True, help_text="Já considera AI_ENABLED."
    )
    ai_consented = serializers.BooleanField(read_only=True)
    health_ai_consented = serializers.BooleanField(read_only=True)


class ConsentsSerializer(serializers.Serializer[Any]):
    """As escolhas a gravar; o que não vier fica como está."""

    ai = serializers.BooleanField(required=False, help_text="Usar a IA.")
    health_ai = serializers.BooleanField(
        required=False, help_text="Enviar laudos (dados de saúde) para leitura."
    )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Não se aceita recurso desligado; o consentimento de saúde depende do de IA.

        Raises:
            AIDisabled: aceite com o recurso desligado; nada é gravado.

        """
        health_enabled = settings.AI_ENABLED and settings.HEALTH_AI_ENABLED
        if (attrs.get("ai") and not settings.AI_ENABLED) or (
            attrs.get("health_ai") and not health_enabled
        ):
            raise AIDisabled
        ai = attrs.get("ai", self.context["user"].ai_consented_at is not None)
        if attrs.get("health_ai") and not ai:
            raise serializers.ValidationError(
                {"health_ai": ["Aceite o uso da IA antes da leitura de laudos."]}
            )
        return attrs
