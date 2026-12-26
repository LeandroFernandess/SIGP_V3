"""Acesso ao Hermes: destino por usuário, cliente e perfis."""

from django.conf import settings

from accounts.models import User
from ai.providers.destinations import Destination, destination_for, profile_key, profile_name
from ai.providers.hermes import ChatResult, HermesClient
from ai.providers.profiles import delete_profile, ensure_profile
from ai.providers.simulated import SimulatedHermes

__all__ = [
    "ChatResult",
    "Destination",
    "HermesClient",
    "SimulatedHermes",
    "client_for",
    "delete_profile",
    "destination_for",
    "ensure_profile",
    "profile_key",
    "profile_name",
]


def client_for(user: User) -> HermesClient | SimulatedHermes:
    """O cliente do Hermes desta pessoa (simulado com ``HERMES_SIMULATED``).

    Raises:
        NotConfigured: falta configuração do destino.

    """
    if settings.HERMES_SIMULATED:
        return SimulatedHermes()
    destination = destination_for(user)
    return HermesClient(destination.base_url, destination.api_key)
