"""Entrada e saída de ``/api/v1/bookmarks/`` (PRD §11.2)."""

from typing import Any

from rest_framework import serializers

from base.serializers import ChoiceSerializer, HttpUrlField
from bookmarks.models import URL_MAX_LENGTH, Bookmark


class BookmarkSerializer(serializers.ModelSerializer[Bookmark]):
    """Um link."""

    url = HttpUrlField(max_length=URL_MAX_LENGTH)
    category_label = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = Bookmark
        fields = (
            "id",
            "title",
            "url",
            "category",
            "category_label",
            "description",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("created_at", "updated_at")


class BookmarkFilterSerializer(serializers.Serializer[Any]):
    """Parâmetros de busca da listagem."""

    category = serializers.ChoiceField(
        choices=Bookmark.Category.choices, required=False, help_text="Sem o parâmetro, todas."
    )


class BookmarkOptionsSerializer(serializers.Serializer[Any]):
    """Categorias, na ordem de exibição."""

    categories = ChoiceSerializer(many=True, read_only=True)
