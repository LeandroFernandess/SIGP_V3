"""Entrada e saída dos endpoints de seções (PRD §11.2)."""

from typing import Any

from rest_framework import serializers

#: Folga sobre o catálogo, só para limitar o tamanho do pedido.
MAX_KEYS = 50


class SectionSerializer(serializers.Serializer[Any]):
    """Uma seção do catálogo, vista por quem está logado."""

    key = serializers.CharField(read_only=True)
    # ``label`` é o nome do campo no contrato e esconde o atributo do DRF.
    label = serializers.CharField(read_only=True)  # type: ignore[assignment]
    description = serializers.CharField(read_only=True)
    icon = serializers.CharField(read_only=True, help_text="Nome do ícone SVG da SPA.")
    path = serializers.CharField(read_only=True, help_text="Rota da SPA.")
    available = serializers.BooleanField(read_only=True)
    enabled = serializers.BooleanField(read_only=True)


class SectionListSerializer(serializers.Serializer[Any]):
    """O catálogo inteiro, na ordem da sidebar."""

    onboarding_completed = serializers.BooleanField(read_only=True)
    sections = SectionSerializer(many=True, read_only=True)


class KeyListField(serializers.ListField):
    """Lista de chaves; um texto sozinho vale como lista de um."""

    def to_internal_value(self, data: Any) -> Any:
        """Aceita ``"todos"`` como ``["todos"]``."""
        return super().to_internal_value([data] if isinstance(data, str) else data)


def _key_field() -> serializers.CharField:
    return serializers.CharField(max_length=32)


class SectionsUpdateSerializer(serializers.Serializer[Any]):
    """O conjunto completo de seções ativas. A validade das chaves é do serviço."""

    enabled = serializers.ListField(
        child=_key_field(),
        max_length=MAX_KEYS,
        help_text="Todas as seções que devem ficar ativas.",
    )
    confirm_delete = KeyListField(
        child=_key_field(),
        max_length=MAX_KEYS,
        required=False,
        help_text="Seções desativadas agora cujos dados podem ser apagados.",
    )


class SectionImpactSerializer(serializers.Serializer[Any]):
    """O que a desativação apagaria."""

    key = serializers.CharField(read_only=True)
    # ``label`` é o nome do campo no contrato e esconde o atributo do DRF.
    label = serializers.CharField(read_only=True)  # type: ignore[assignment]
    has_data = serializers.BooleanField(read_only=True)
    records = serializers.IntegerField(read_only=True)
    files = serializers.IntegerField(read_only=True)
    size_bytes = serializers.IntegerField(read_only=True)
    details = serializers.ListField(
        child=serializers.CharField(), read_only=True, help_text="Linhas prontas para exibir."
    )
