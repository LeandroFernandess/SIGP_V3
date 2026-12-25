"""Configuração do app bookmarks."""

from django.apps import AppConfig


class BookmarksConfig(AppConfig):
    """Links úteis (RF12)."""

    name = "bookmarks"
    verbose_name = "links úteis"

    def ready(self) -> None:
        """Diz às seções o que apagar na desativação e ao Início o que mostrar."""
        from bookmarks.cards import bookmark_card
        from bookmarks.section_data import BookmarkData
        from dashboard.cards import register_card
        from sections.purge import register_section_data

        register_section_data("bookmarks", BookmarkData())
        register_card("bookmarks", bookmark_card)
