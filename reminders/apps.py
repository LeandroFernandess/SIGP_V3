"""Configuração do app reminders."""

from django.apps import AppConfig


class RemindersConfig(AppConfig):
    """Lembretes (RF15)."""

    name = "reminders"
    verbose_name = "lembretes"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação e ao Início o que mostrar."""
        from dashboard.cards import register_card
        from reminders.cards import reminders_card
        from reminders.section_data import ReminderData
        from sections.purge import register_section_data

        register_section_data("reminders", ReminderData())
        register_card("reminders", reminders_card)
