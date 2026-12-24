"""Monta os cartões do Início (RF06): só resume o que as seções ativas têm."""

from dataclasses import dataclass

from accounts.models import User
from dashboard.cards import get_card
from sections import registry
from sections.services import enabled_keys


@dataclass(frozen=True)
class DashboardCard:
    """Um cartão: a seção, como levar a ela e o resumo do usuário."""

    key: str
    label: str
    icon: str
    path: str
    count: int | None
    summary: str


def cards_for(user: User) -> list[DashboardCard]:
    """Cartões das seções ativas que já têm um, na ordem do catálogo."""
    result = []
    for key in enabled_keys(user):
        provider = get_card(key)
        section = registry.find_section(key)
        if provider is None or section is None:
            continue
        content = provider(user)
        result.append(
            DashboardCard(
                key=key,
                label=section.label,
                icon=section.icon,
                path=section.path,
                count=content.count,
                summary=content.summary,
            )
        )
    return result
