"""Links úteis (PRD RF12 e §10.2). Dados privados: sem ``admin.py`` (RF23)."""

from django.db import models

from base.models import OwnedModel
from base.validators import http_url_validator

#: Endereços reais passam dos 200 do padrão do Django; o teto fica abaixo dos
#: 2.048 que o ``URLValidator`` aceita.
URL_MAX_LENGTH = 2000

#: Limite da descrição, o mesmo das outras seções.
DESCRIPTION_MAX_LENGTH = 2000


class Bookmark(OwnedModel):
    """Um endereço para acessar depois."""

    class Category(models.TextChoices):
        """Assunto do link."""

        SHOPPING = "shopping", "Compras"
        ENTERTAINMENT = "entertainment", "Entretenimento"
        STUDIES = "studies", "Estudos"
        SOCIAL = "social", "Social"
        WORK = "work", "Trabalho"
        UTILITIES = "utilities", "Utilitários"
        VIDEOS = "videos", "Vídeos"
        OTHER = "other", "Outros"

    title = models.CharField("título", max_length=200)
    url = models.URLField("endereço", max_length=URL_MAX_LENGTH, validators=[http_url_validator])
    category = models.CharField(
        "categoria", max_length=13, choices=Category, default=Category.OTHER
    )
    description = models.TextField("descrição", max_length=DESCRIPTION_MAX_LENGTH, blank=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "link"
        verbose_name_plural = "links"
        # O desempate por ``id`` mantém a paginação estável.
        ordering = ("-created_at", "-id")  # type: ignore[assignment]  # base: um campo só
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "category"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"
