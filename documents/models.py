"""Documentos (PRD RF11 e §10.2). Dados privados: sem ``admin.py`` (RF23)."""

from django.db import models

from base.files import FileValidator, UploadTo
from base.models import OwnedModel

#: Limite da descrição, o mesmo das outras seções.
DESCRIPTION_MAX_LENGTH = 2000

#: Nome do arquivo como a pessoa o enviou, só para mostrar e para o download.
ORIGINAL_NAME_MAX_LENGTH = 255


class Document(OwnedModel):
    """Um arquivo privado da pessoa, com os dados para encontrá-lo depois."""

    class Category(models.TextChoices):
        """Assunto do documento (D-13), na ordem da tela."""

        PERSONAL = "personal", "Pessoal"
        PROFESSIONAL = "professional", "Profissional"
        GOVERNMENT = "government", "Governo"
        PROPERTY = "property", "Imóvel"
        VEHICLE = "vehicle", "Veículo"
        FINANCIAL = "financial", "Financeiro"
        HEALTH = "health", "Saúde"
        EDUCATION = "education", "Educação"
        OTHER = "other", "Outros"

    name = models.CharField("nome", max_length=200)
    category = models.CharField(
        "categoria", max_length=12, choices=Category, default=Category.OTHER
    )
    description = models.TextField("descrição", max_length=DESCRIPTION_MAX_LENGTH, blank=True)
    file = models.FileField(
        "arquivo",
        upload_to=UploadTo("documents"),
        max_length=150,
        validators=[FileValidator("document")],
    )
    original_filename = models.CharField("nome original", max_length=ORIGINAL_NAME_MAX_LENGTH)
    content_type = models.CharField("tipo do conteúdo", max_length=100)
    size_bytes = models.PositiveIntegerField("tamanho em bytes")

    class Meta(OwnedModel.Meta):
        verbose_name = "documento"
        verbose_name_plural = "documentos"
        # O desempate por ``id`` mantém a paginação estável.
        ordering = ("-created_at", "-id")  # type: ignore[assignment]  # base: um campo só
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "category"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"
