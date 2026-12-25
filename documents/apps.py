"""Configuração do app documents."""

from django.apps import AppConfig


class DocumentsConfig(AppConfig):
    """Documentos (RF11)."""

    name = "documents"
    verbose_name = "documentos"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação e ao Início o que mostrar."""
        from dashboard.cards import register_card
        from documents.cards import document_card
        from documents.section_data import DocumentData
        from sections.purge import register_section_data

        register_section_data("documents", DocumentData())
        register_card("documents", document_card)
