"""O que a desativação da seção IA apaga (D-09 e §15.10.1).

Os consentimentos, o perfil no Hermes (com a memória dele) e o registro de uso anterior
às janelas de cota (dia, 5 horas e semana). O uso dentro das janelas fica: sem conteúdo,
ele é o que sustenta os limites, e desativar e reativar não pode zerá-los.
"""

from datetime import datetime

from django.utils import timezone

from accounts.models import User
from ai import services
from ai.models import AIUsage
from sections.purge import Impact, PurgeResult


def _keep_since() -> datetime:
    """O começo do dia ou da semana de cota, o que for mais antigo (D-44)."""
    day = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return min(day, services.weekly_window_start())


def _old_usage(user: User):  # noqa: ANN202 - queryset do dono
    return AIUsage.objects.for_user(user).filter(created_at__lt=_keep_since())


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
