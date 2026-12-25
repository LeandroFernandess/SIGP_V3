"""O que a desativação de Lembretes apaga (D-09)."""

from accounts.models import User
from reminders.models import Reminder
from sections.purge import Impact, PurgeResult


class ReminderData:
    """Contrato de ``sections.purge``: só registros, sem arquivos."""

    def impact(self, user: User) -> Impact:
        """Quantos lembretes o usuário tem."""
        total = Reminder.objects.for_user(user).count()
        details = (f"{total} lembrete{'s' if total != 1 else ''}",) if total else ()
        return Impact(records=total, details=details)

    def purge(self, user: User) -> PurgeResult:
        """Apaga os lembretes do usuário."""
        rows, _ = Reminder.objects.for_user(user).delete()
        return PurgeResult(rows=rows)
