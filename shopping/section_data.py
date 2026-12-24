"""O que a desativação de Compras apaga (D-09)."""

from accounts.models import User
from sections.purge import Impact, PurgeResult
from shopping.models import ShoppingItem


class ShoppingData:
    """Contrato de ``sections.purge``: só registros, sem arquivos."""

    def impact(self, user: User) -> Impact:
        """Quantos itens o usuário tem, comprados ou não."""
        total = ShoppingItem.objects.for_user(user).count()
        details = (f"{total} {'item' if total == 1 else 'itens'}",) if total else ()
        return Impact(records=total, details=details)

    def purge(self, user: User) -> PurgeResult:
        """Apaga os itens do usuário."""
        rows, _ = ShoppingItem.objects.for_user(user).delete()
        return PurgeResult(rows=rows)
