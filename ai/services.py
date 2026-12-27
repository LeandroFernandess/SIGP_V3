"""Consentimentos, limite diário, registro de uso e escolha do modelo (PRD §15.10).

Os eventos vão para o log só com ids: nunca o que foi enviado ou respondido.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from functools import partial
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from ai.exceptions import (
    DailyLimitReached,
    FiveHourLimitReached,
    ModelUnavailable,
    SharedGoDisabled,
    WeeklyLimitReached,
)
from ai.models import AILimit, AIModelOption, AIQuotaWindow, AIUsage
from ai.providers import client_for, profiles
from ai.providers.errors import AIError
from ai.providers.hermes import DEFAULT_REASONING_EFFORT
from sections.registry import is_section_owner

logger = logging.getLogger("ai")

#: Skill que todo perfil do Hermes lista e que não é ferramenta.
BUILTIN_SKILLS = frozenset({"hermes-agent"})
#: As funções que contam como "mensagens" no limite diário.
_MESSAGE_FEATURES = (AIUsage.Feature.CHAT, AIUsage.Feature.HELP)
#: Grupo de cota das mensagens; as demais funções têm a própria janela.
QUOTA_MESSAGES = "messages"
_FIVE_HOURS = timedelta(hours=5)
_WEEK = timedelta(days=7)


# --- Consentimentos ---


def has_health_ai_consent(user: User) -> bool:
    """Os dois aceites: o da IA e o dos dados de saúde."""
    return user.ai_consented_at is not None and user.health_ai_consented_at is not None


def _log_consent(user: User, scope: str, action: str) -> None:
    logger.info(
        "ai.consent user=%s scope=%s action=%s version=%s",
        user.pk,
        scope,
        action,
        settings.PRIVACY_POLICY_VERSION,
    )


def _set_consent(user: User, prefix: str, granted: bool) -> bool:
    """Grava ou apaga a data e a versão. Devolve se algo mudou."""
    date_field, version_field = f"{prefix}_consented_at", f"{prefix}_consent_version"
    if (getattr(user, date_field) is not None) == granted:
        return False
    setattr(user, date_field, timezone.now() if granted else None)
    setattr(user, version_field, settings.PRIVACY_POLICY_VERSION if granted else "")
    user.save(update_fields=[date_field, version_field, "updated_at"])
    _log_consent(user, prefix, "grant" if granted else "revoke")
    return True


def grant_ai(user: User) -> None:
    """Aceite da IA. Cria o perfil depois do commit; a leitura o garante de novo."""
    _set_consent(user, "ai", True)
    if settings.AI_ENABLED:
        transaction.on_commit(partial(_profile_task, user, "create"), robust=True)


def revoke_ai(user: User) -> None:
    """Retira a IA e, com ela, a leitura de laudos; o perfil é apagado."""
    _set_consent(user, "health_ai", False)
    _set_consent(user, "ai", False)
    # Mesmo sem mudança: uma exclusão que falhou antes é tentada de novo.
    transaction.on_commit(partial(_profile_task, user, "delete"), robust=True)


def retry_profile_deletion(user: User) -> None:
    """Tenta de novo apagar o perfil de quem não usa a IA: uma revogação pode ter falhado.

    Chamada quando a pessoa consulta o estado. Apagar um perfil que não existe não é erro.
    """
    if user.ai_consented_at is not None or is_section_owner(user) or settings.HERMES_SIMULATED:
        return
    transaction.on_commit(partial(_profile_task, user, "delete"), robust=True)


def grant_health_ai(user: User) -> None:
    """Aceite do envio de dados de saúde. Exige o da IA (conferido por quem chama)."""
    _set_consent(user, "health_ai", True)


def revoke_health_ai(user: User) -> None:
    """Retira só a leitura de laudos."""
    _set_consent(user, "health_ai", False)


def update_consents(user: User, ai: bool | None, health_ai: bool | None) -> None:
    """Aplica as escolhas informadas; ``None`` não mexe. Quem chama já validou o conjunto."""
    with transaction.atomic():
        if ai is True:
            grant_ai(user)
        elif ai is False:
            revoke_ai(user)
        if health_ai is True:
            grant_health_ai(user)
        elif health_ai is False:
            revoke_health_ai(user)


def _profile_task(user: User, action: str) -> None:
    """Cria ou apaga o perfil sem derrubar o pedido: o consentimento já está gravado."""
    try:
        if action == "create":
            if not is_section_owner(user) and not settings.HERMES_SHARED_GO_ENABLED:
                return
            profiles.ensure_profile(user)
        else:
            profiles.delete_profile(user)
    except AIError as error:
        logger.warning("ai.profile_failed user=%s action=%s code=%s", user.pk, action, error.code)


# --- Limite diário e uso ---


def _today() -> tuple[datetime, datetime]:
    """Começo e fim do dia no fuso do sistema (``America/Sao_Paulo``)."""
    day = timezone.localdate()
    zone = timezone.get_current_timezone()
    start = datetime.combine(day, time.min, zone)
    return start, datetime.combine(day + timedelta(days=1), time.min, zone)


@dataclass(frozen=True)
class Limits:
    """Os três tetos de uma função para uma pessoa."""

    daily: int
    five_hour: int
    weekly: int


def feature_group(feature: str) -> str:
    """As funções que dividem a mesma cota (chat e assistente contam juntos)."""
    return QUOTA_MESSAGES if feature in _MESSAGE_FEATURES else feature


def _limits_of(row: AILimit) -> Limits:
    return Limits(row.daily_messages, row.five_hour_messages, row.weekly_messages)


def limits_for(user: User, feature: str) -> Limits:
    """O limite da pessoa; sem ele, o geral (mensagens) ou o padrão da função.

    A leitura de laudos usa os padrões de saúde; o limite geral do catálogo vale para as
    mensagens (chat e assistente).
    """
    own = AILimit.objects.filter(user=user).first()
    if own is not None:
        return _limits_of(own)
    if feature == AIUsage.Feature.HEALTH_READ:
        return Limits(
            int(settings.HEALTH_AI_DAILY_LIMIT),
            int(settings.HEALTH_AI_5H_LIMIT),
            int(settings.HEALTH_AI_WEEKLY_LIMIT),
        )
    general = AILimit.objects.filter(user=None).first()
    if general is not None:
        return _limits_of(general)
    return Limits(
        int(settings.AI_DAILY_MESSAGE_LIMIT),
        int(settings.AI_5H_MESSAGE_LIMIT),
        int(settings.AI_WEEKLY_MESSAGE_LIMIT),
    )


def daily_limit(user: User, feature: str) -> int:
    """O teto diário da função."""
    return limits_for(user, feature).daily


def _feature_filter(feature: str) -> dict[str, Any]:
    if feature_group(feature) == QUOTA_MESSAGES:
        return {"feature__in": _MESSAGE_FEATURES}
    return {"feature": feature}


def _usage_between(user: User, feature: str, start: datetime, end: datetime) -> int:
    return (
        AIUsage.objects.for_user(user)
        .filter(created_at__gte=start, created_at__lt=end, **_feature_filter(feature))
        .count()
    )


def weekly_window(now: datetime | None = None) -> tuple[datetime, datetime]:
    """Semana do plano Go: começa segunda-feira às 00:00 UTC (D-44)."""
    now = now or timezone.now()
    utc = now.astimezone(UTC)
    monday = (utc - timedelta(days=utc.weekday())).date()
    start = datetime.combine(monday, time.min, tzinfo=UTC)
    return start, start + _WEEK


def weekly_window_start(now: datetime | None = None) -> datetime:
    """O começo da semana corrente, para a purga preservar a cota (D-44)."""
    return weekly_window(now)[0]


def five_hour_window(
    user: User, feature: str, now: datetime | None = None
) -> tuple[datetime, datetime] | None:
    """Devolve a janela de 5 horas corrente, ou ``None`` se não começou ou já expirou.

    Como no plano Go, a janela começa no primeiro uso e dura 5 horas (D-44).
    """
    now = now or timezone.now()
    row = AIQuotaWindow.objects.filter(user=user, feature=feature_group(feature)).first()
    if row is None or row.five_hour_started_at is None:
        return None
    start = row.five_hour_started_at
    if now >= start + _FIVE_HOURS:
        return None
    return start, start + _FIVE_HOURS


def usage_today(user: User, feature: str) -> int:
    """Quantas chamadas a pessoa fez hoje nesta função."""
    start, end = _today()
    return _usage_between(user, feature, start, end)


def usage_this_week(user: User, feature: str) -> int:
    """Quantas chamadas a pessoa fez nesta semana (segunda 00:00 UTC)."""
    start, end = weekly_window()
    return _usage_between(user, feature, start, end)


def _noun(feature: str) -> str:
    return "leituras" if feature == AIUsage.Feature.HEALTH_READ else "mensagens"


def _manual_hint(feature: str) -> str:
    if feature == AIUsage.Feature.HEALTH_READ:
        return " Se precisar agora, digite os valores manualmente."
    return ""


def _when(moment: datetime, *, day: bool = False) -> str:
    local = timezone.localtime(moment)
    return f"{local:%d/%m}, às {local:%H:%M}" if day else f"{local:%H:%M}"


def check_limit(user: User, feature: str) -> None:
    """Recusa quem já gastou o dia, a janela de 5 horas ou a semana.

    O dono da seção não tem os dois últimos limites; o diário continua valendo.

    Raises:
        DailyLimitReached: sem lugar no dia.
        FiveHourLimitReached: sem lugar na janela de 5 horas.
        WeeklyLimitReached: sem lugar na semana.

    """
    now = timezone.now()
    limits = limits_for(user, feature)
    start, end = _today()
    if _usage_between(user, feature, start, end) >= limits.daily:
        raise DailyLimitReached(
            f"Você atingiu o limite de {_noun(feature)} por IA de hoje. Ele volta em "
            f"{end:%d/%m}, à 00:00 (horário de Brasília).{_manual_hint(feature)}"
        )
    if is_section_owner(user):
        return
    window = five_hour_window(user, feature, now)
    if window is not None and _usage_between(user, feature, *window) >= limits.five_hour:
        raise FiveHourLimitReached(
            f"Você atingiu o limite de {_noun(feature)} por IA do período de 5 horas. "
            f"Ele volta em {_when(window[1])} (horário de Brasília).{_manual_hint(feature)}"
        )
    week = weekly_window(now)
    if _usage_between(user, feature, *week) >= limits.weekly:
        raise WeeklyLimitReached(
            f"Você atingiu o limite semanal de {_noun(feature)} por IA. Ele volta em "
            f"{_when(week[1], day=True)} (horário de Brasília).{_manual_hint(feature)}"
        )


def record_usage(
    user: User, feature: str, model: str, tokens_in: int = 0, tokens_out: int = 0
) -> AIUsage:
    """Registra uma chamada, sem conteúdo."""
    return AIUsage.objects.create(
        owner=user, feature=feature, model=model, tokens_in=tokens_in, tokens_out=tokens_out
    )


def reserve_usage(user: User, feature: str, model: str) -> AIUsage:
    """Confere os limites e já conta a chamada, numa transação com a pessoa travada.

    Assim dois pedidos ao mesmo tempo não passam juntos pelo último lugar. A janela de
    5 horas começa aqui, quando a pessoa ainda não tem uma aberta (D-44).

    Raises:
        DailyLimitReached: sem lugar no dia.
        FiveHourLimitReached: sem lugar na janela de 5 horas.
        WeeklyLimitReached: sem lugar na semana.

    """
    with transaction.atomic():
        User.objects.select_for_update(no_key=True).filter(pk=user.pk).first()
        check_limit(user, feature)
        if not is_section_owner(user):
            now = timezone.now()
            row, _ = AIQuotaWindow.objects.get_or_create(user=user, feature=feature_group(feature))
            start = row.five_hour_started_at
            if start is None or now >= start + _FIVE_HOURS:
                row.five_hour_started_at = now
                row.save(update_fields=["five_hour_started_at", "updated_at"])
        return record_usage(user, feature, model)


def finish_usage(usage: AIUsage, tokens_in: int, tokens_out: int) -> None:
    """Completa a reserva com o que o provedor informou."""
    usage.tokens_in, usage.tokens_out = tokens_in, tokens_out
    usage.save(update_fields=["tokens_in", "tokens_out", "updated_at"])


def release_usage(usage: AIUsage) -> None:
    """Desfaz a reserva de uma chamada que não chegou ao modelo.

    Se ela era a única da janela de 5 horas, a janela também é desfeita: um pedido que
    não chegou a ser cobrado não conta como primeiro uso. A pessoa é travada como em
    ``reserve_usage``: sem isto, uma reserva concorrente ainda não commitada ficaria
    invisível e a janela seria zerada por engano.
    """
    owner_id, feature = usage.owner_id, usage.feature
    with transaction.atomic():
        owner = User.objects.select_for_update(no_key=True).filter(pk=owner_id).first()
        usage.delete()
        if owner is None or is_section_owner(owner):
            return
        now = timezone.now()
        window = five_hour_window(owner, feature, now)
        if window is None:
            return
        if _usage_between(owner, feature, *window) == 0:
            AIQuotaWindow.objects.filter(
                user=owner, feature=feature_group(feature), five_hour_started_at=window[0]
            ).update(five_hour_started_at=None, updated_at=now)


# --- Modelos e perfil ---


def select_model(
    user: User, *, needs_pdf: bool = False, needs_image: bool = False
) -> AIModelOption:
    """Um modelo ativo, de retenção zero, que leia o que vai; o padrão tem preferência.

    Os usuários só usam o modelo do plano Go liberado para todos (D-43), e somente com o
    compartilhamento do plano Go do autor ligado (D-44); o dono usa qualquer modelo do
    catálogo.

    Raises:
        SharedGoDisabled: o plano Go pessoal do autor não está liberado para outros.
        ModelUnavailable: nenhum serve.

    """
    options: Any = AIModelOption.objects.filter(active=True, zero_retention=True)
    if not is_section_owner(user):
        if not settings.HERMES_SIMULATED and not settings.HERMES_SHARED_GO_ENABLED:
            raise SharedGoDisabled
        options = options.filter(plan=AIModelOption.Plan.GO, available_to_users=True)
    if needs_pdf:
        options = options.filter(accepts_pdf=True)
    if needs_image:
        options = options.filter(accepts_image=True)
    chosen: AIModelOption | None = options.order_by("-is_default", "label", "key").first()
    if chosen is None:
        raise ModelUnavailable
    return chosen


def reasoning_effort(user: User) -> str | None:
    """Devolve a potência de raciocínio da chamada ao Hermes.

    O dono usa a potência do próprio Hermes; os demais usam a escolha gravada na conta
    (média por padrão, alta sob escolha; D-44).
    """
    if is_section_owner(user):
        return None
    effort = getattr(user, "ai_reasoning_effort", "") or DEFAULT_REASONING_EFFORT
    return effort if effort in User.AIReasoningEffort.values else DEFAULT_REASONING_EFFORT


@dataclass(frozen=True)
class ProfileCheck:
    """O que o Hermes da pessoa oferece além de responder (CA-16.17)."""

    toolsets: list[str]
    skills: list[str]
    problems: list[str]
    #: Há ferramenta ligada ou skill inesperada: o laudo não pode ir para lá.
    forbidden: bool


def check_profile(user: User, client: Any = None) -> ProfileCheck:
    """Consulta ``/v1/toolsets`` e ``/v1/skills``, sem chamar o modelo.

    Raises:
        AIError: o Hermes não respondeu como esperado.

    """
    client = client or client_for(user)
    toolsets = client.enabled_toolsets()
    skills = client.skills()
    problems = [f"Ferramenta habilitada: {name}" for name in toolsets]
    problems += [f"Skill inesperada: {name}" for name in skills if name not in BUILTIN_SKILLS]
    return ProfileCheck(toolsets, skills, problems, bool(problems))
