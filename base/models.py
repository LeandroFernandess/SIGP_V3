"""Models abstratas base (PRD §10.1)."""

from django.conf import settings
from django.db import models

from base.managers import OwnedQuerySet


class BaseModel(models.Model):
    """Datas de criação e atualização."""

    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        abstract = True
        ordering = ("-created_at",)


class OwnedModel(BaseModel):
    """Registro que pertence a um usuário.

    A subclasse que declarar ``Meta`` deve herdar de ``OwnedModel.Meta``.
    """

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_set",
        verbose_name="dono",
    )

    objects = OwnedQuerySet.as_manager()

    class Meta(BaseModel.Meta):
        abstract = True
        indexes = [models.Index(fields=["owner", "-created_at"])]
