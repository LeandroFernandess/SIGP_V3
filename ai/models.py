"""Catálogo de modelos, limites e registro de uso (PRD §10.2 e §15.10).

Sem ``admin.py``: o admin do ``SIGP01`` é a Sprint 11F. Até lá, o catálogo é editado pelo
comando ``ai_model``.
"""

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

from base.models import BaseModel, OwnedModel

#: Id de modelo do OpenCode e apelido do Hermes: nada que quebre uma URL, um JSON ou um log.
MODEL_ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:/-]*\Z"
MODEL_ID_MAX_LENGTH = 100
model_id_validator = RegexValidator(
    MODEL_ID_PATTERN, "Use letras, números e os sinais . _ : / - (sem espaços)."
)


class AIModelOption(BaseModel):
    """Um modelo do OpenCode liberado para o SIGP (D-33)."""

    class Plan(models.TextChoices):
        ZEN = "zen", "Zen"
        GO = "go", "Go"

    key = models.CharField(
        "modelo",
        max_length=MODEL_ID_MAX_LENGTH,
        unique=True,
        validators=[model_id_validator],
    )
    label = models.CharField("nome", max_length=100)
    plan = models.CharField("plano", max_length=3, choices=Plan, default=Plan.GO)
    hermes_alias = models.CharField(
        "apelido no Hermes",
        max_length=MODEL_ID_MAX_LENGTH,
        blank=True,
        validators=[model_id_validator],
    )
    accepts_pdf = models.BooleanField("lê PDF", default=False)
    accepts_image = models.BooleanField("lê imagem", default=False)
    #: A leitura de laudos só usa modelo com retenção zero (§15.10.3).
    zero_retention = models.BooleanField("retenção zero", default=False)
    retention_note = models.CharField("retenção informada", max_length=300, blank=True)
    #: O modelo do Go liberado para todos os usuários (D-43): eles não escolhem modelo.
    available_to_users = models.BooleanField("liberado para todos", default=False)
    is_default = models.BooleanField("padrão", default=False)
    active = models.BooleanField("ativo", default=True)

    class Meta(BaseModel.Meta):
        verbose_name = "modelo de IA"
        verbose_name_plural = "modelos de IA"
        ordering = ("label", "key")  # type: ignore[assignment]  # base: um campo só
        constraints = [
            models.UniqueConstraint(
                fields=["is_default"],
                condition=models.Q(is_default=True, active=True),
                name="ai_model_one_active_default",
            ),
            models.UniqueConstraint(
                fields=["hermes_alias"],
                condition=~models.Q(hermes_alias=""),
                name="ai_model_unique_alias",
            ),
            # Só um modelo liberado para todos de cada vez: os usuários não escolhem (D-43).
            models.UniqueConstraint(
                fields=["available_to_users"],
                condition=models.Q(available_to_users=True, active=True),
                name="ai_model_one_available_to_users",
            ),
            models.CheckConstraint(
                condition=models.Q(available_to_users=False) | models.Q(plan="go"),
                name="ai_model_available_is_go",
            ),
        ]

    def __str__(self) -> str:
        """O id do modelo."""
        return self.key

    @property
    def alias(self) -> str:
        """O que o SIGP envia ao Hermes."""
        return self.hermes_alias or self.key


class AILimit(BaseModel):
    """Limite diário: o geral (sem usuário) e o de cada pessoa."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="ai_limits",
        verbose_name="usuário",
    )
    daily_messages = models.PositiveIntegerField(
        "chamadas por dia", validators=[MinValueValidator(1)]
    )
    five_hour_messages = models.PositiveIntegerField(
        "chamadas por 5 horas", default=10, validators=[MinValueValidator(1)]
    )
    weekly_messages = models.PositiveIntegerField(
        "chamadas por semana", default=50, validators=[MinValueValidator(1)]
    )

    class Meta(BaseModel.Meta):
        verbose_name = "limite de IA"
        verbose_name_plural = "limites de IA"
        constraints = [
            # ``nulls_distinct=False``: também só existe um limite geral.
            models.UniqueConstraint(
                fields=["user"], nulls_distinct=False, name="ai_limit_one_per_user"
            ),
            models.CheckConstraint(
                condition=models.Q(daily_messages__gte=1), name="ai_limit_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(five_hour_messages__gte=1),
                name="ai_limit_five_hour_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(weekly_messages__gte=1), name="ai_limit_weekly_positive"
            ),
        ]

    def __str__(self) -> str:
        """De quem é o limite, por id."""
        return f"{self.user_id or 'geral'}:{self.daily_messages}"


class AIQuotaWindow(BaseModel):
    """Início da janela de 5 horas de cada pessoa e grupo de funções (D-44).

    A janela começa no primeiro uso e dura 5 horas, como a do plano Go; fica no banco
    para que desativar e reativar a seção não zere o limite.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_quota_windows",
        verbose_name="usuário",
    )
    feature = models.CharField("grupo de funções", max_length=20)
    five_hour_started_at = models.DateTimeField(
        "início da janela de 5 horas", null=True, blank=True
    )

    class Meta(BaseModel.Meta):
        verbose_name = "janela de cota de IA"
        verbose_name_plural = "janelas de cota de IA"
        constraints = [
            models.UniqueConstraint(fields=["user", "feature"], name="ai_quota_one_window_per_user")
        ]

    def __str__(self) -> str:
        """Só ids e o grupo."""
        return f"{self.user_id}:{self.feature}"


class AIUsage(OwnedModel):
    """Uma chamada ao modelo. Só contagens: nunca o que foi enviado ou respondido."""

    class Feature(models.TextChoices):
        CHAT = "chat", "Chat"
        HELP = "help", "Assistente"
        HEALTH_READ = "health_read", "Leitura de laudo"
        IMPROVEMENT = "improvement", "Melhoria"

    feature = models.CharField("função", max_length=20, choices=Feature)
    model = models.CharField("modelo", max_length=MODEL_ID_MAX_LENGTH)
    tokens_in = models.PositiveIntegerField("tokens de entrada", default=0)
    tokens_out = models.PositiveIntegerField("tokens de saída", default=0)

    class Meta(OwnedModel.Meta):
        verbose_name = "uso de IA"
        verbose_name_plural = "usos de IA"
        indexes = [models.Index(fields=["owner", "created_at"])]

    def __str__(self) -> str:
        """Identificadores só."""
        return f"{self.owner_id}:{self.pk}"
