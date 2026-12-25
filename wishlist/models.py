"""Lista de desejos (PRD RF14 e §10.2). Dados privados: sem ``admin.py`` (RF23)."""

from django.db import models

from base.models import OwnedModel
from base.validators import http_url_validator

#: O mesmo teto dos endereços de Links úteis.
LINK_MAX_LENGTH = 2000

#: Limite da descrição, o mesmo das outras seções.
DESCRIPTION_MAX_LENGTH = 2000


class WishlistItem(OwnedModel):
    """Algo que a pessoa quer ter um dia."""

    class Priority(models.IntegerChoices):
        """Prioridade: quanto menor o número, mais alta."""

        HIGH = 1, "Alta"
        MEDIUM = 2, "Média"
        LOW = 3, "Baixa"

    title = models.CharField("título", max_length=200)
    description = models.TextField("descrição", max_length=DESCRIPTION_MAX_LENGTH, blank=True)
    link = models.URLField(
        "link", max_length=LINK_MAX_LENGTH, blank=True, validators=[http_url_validator]
    )
    estimated_price = models.DecimalField(
        "preço estimado", max_digits=12, decimal_places=2, null=True, blank=True
    )
    priority = models.PositiveSmallIntegerField(
        "prioridade", choices=Priority, default=Priority.MEDIUM
    )

    class Meta(OwnedModel.Meta):
        verbose_name = "desejo"
        verbose_name_plural = "desejos"
        # O desempate por ``id`` mantém a paginação estável.
        ordering = ("-created_at", "-id")  # type: ignore[assignment]  # base: um campo só
        constraints = [
            models.CheckConstraint(
                condition=models.Q(estimated_price__isnull=True) | models.Q(estimated_price__gte=0),
                name="wishlist_item_price_not_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(priority__gte=1, priority__lte=3),
                name="wishlist_item_priority_range",
            ),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"
