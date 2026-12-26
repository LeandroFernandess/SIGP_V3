"""Para onde vão as chamadas de cada pessoa (PRD §15.10, CA-16.9).

O destino sai do usuário autenticado no servidor, nunca de um campo do navegador: o dono
(``SIGP01``) vai para o Hermes pessoal dele; os demais, só para o próprio perfil no
container do SIGP.
"""

import hashlib
import hmac
from dataclasses import dataclass, field

from django.conf import settings

from accounts.models import User
from ai.providers import errors
from sections.registry import is_section_owner

#: Começo do nome de todo perfil do SIGP.
PROFILE_PREFIX = "sigp-u-"


@dataclass(frozen=True)
class Destination:
    """Endereço e chave de um Hermes. A chave não aparece no ``repr``."""

    base_url: str
    api_key: str = field(repr=False)


def configured(value: str) -> str:
    """O valor, ou erro se estiver vazio ou for o placeholder do ``.env.example``."""
    if not value or "<" in value:
        raise errors.NotConfigured
    return value.rstrip("/")


def profile_name(user: User) -> str:
    """Pelo UUID: nunca o código nem o e-mail."""
    return f"{PROFILE_PREFIX}{user.user_uuid}"


def profile_key(name: str) -> str:
    """``API_SERVER_KEY`` do perfil, derivada: o provisionador chega à mesma sem guardá-la.

    Raises:
        NotConfigured: sem ``HERMES_API_KEY``.

    """
    secret = configured(settings.HERMES_API_KEY)
    return hmac.new(secret.encode(), f"sigp-profile:{name}".encode(), hashlib.sha256).hexdigest()


def destination_for(user: User) -> Destination:
    """O Hermes desta pessoa.

    Raises:
        NotConfigured: falta configuração do destino.

    """
    if is_section_owner(user):
        return Destination(
            configured(settings.HERMES_OWNER_API_BASE_URL),
            configured(settings.HERMES_OWNER_API_KEY),
        )
    name = profile_name(user)
    return Destination(f"{configured(settings.HERMES_API_BASE_URL)}/p/{name}", profile_key(name))
