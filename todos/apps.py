"""Configuração do app todos."""

from django.apps import AppConfig


class TodosConfig(AppConfig):
    """Lista de tarefas (RF07)."""

    name = "todos"
    verbose_name = "lista de tarefas"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação e ao Início o que mostrar."""
        from dashboard.cards import register_card
        from sections.purge import register_section_data
        from todos.cards import todo_card
        from todos.section_data import TodoData

        register_section_data("todos", TodoData())
        register_card("todos", todo_card)
