"""Model do usuário (PRD §10.2, RF02)."""

import uuid
from collections.abc import Collection
from typing import Any, ClassVar, Self

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

from accounts.managers import UserManager
from base.files import FileValidator, UploadTo
from base.models import BaseModel

EMAIL_CONSTRAINT = "accounts_user_email_ci_unique"
EMAIL_TAKEN_MESSAGE = "Já existe uma conta com este e-mail."


class User(AbstractUser, BaseModel):
    """Titular da conta. O login local usa o código SIGP (D-03)."""

    class Theme(models.TextChoices):
        """Tema da interface."""

        LIGHT = "light", "Claro"
        DARK = "dark", "Escuro"

    class AIReasoningEffort(models.TextChoices):
        """Potência de raciocínio que a pessoa escolhe para a IA (D-44)."""

        MEDIUM = "medium", "Média"
        HIGH = "high", "Alta"

    username = None  # type: ignore[assignment]  # substituído por "code"
    first_name = None  # type: ignore[assignment]  # substituído por "full_name"
    last_name = None  # type: ignore[assignment]  # substituído por "full_name"

    code = models.CharField("código SIGP", max_length=12, unique=True, editable=False)
    user_uuid = models.UUIDField("identificador interno", default=uuid.uuid4, unique=True,
                                 editable=False)  # fmt: skip
    email = models.EmailField("e-mail")
    full_name = models.CharField("nome completo", max_length=150)
    theme = models.CharField("tema", max_length=5, choices=Theme, default=Theme.LIGHT)
    # Privada (PRD §15.4): sai só por /api/v1/me/avatar/, para o próprio dono.
    avatar = models.ImageField(
        "foto de perfil",
        upload_to=UploadTo("avatar"),
        max_length=150,
        null=True,
        blank=True,
        validators=[FileValidator("avatar")],
    )
    onboarding_completed_at = models.DateTimeField("onboarding em", null=True, blank=True)
    privacy_policy_version = models.CharField("versão da política", max_length=20, blank=True)
    privacy_consented_at = models.DateTimeField("aceite da política em", null=True, blank=True)
    ai_consented_at = models.DateTimeField("consentimento de IA em", null=True, blank=True)
    health_ai_consented_at = models.DateTimeField(
        "consentimento de leitura de laudos em", null=True, blank=True
    )
    # Versão da política em vigor no aceite (§15.10.5); vazia sem aceite.
    ai_consent_version = models.CharField("versão no aceite de IA", max_length=20, blank=True)
    health_ai_consent_version = models.CharField(
        "versão no aceite de laudos", max_length=20, blank=True
    )
    ai_reasoning_effort = models.CharField(
        "potência de raciocínio da IA",
        max_length=10,
        choices=AIReasoningEffort,
        default=AIReasoningEffort.MEDIUM,
    )

    USERNAME_FIELD = "code"
    REQUIRED_FIELDS = ["email", "full_name"]

    objects: ClassVar[UserManager] = UserManager()

    _persisted_code = ""

    class Meta(AbstractUser.Meta):
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name=EMAIL_CONSTRAINT,
                violation_error_message=EMAIL_TAKEN_MESSAGE,
            ),
            models.UniqueConstraint(Lower("code"), name="accounts_user_code_ci_unique"),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^SIGP[0-9]{2,}$"),
                name="accounts_user_code_format",
            ),
        ]

    def __str__(self) -> str:
        """Identifica o usuário pelo código, sem expor dados pessoais."""
        return self.code

    @classmethod
    def from_db(
        cls,
        db: str | None,
        field_names: Collection[str],
        values: Collection[Any],
        **kwargs: Any,
    ) -> Self:
        """Guarda o código persistido para mantê-lo imutável."""
        instance = super().from_db(db, field_names, values, **kwargs)
        instance._persisted_code = instance.__dict__.get("code", "")
        return instance

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Salva sem permitir troca de código (RF02.4).

        ``QuerySet.update`` não passa por aqui: um trigger no banco cobre o caso.
        """
        if self._persisted_code:
            self.code = self._persisted_code
        super().save(*args, **kwargs)
        self._persisted_code = self.code

    def get_full_name(self) -> str:
        """Nome completo."""
        return self.full_name

    def get_short_name(self) -> str:
        """Primeiro nome."""
        return self.full_name.split(" ", 1)[0]
