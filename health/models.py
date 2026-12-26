"""Exames e resultados (PRD RF10 e §10.2). Dados sensíveis: sem ``admin.py`` (RF23)."""

from django.db import models

from base.files import ORIGINAL_NAME_MAX_LENGTH, FileValidator, UploadTo
from base.models import OwnedModel

#: Textos do exame: nome, especialidade, laboratório e médico.
TEXT_MAX_LENGTH = 200
#: Observações do exame, o mesmo limite das outras seções.
NOTES_MAX_LENGTH = 2000
#: Nome de um marcador (ex.: "Glicose em jejum"), digitado ou normalizado.
MARKER_NAME_MAX_LENGTH = 120
UNIT_MAX_LENGTH = 40
#: Observação de um resultado (ex.: "jejum de 8 h").
RESULT_NOTES_MAX_LENGTH = 200
#: Valores e faixas: ``Decimal(14,4)``.
VALUE_DIGITS = 14
VALUE_DECIMALS = 4


class MedicalExam(OwnedModel):
    """Um laudo: quando foi colhido, o que é e o arquivo privado dele."""

    collected_on = models.DateField("data da coleta")
    name = models.CharField("nome do exame", max_length=TEXT_MAX_LENGTH)
    specialty = models.CharField("especialidade", max_length=TEXT_MAX_LENGTH, blank=True)
    lab = models.CharField("laboratório ou local", max_length=TEXT_MAX_LENGTH, blank=True)
    doctor = models.CharField("médico solicitante", max_length=TEXT_MAX_LENGTH, blank=True)
    notes = models.TextField("observações", max_length=NOTES_MAX_LENGTH, blank=True)
    report_file = models.FileField(
        "laudo",
        upload_to=UploadTo("health"),
        max_length=150,
        validators=[FileValidator("exam")],
    )
    original_filename = models.CharField("nome original", max_length=ORIGINAL_NAME_MAX_LENGTH)
    content_type = models.CharField("tipo do conteúdo", max_length=100)
    size_bytes = models.PositiveIntegerField("tamanho em bytes")

    class Meta(OwnedModel.Meta):
        verbose_name = "exame"
        verbose_name_plural = "exames"
        # O desempate por ``id`` mantém a paginação estável.
        ordering = ("-collected_on", "-id")  # type: ignore[assignment]  # base: um campo só
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "collected_on"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"


class HealthMarker(OwnedModel):
    """Um marcador da pessoa; o histórico dele junta os resultados de vários exames."""

    #: A grafia da primeira digitação (ou da última renomeação).
    name = models.CharField("nome", max_length=MARKER_NAME_MAX_LENGTH)
    #: ``services.normalize_marker_name(name)``: sem acento, minúsculas.
    normalized_name = models.CharField("nome normalizado", max_length=MARKER_NAME_MAX_LENGTH)

    class Meta(OwnedModel.Meta):
        verbose_name = "marcador"
        verbose_name_plural = "marcadores"
        ordering = ("normalized_name", "id")  # type: ignore[assignment]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "normalized_name"], name="health_marker_unique_per_owner"
            )
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"


class ExamResult(OwnedModel):
    """O valor de um marcador num exame. O dono é o mesmo do exame e do marcador."""

    exam = models.ForeignKey(
        MedicalExam, on_delete=models.CASCADE, related_name="results", verbose_name="exame"
    )
    marker = models.ForeignKey(
        HealthMarker, on_delete=models.PROTECT, related_name="results", verbose_name="marcador"
    )
    value = models.DecimalField("valor", max_digits=VALUE_DIGITS, decimal_places=VALUE_DECIMALS)
    unit = models.CharField("unidade", max_length=UNIT_MAX_LENGTH)
    reference_min = models.DecimalField(
        "referência mínima",
        max_digits=VALUE_DIGITS,
        decimal_places=VALUE_DECIMALS,
        null=True,
        blank=True,
    )
    reference_max = models.DecimalField(
        "referência máxima",
        max_digits=VALUE_DIGITS,
        decimal_places=VALUE_DECIMALS,
        null=True,
        blank=True,
    )
    notes = models.CharField("observação", max_length=RESULT_NOTES_MAX_LENGTH, blank=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "resultado"
        verbose_name_plural = "resultados"
        # A ordem em que a pessoa digitou.
        ordering = ("id",)
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "marker", "unit"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(reference_min__isnull=True)
                | models.Q(reference_max__isnull=True)
                | models.Q(reference_min__lte=models.F("reference_max")),
                name="health_result_reference_range",
            )
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"
