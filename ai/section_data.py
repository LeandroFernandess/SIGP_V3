"""O que a desativação da seção IA apaga (D-09 e §15.10.1).

Os consentimentos, o perfil no Hermes (com a memória dele) e o registro de uso anterior
às janelas de cota (dia, 5 horas e semana). O uso dentro das janelas fica: sem conteúdo,
ele é o que sustenta os limites, e desativar e reativar não pode zerá-los.
"""

from datetime import datetime, timedelta

from django.utils import timezone

from accounts.models import User
from ai import services
from ai.models import AIQuotaWindow, AIUsage
from sections.purge import Impact, PurgeResult

_FIVE_HOURS = timedelta(hours=5)


def _keep_since(user: User) -> datetime:
    """O começo do que a cota ainda usa: dia, semana ou janela de 5h aberta (D-44)."""
    day = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    now = timezone.now()
    starts = [day, services.weekly_window_start(now)]
    for row in AIQuotaWindow.objects.filter(user=user, five_hour_started_at__isnull=False):
        start = row.five_hour_started_at
        if start is not None and now < start + _FIVE_HOURS:
            starts.append(start)
    return min(starts)


def _old_usage(user: User):  # noqa: ANN202 - queryset do dono
    return AIUsage.objects.for_user(user).filter(created_at__lt=_keep_since(user))


class AIData:
    """Contrato de ``sections.purge``."""

    def impact(self, user: User) -> Impact:
        """Só contagens."""
        usage = _old_usage(user).count()
        consented = User.objects.filter(pk=user.pk, ai_consented_at__isnull=False).exists()
        details = []
        if consented:
            details.append("Consentimentos de IA e a memória do seu assistente")
        if usage:
            details.append(f"{usage} registro{'s' if usage > 1 else ''} de uso")
        return Impact(records=usage + int(consented), details=tuple(details))

    def purge(self, user: User) -> PurgeResult:
        """Revoga (o perfil é apagado depois do commit) e apaga o uso antigo."""
        services.revoke_ai(user)
        return PurgeResult(rows=_old_usage(user).delete()[0])
