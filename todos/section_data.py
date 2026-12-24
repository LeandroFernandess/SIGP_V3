"""O que a desativação de Tarefas apaga (D-09)."""

from accounts.models import User
from sections.purge import Impact, PurgeResult
from todos.models import Todo


class TodoData:
    """Contrato de ``sections.purge``: só registros, sem arquivos."""

    def impact(self, user: User) -> Impact:
        """Quantas tarefas o usuário tem."""
        total = Todo.objects.for_user(user).count()
        details = (f"{total} tarefa{'s' if total != 1 else ''}",) if total else ()
        return Impact(records=total, details=details)

    def purge(self, user: User) -> PurgeResult:
        """Apaga as tarefas do usuário."""
        rows, _ = Todo.objects.for_user(user).delete()
        return PurgeResult(rows=rows)
