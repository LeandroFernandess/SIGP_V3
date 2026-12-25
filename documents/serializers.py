"""Entrada e saída de ``/api/v1/documents/`` (PRD §11.2 e §15.4)."""

from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from base.files import FileValidator
from base.serializers import ChoiceSerializer
from documents import services
from documents.models import Document

#: Tamanho do texto de busca, o do nome.
SEARCH_MAX_LENGTH = 200


class DocumentSerializer(serializers.ModelSerializer[Document]):
    """Um documento. O arquivo entra, mas nunca sai: o download é por ``download/``."""

    # Declarado à mão: o ``ModelSerializer`` herdaria o limite de 150 do caminho e
    # recusaria um nome original longo, que só é guardado à parte.
    file = serializers.FileField(
        write_only=True,
        required=False,
        validators=[FileValidator("document")],
        help_text="PDF, imagem, DOCX, XLSX, XLS, ODS ou CSV de até 10 MB. Ao editar, "
        "enviar um arquivo substitui o atual.",
    )
    category_label = serializers.CharField(source="get_category_display", read_only=True)
    file_kind = serializers.SerializerMethodField(help_text="Família do arquivo, para o ícone.")
    file_kind_label = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = (
            "id",
            "name",
            "category",
            "category_label",
            "description",
            "file",
            "original_filename",
            "content_type",
            "size_bytes",
            "file_kind",
            "file_kind_label",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "original_filename",
            "content_type",
            "size_bytes",
            "created_at",
            "updated_at",
        )

    @extend_schema_field(
        {"type": "string", "enum": [value for value, _ in services.FileKind.choices]}
    )
    def get_file_kind(self, document: Document) -> str:
        """``pdf``, ``image``, ``spreadsheet`` ou ``document``."""
        return services.file_kind(document.file.name)

    def get_file_kind_label(self, document: Document) -> str:
        """PDF, Imagem, Planilha ou Documento."""
        return services.file_kind(document.file.name).label


class DocumentCreateSerializer(DocumentSerializer):
    """O envio: o arquivo é obrigatório."""

    file = serializers.FileField(
        write_only=True,
        validators=[FileValidator("document")],
        help_text="PDF, imagem, DOCX, XLSX, XLS, ODS ou CSV de até 10 MB.",
    )


class DocumentFilterSerializer(serializers.Serializer[Any]):
    """Parâmetros de busca da listagem."""

    category = serializers.ChoiceField(
        choices=Document.Category.choices, required=False, help_text="Sem o parâmetro, todas."
    )
    search = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=SEARCH_MAX_LENGTH,
        help_text="Parte do nome, sem diferenciar maiúsculas.",
    )


class DocumentOptionsSerializer(serializers.Serializer[Any]):
    """Categorias, na ordem de exibição."""

    categories = ChoiceSerializer(many=True, read_only=True)
