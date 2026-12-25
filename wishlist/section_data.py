"""O que a desativação da Lista de desejos apaga (D-09)."""

from accounts.models import User
from sections.purge import Impact, PurgeResult
from wishlist.models import WishlistItem


class WishlistData:
    """Contrato de ``sections.purge``: só registros, sem arquivos."""

    def impact(self, user: User) -> Impact:
        """Quantos desejos o usuário tem."""
        total = WishlistItem.objects.for_user(user).count()
        details = (f"{total} {'item' if total == 1 else 'itens'}",) if total else ()
        return Impact(records=total, details=details)

    def purge(self, user: User) -> PurgeResult:
        """Apaga os desejos do usuário."""
        rows, _ = WishlistItem.objects.for_user(user).delete()
        return PurgeResult(rows=rows)
