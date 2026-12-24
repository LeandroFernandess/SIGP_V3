"""Contrato pelo qual cada app de seção mostra o próprio cartão no Início (RF06).

A app registra no ``AppConfig.ready()`` uma função ``provider(user) -> CardContent``::

    register_card("todos", todo_card)

Seção sem registro não tem cartão. Este módulo não importa models, para poder
ser usado no ``ready()``.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.core.exceptions import ImproperlyConfigured

from sections.registry import find_section

if TYPE_CHECKING:
    from accounts.models import User


@dataclass(frozen=True)
class CardContent:
    """O resumo da seção para um usuário.

    ``summary`` é a linha pronta ("3 pendentes"); ``count`` é o número dela, ou
    ``None`` quando o resumo não é uma contagem (um valor em reais, por exemplo).
    """

    count: int | None
    summary: str


type CardProvider = Callable[[User], CardContent]

_providers: dict[str, CardProvider] = {}


def register_card(key: str, provider: CardProvider) -> None:
    """Registra o cartão da seção ``key``.

    Raises:
        ImproperlyConfigured: chave fora do catálogo, ou já registrada com outra função.

    """
    if find_section(key) is None:
        raise ImproperlyConfigured(f"Seção fora do catálogo: {key!r}.")
    if _providers.get(key, provider) is not provider:
        raise ImproperlyConfigured(f"A seção {key!r} já tem um cartão.")
    _providers[key] = provider


def get_card(key: str) -> CardProvider | None:
    """Função do cartão da seção, ou ``None``."""
    return _providers.get(key)
