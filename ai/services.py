"""Consentimentos, limite diário, registro de uso e escolha do modelo (PRD §15.10).

Os eventos vão para o log só com ids: nunca o que foi enviado ou respondido.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from functools import partial
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from ai.exceptions import DailyLimitReached, ModelUnavailable
from ai.models import AILimit, AIModelOption, AIUsage
from ai.providers import client_for, profiles
from ai.providers.errors import AIError
from ai.providers.hermes import DEFAULT_REASONING_EFFORT
from sections.registry import is_section_owner

logger = logging.getLogger("ai")

#: Skill que todo perfil do Hermes lista e que não é ferramenta.
BUILTIN_SKILLS = frozenset({"hermes-agent"})
#: As funções que contam como "mensagens" no limite diário.
_MESSAGE_FEATURES = (AIUsage.Feature.CHAT, AIUsage.Feature.HELP)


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


def daily_limit(user: User, feature: str) -> int:
    """O da pessoa (``AILimit``); sem ele, o padrão da função.

    A leitura de laudos usa ``HEALTH_AI_DAILY_LIMIT``; o limite geral do catálogo vale
    para as mensagens (chat e assistente).
    """
    own = AILimit.objects.filter(user=user).values_list("daily_messages", flat=True).first()
    if own is not None:
        return own
    if feature == AIUsage.Feature.HEALTH_READ:
        return int(settings.HEALTH_AI_DAILY_LIMIT)
    general = AILimit.objects.filter(user=None).values_list("daily_messages", flat=True).first()
    return general if general is not None else int(settings.AI_DAILY_MESSAGE_LIMIT)


def usage_today(user: User, feature: str) -> int:
    """Quantas chamadas a pessoa fez hoje nesta função."""
    features = _MESSAGE_FEATURES if feature in _MESSAGE_FEATURES else (feature,)
    start, end = _today()
    return (
        AIUsage.objects.for_user(user)
        .filter(feature__in=features, created_at__gte=start, created_at__lt=end)
        .count()
    )


def check_limit(user: User, feature: str) -> None:
    """Recusa quem já gastou o dia.

    Raises:
        DailyLimitReached: com a data em que o limite volta.

    """
    if usage_today(user, feature) >= daily_limit(user, feature):
        back = _today()[1]
        raise DailyLimitReached(
            "Você atingiu o limite de leituras por IA de hoje. Ele volta em "
            f"{back:%d/%m}, à 00:00 (horário de Brasília). Se precisar agora, digite os "
            "valores manualmente."
        )


def record_usage(
    user: User, feature: str, model: str, tokens_in: int = 0, tokens_out: int = 0
) -> AIUsage:
    """Registra uma chamada, sem conteúdo."""
    return AIUsage.objects.create(
        owner=user, feature=feature, model=model, tokens_in=tokens_in, tokens_out=tokens_out
    )


def reserve_usage(user: User, feature: str, model: str) -> AIUsage:
    """Confere o limite e já conta a chamada, numa transação com a pessoa travada.

    Assim dois pedidos ao mesmo tempo não passam juntos pelo último lugar.

    Raises:
        DailyLimitReached: sem lugar no dia.

    """
    with transaction.atomic():
        User.objects.select_for_update(no_key=True).filter(pk=user.pk).first()
        check_limit(user, feature)
        return record_usage(user, feature, model)


def finish_usage(usage: AIUsage, tokens_in: int, tokens_out: int) -> None:
    """Completa a reserva com o que o provedor informou."""
    usage.tokens_in, usage.tokens_out = tokens_in, tokens_out
    usage.save(update_fields=["tokens_in", "tokens_out", "updated_at"])


def release_usage(usage: AIUsage) -> None:
    """Desfaz a reserva de uma chamada que não chegou ao modelo."""
    usage.delete()


# --- Modelos e perfil ---


def select_model(
    user: User, *, needs_pdf: bool = False, needs_image: bool = False
) -> AIModelOption:
    """Um modelo ativo, de retenção zero, que leia o que vai; o padrão tem preferência.

    Os usuários só usam o modelo do plano Go liberado para todos (D-43); o dono usa qualquer
    modelo do catálogo.

    Raises:
        ModelUnavailable: nenhum serve.

    """
    options: Any = AIModelOption.objects.filter(active=True, zero_retention=True)
    if not is_section_owner(user):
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

    Os usuários vão sempre com a média (D-43); o dono usa a potência do próprio Hermes.
    """
    return None if is_section_owner(user) else DEFAULT_REASONING_EFFORT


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
