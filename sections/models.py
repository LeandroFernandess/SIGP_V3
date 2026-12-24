"""Escolha de seções de cada pessoa (PRD §10.2)."""

from django.db import models

from base.models import OwnedModel
from sections.registry import SECTIONS


class SectionPreference(OwnedModel):
    """Se a pessoa usa uma seção.

    Só há linha para as seções que a pessoa já ativou; desativar grava
    ``is_enabled=False``. Sem linha, a seção está desativada.
    """

    section_key = models.CharField(
        "seção",
        max_length=32,
        choices=[(section.key, section.label) for section in SECTIONS],
    )
    is_enabled = models.BooleanField("ativa", default=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "preferência de seção"
        verbose_name_plural = "preferências de seções"
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "section_key"], name="sections_preference_owner_key_unique"
            )
        ]

    def __str__(self) -> str:
        """Identificadores só, sem dados pessoais."""
        return f"{self.owner_id}:{self.section_key}"
