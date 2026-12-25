"""Lembretes (PRD RF15 e §10.2). Dados privados: sem ``admin.py`` (RF23)."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from base.models import OwnedModel

#: Limite das observações, o mesmo das descrições das outras seções.
NOTES_MAX_LENGTH = 2000

#: Teto do intervalo: cabe em qualquer data sem estourar o calendário (ano 3026+).
MAX_INTERVAL = 1000


class Reminder(OwnedModel):
    """Algo que se repete de tempos em tempos ou que acontece uma vez só (RF15)."""

    class Category(models.TextChoices):
        """Assunto do lembrete."""

        HOME = "home", "Casa"
        DOCUMENTS = "documents", "Documentos"
        PERSONAL = "personal", "Pessoal"
        HEALTH = "health", "Saúde"
        VEHICLE = "vehicle", "Veículo"
        OTHER = "other", "Outros"

    class IntervalUnit(models.TextChoices):
        """Unidade do intervalo entre repetições."""

        DAYS = "days", "Dias"
        WEEKS = "weeks", "Semanas"
        MONTHS = "months", "Meses"
        YEARS = "years", "Anos"

    title = models.CharField("título", max_length=200)
    category = models.CharField(
        "categoria", max_length=10, choices=Category, default=Category.OTHER
    )
    #: ``True`` repete a cada intervalo; ``False`` é um lembrete único, sem intervalo.
    repeat = models.BooleanField("repete", default=True)
    interval_value = models.PositiveSmallIntegerField(
        "intervalo",
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(MAX_INTERVAL)],
    )
    interval_unit = models.CharField(  # noqa: DJ001 - nulo no lembrete único (RF15)
        "unidade do intervalo", max_length=6, choices=IntervalUnit, null=True, blank=True
    )
    #: Nos que repetem é a última vez; no lembrete único, o dia de fazer.
    last_done_on = models.DateField(
        "data",
        help_text="Última vez nos que repetem; o dia de fazer no lembrete único.",
    )
    #: Data em que o lembrete único foi feito (nulo enquanto não foi; sempre nulo em quem repete).
    done_on = models.DateField("feito em", null=True, blank=True)
    notes = models.TextField("observações", max_length=NOTES_MAX_LENGTH, blank=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "lembrete"
        verbose_name_plural = "lembretes"
        # O mais antigo em "última vez" primeiro (o mais vencido no topo); empate por ``id``,
        # e os lembretes únicos já feitos vão para o fim (RF15).
        ordering = (
            models.F("done_on").asc(nulls_first=True),
            "last_done_on",
            "id",
        )  # type: ignore[assignment]  # base: campos e uma expressão
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "last_done_on"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        repeat=True,
                        interval_value__isnull=False,
                        interval_value__gte=1,
                        interval_value__lte=MAX_INTERVAL,
                        interval_unit__isnull=False,
                        done_on__isnull=True,
                    )
                    | models.Q(
                        repeat=False,
                        interval_value__isnull=True,
                        interval_unit__isnull=True,
                    )
                ),
                name="reminders_reminder_interval_range",
            ),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"
