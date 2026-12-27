"""Criação e exclusão dos perfis pelo provisionador do container ``hermes``.

As duas operações são idempotentes. O dono não tem perfil (usa o Hermes pessoal), e no
modo simulado nada sai da máquina.
"""

from typing import Any

import requests
from django.conf import settings

from accounts.models import User
from ai.models import AIModelOption
from ai.providers import errors
from ai.providers.destinations import configured, profile_name
from ai.providers.hermes import CONNECT_TIMEOUT, Transport, default_transport
from sections.registry import is_section_owner

#: Provedor do OpenCode Go no Hermes.
GO_PROVIDER = "opencode-go"
#: ``hermes profile create`` leva alguns segundos.
PROVISION_TIMEOUT = 30


def model_routes() -> dict[str, dict[str, str]]:
    """``model_routes`` do catálogo: apelido → modelo do Go liberado para todos (D-43)."""
    options = AIModelOption.objects.filter(
        active=True, plan=AIModelOption.Plan.GO, available_to_users=True
    )
    return {
        option.alias: {"model": option.key, "provider": GO_PROVIDER}
        for option in options.order_by("key")
    }


def ensure_profile(
    user: User, default_model: str = "", *, transport: Transport | None = None
) -> None:
    """Garante o perfil da pessoa, com as rotas atuais do catálogo.

    ``default_model`` é o modelo do perfil; sem ele, o padrão do catálogo. Com isso, mesmo
    que o Hermes ignore o apelido, a chamada cai num modelo que o SIGP escolheu.

    Raises:
        NotConfigured: provisionador sem endereço ou chave, ou chave recusada.
        ProviderUnavailable: o provisionador não respondeu ou falhou.

    """
    if settings.HERMES_SIMULATED or is_section_owner(user):
        return
    if not settings.HERMES_SHARED_GO_ENABLED:
        raise errors.SharedGoDisabled
    if not default_model:
        default = AIModelOption.objects.filter(
            active=True,
            is_default=True,
            plan=AIModelOption.Plan.GO,
            available_to_users=True,
            zero_retention=True,
        ).first()
        default_model = default.key if default else ""
    effort = getattr(user, "ai_reasoning_effort", "")
    if effort not in User.AIReasoningEffort.values:
        effort = "medium"
    body: dict[str, Any] = {
        "name": profile_name(user),
        "default_model": default_model,
        "model_routes": model_routes(),
        "reasoning_effort": effort,
    }
    _call("POST", "/profiles", (200, 201), transport, json=body)


def delete_profile(user: User, *, transport: Transport | None = None) -> None:
    """Apaga o perfil e o que o Hermes guardou nele; não existir não é erro."""
    if settings.HERMES_SIMULATED or is_section_owner(user):
        return
    _call("DELETE", f"/profiles/{profile_name(user)}", (204, 404), transport)


def _call(
    method: str,
    path: str,
    accepted: tuple[int, ...],
    transport: Transport | None,
    **kwargs: Any,
) -> None:
    base_url = configured(settings.HERMES_PROVISION_URL)
    key = configured(settings.HERMES_PROVISION_KEY)
    try:
        response = (transport or default_transport())(
            method,
            f"{base_url}{path}",
            headers={"Authorization": f"Bearer {key}"},
            timeout=(CONNECT_TIMEOUT, PROVISION_TIMEOUT),
            allow_redirects=False,
            **kwargs,
        )
    except requests.RequestException:
        raise errors.ProviderUnavailable from None
    if response.status_code == 401:
        raise errors.NotConfigured
    if response.status_code not in accepted:
        raise errors.ProviderUnavailable
