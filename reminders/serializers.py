"""Entrada e saída de ``/api/v1/reminders/`` (PRD §11.2)."""

from datetime import date
from typing import Any, cast

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from base.serializers import ChoiceSerializer
from reminders import services
from reminders.models import Reminder
from reminders.services import ReminderStatus


class ReminderSerializer(serializers.ModelSerializer[Reminder]):
    """Um lembrete, com o vencimento e a situação calculados no backend (RF15)."""

    category_label = serializers.CharField(source="get_category_display", read_only=True)
    interval_unit_label = serializers.CharField(source="get_interval_unit_display", read_only=True)
    interval_label = serializers.SerializerMethodField(help_text='Ex.: "a cada 2 meses".')
    next_due_on = serializers.SerializerMethodField(help_text="Última vez + intervalo (RF15).")
    status = serializers.SerializerMethodField(
        help_text="overdue (vencido), upcoming (próximo) ou on_time (em dia)."
    )
    status_label = serializers.SerializerMethodField(help_text="Vencido, Próximo ou Em dia.")

    #: O resumo calculado uma vez por item em ``to_representation``.
    _summary: services.ReminderSummary | None = None

    class Meta:
        model = Reminder
        fields = (
            "id",
            "title",
            "category",
            "category_label",
            "interval_value",
            "interval_unit",
            "interval_unit_label",
            "interval_label",
            "last_done_on",
            "notes",
            "next_due_on",
            "status",
            "status_label",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("created_at", "updated_at")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Recusa a combinação cujo vencimento passa do calendário (ano 9999).

        Num ``PATCH`` os campos faltantes vêm do registro atual, para que mudar
        só o intervalo (ou só a data) não escape da conferência.
        """
        instance = self.instance
        last_done_on: date | None = attrs.get(
            "last_done_on", instance.last_done_on if instance else None
        )
        interval_value: int | None = attrs.get(
            "interval_value", instance.interval_value if instance else None
        )
        interval_unit: str | None = attrs.get(
            "interval_unit", instance.interval_unit if instance else None
        )
        if last_done_on is not None and interval_value is not None and interval_unit is not None:
            try:
                services.compute_next_due(last_done_on, interval_value, interval_unit)
            except OverflowError, ValueError:
                raise serializers.ValidationError(
                    {"last_done_on": ["A data com este intervalo passa do limite do calendário."]}
                ) from None
        return attrs

    def to_representation(self, instance: Reminder) -> dict[str, Any]:
        """Calcula o resumo uma única vez para os três campos derivados."""
        self._summary = services.summarize(instance)
        try:
            return super().to_representation(instance)
        finally:
            self._summary = None

    def get_interval_label(self, reminder: Reminder) -> str:
        """Devolve o intervalo por extenso, com singular e plural."""
        return services.interval_label(reminder.interval_value, reminder.interval_unit)

    @extend_schema_field(OpenApiTypes.DATE)
    def get_next_due_on(self, reminder: Reminder) -> date:
        """Devolve o próximo vencimento, calculado a partir da última vez."""
        summary = cast(services.ReminderSummary, self._summary)
        return summary.next_due_on

    @extend_schema_field(
        {
            "type": "string",
            "enum": [value for value, _ in ReminderStatus.choices],
            "description": "Situação: vencido, próximo ou em dia (RF15).",
        }
    )
    def get_status(self, reminder: Reminder) -> str:
        """Devolve a situação calculada; o rótulo em português vai em ``status_label``."""
        summary = cast(services.ReminderSummary, self._summary)
        return summary.status

    def get_status_label(self, reminder: Reminder) -> str:
        """Devolve o rótulo da situação: Vencido, Próximo ou Em dia."""
        summary = cast(services.ReminderSummary, self._summary)
        return summary.status_label


class ReminderOptionsSerializer(serializers.Serializer[Any]):
    """Categorias, unidades e situações, na ordem de exibição."""

    categories = ChoiceSerializer(many=True, read_only=True)
    units = ChoiceSerializer(many=True, read_only=True)
    statuses = ChoiceSerializer(many=True, read_only=True)
