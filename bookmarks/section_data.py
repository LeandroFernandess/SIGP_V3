"""O que a desativação de Links úteis apaga (D-09)."""

from accounts.models import User
from bookmarks.models import Bookmark
from bookmarks.services import count_bookmarks
from sections.purge import Impact, PurgeResult


class BookmarkData:
    """Contrato de ``sections.purge``: só registros, sem arquivos."""

    def impact(self, user: User) -> Impact:
        """Quantos links o usuário tem."""
        total = count_bookmarks(user)
        details = (f"{total} link{'s' if total != 1 else ''}",) if total else ()
        return Impact(records=total, details=details)

    def purge(self, user: User) -> PurgeResult:
        """Apaga os links do usuário."""
        rows, _ = Bookmark.objects.for_user(user).delete()
        return PurgeResult(rows=rows)
