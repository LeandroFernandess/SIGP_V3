"""Entrada e saída de ``/api/v1/todos/`` (PRD §11.2)."""

from typing import Any

from django.db import models
from rest_framework import serializers

from base.serializers import ChoiceSerializer
from todos.models import Todo


class TodoStatus(models.TextChoices):
    """Filtro de status da listagem (não é gravado): valor em inglês, rótulo em português."""

    ALL = "all", "Todas"
    PENDING = "pending", "Pendentes"
    COMPLETED = "completed", "Concluídas"


class TodoSerializer(serializers.ModelSerializer[Todo]):
    """Uma tarefa. A conclusão muda só pelas ações ``complete`` e ``reopen``."""

    category_label = serializers.CharField(source="get_category_display", read_only=True)
    priority_label = serializers.CharField(source="get_priority_display", read_only=True)

    class Meta:
        model = Todo
        fields = (
            "id",
            "title",
            "description",
            "category",
            "category_label",
            "priority",
            "priority_label",
            "is_completed",
            "completed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("is_completed", "completed_at", "created_at", "updated_at")


class TodoFilterSerializer(serializers.Serializer[Any]):
    """Parâmetros de busca da listagem."""

    status = serializers.ChoiceField(
        choices=TodoStatus.choices, required=False, help_text="Sem o parâmetro, todas."
    )
    category = serializers.ChoiceField(choices=Todo.Category.choices, required=False)
    priority = serializers.ChoiceField(choices=Todo.Priority.choices, required=False)


class TodoCountersSerializer(serializers.Serializer[Any]):
    """Totais das tarefas do usuário."""

    total = serializers.IntegerField(read_only=True)
    pending = serializers.IntegerField(read_only=True)
    completed = serializers.IntegerField(read_only=True)


class TodoOptionsSerializer(serializers.Serializer[Any]):
    """Status, categorias e prioridades, na ordem de exibição."""

    statuses = ChoiceSerializer(many=True, read_only=True)
    categories = ChoiceSerializer(many=True, read_only=True)
    priorities = ChoiceSerializer(many=True, read_only=True)
