"""Tarefas (PRD RF07 e §10.2). Dados privados: sem ``admin.py`` (RF23)."""

from django.db import models

from base.models import OwnedModel

#: Limite da descrição, para uma tarefa não virar um arquivo.
DESCRIPTION_MAX_LENGTH = 2000


class Todo(OwnedModel):
    """Uma tarefa. ``completed_at`` só existe com ``is_completed`` (CA-07.1)."""

    class Category(models.TextChoices):
        """Assunto da tarefa."""

        PERSONAL = "personal", "Pessoal"
        WORK = "work", "Trabalho"
        STUDIES = "studies", "Estudos"
        HEALTH = "health", "Saúde"
        FINANCE = "finance", "Finanças"
        SHOPPING = "shopping", "Compras"
        PROJECTS = "projects", "Projetos"
        OTHER = "other", "Outros"

    class Priority(models.TextChoices):
        """Prioridade."""

        HIGH = "high", "Alta"
        MEDIUM = "medium", "Média"
        LOW = "low", "Baixa"

    title = models.CharField("título", max_length=200)
    description = models.TextField("descrição", max_length=DESCRIPTION_MAX_LENGTH, blank=True)
    category = models.CharField(
        "categoria", max_length=10, choices=Category, default=Category.OTHER
    )
    priority = models.CharField(
        "prioridade", max_length=6, choices=Priority, default=Priority.MEDIUM
    )
    is_completed = models.BooleanField("concluída", default=False)
    completed_at = models.DateTimeField("concluída em", null=True, blank=True)

    class Meta(OwnedModel.Meta):
        verbose_name = "tarefa"
        verbose_name_plural = "tarefas"
        # O desempate por ``id`` mantém a paginação estável.
        ordering = ("-created_at", "-id")  # type: ignore[assignment]  # base: um campo só
        indexes = [
            *OwnedModel.Meta.indexes,
            models.Index(fields=["owner", "is_completed"]),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o conteúdo."""
        return f"{self.owner_id}:{self.pk}"
