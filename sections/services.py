"""Regras da escolha de seções e da exclusão de dados (RF03, D-09)."""

import logging
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied

from accounts.models import User
from base.api import SectionEnabled
from sections import registry
from sections.models import SectionPreference
from sections.purge import Impact, PurgeResult, get_section_data

logger = logging.getLogger("sections")

MEGABYTE = 1024 * 1024


class ConfirmDeleteRequired(APIException):
    """A desativação apagaria dados e não veio confirmada (RF03.5)."""

    status_code = 400
    default_code = "confirm_delete_required"
    default_detail = "Confirme a exclusão dos dados para desativar a seção."


class SectionInactive(PermissionDenied):
    """Gravação recusada: a seção não está ativa (a mesma resposta do ``SectionEnabled``)."""

    default_code = "section_inactive"
    default_detail = SectionEnabled.message


@dataclass(frozen=True)
class CatalogEntry:
    """Uma seção do catálogo vista por um usuário."""

    key: str
    label: str
    description: str
    icon: str
    path: str
    available: bool
    enabled: bool


@dataclass(frozen=True)
class SectionImpact:
    """O que a pessoa perde ao desativar uma seção."""

    key: str
    label: str
    has_data: bool
    records: int
    files: int
    size_bytes: int
    details: tuple[str, ...]


def is_available_to(user: User, key: str) -> bool:
    """Se a seção está no catálogo desta pessoa e pode ser ativada por ela."""
    section = registry.find_section(key)
    return section is not None and section.available and registry.is_visible_to(section, user)


def enabled_keys(user: User) -> list[str]:
    """Seções ativas e disponíveis para a pessoa, na ordem do catálogo.

    Uma preferência antiga de seção que deixou de valer para ela é ignorada.
    """
    chosen = set(
        SectionPreference.objects.for_user(user)
        .filter(is_enabled=True)
        .values_list("section_key", flat=True)
    )
    return [s.key for s in registry.SECTIONS if s.key in chosen and is_available_to(user, s.key)]


def is_section_enabled(user: User, key: str) -> bool:
    """Se o usuário ativou a seção e ela continua disponível."""
    return key in enabled_keys(user)


@contextmanager
def section_write(user: User, key: str) -> Iterator[None]:
    """Transação de escrita nos dados da seção ``key`` de ``user``.

    Toda gravação de uma app de seção (criar, editar, excluir e ações) roda
    dentro deste bloco. Ele trava a linha de ``SectionPreference`` até o fim da
    transação: a desativação, que atualiza essa linha antes de apagar os dados,
    espera a gravação em andamento, e a gravação que chega durante ela espera e
    encontra a seção desativada. Assim nenhum registro sobra numa seção
    desativada (D-09).

    Raises:
        SectionInactive: seção desativada, indisponível ou nunca ativada.

    """
    with transaction.atomic():
        # Sem ``is_enabled`` no filtro: depois de esperar a trava, o PostgreSQL
        # devolve a versão nova da linha, e é ela que decide.
        preference = (
            SectionPreference.objects.for_user(user)
            .select_for_update()
            .filter(section_key=key)
            .first()
        )
        if preference is None or not preference.is_enabled or not is_available_to(user, key):
            raise SectionInactive
        yield


def catalog_for(user: User) -> list[CatalogEntry]:
    """O catálogo de quem pergunta, marcando o que ela ativou."""
    enabled = set(enabled_keys(user))
    return [
        CatalogEntry(
            key=s.key,
            label=s.label,
            description=s.description,
            icon=s.icon,
            path=s.path,
            available=s.available,
            enabled=s.key in enabled,
        )
        for s in registry.SECTIONS
        if registry.is_visible_to(s, user)
    ]


def impact_of(user: User, key: str) -> SectionImpact:
    """O que há na seção para este usuário.

    Raises:
        ValidationError: seção desconhecida ou indisponível.

    """
    _validated(user, [key], "key")
    section = registry.find_section(key)
    assert section is not None  # noqa: S101 - garantido pela validação acima
    handler = get_section_data(key)
    impact = handler.impact(user) if handler else Impact()
    return SectionImpact(
        key=key,
        label=section.label,
        has_data=impact.records > 0 or impact.files > 0,
        records=impact.records,
        files=impact.files,
        size_bytes=impact.size_bytes,
        details=impact.details or _default_details(impact),
    )


def purge_section(user: User, key: str) -> None:
    """Apaga os dados do usuário na seção; os arquivos saem depois do commit.

    Raises:
        ValidationError: seção desconhecida ou indisponível.

    """
    _validated(user, [key], "key")
    handler = get_section_data(key)
    with transaction.atomic():
        result = handler.purge(user) if handler else PurgeResult()
        # ``robust``: uma falha aqui não pode impedir a limpeza das outras seções.
        transaction.on_commit(partial(_finish_purge, user.pk, key, result), robust=True)


def set_enabled_sections(
    user: User,
    keys: Iterable[str],
    confirm_delete: str | Iterable[str] | None = None,
) -> None:
    """Grava o conjunto completo de seções ativas (RF03.4 e RF03.5).

    Desativar uma seção com dados exige a chave dela em ``confirm_delete``; sem
    isso nada muda. A primeira gravação conclui o onboarding (RF03.3).
    Seções indisponíveis não são tocadas.

    Raises:
        ValidationError: chave desconhecida ou indisponível, por campo.
        ConfirmDeleteRequired: desativação com dados sem confirmação.

    """
    wanted = _validated(user, keys, "enabled")
    if isinstance(confirm_delete, str):
        confirm_delete = [confirm_delete]
    confirmed = _validated(user, confirm_delete or (), "confirm_delete")

    with transaction.atomic():
        # Uma gravação por vez para cada pessoa. ``no_key`` não bloqueia quem só
        # referencia o usuário por chave estrangeira.
        locked = User.objects.select_for_update(no_key=True).get(pk=user.pk)
        current = enabled_keys(locked)
        removed = [key for key in current if key not in wanted]
        # Antes de contar e apagar: o UPDATE trava as linhas que o ``section_write``
        # também trava. A gravação em andamento é esperada (e entra na contagem); a
        # que chegar depois espera o fim daqui e encontra a seção desativada. Se a
        # confirmação faltar, a transação volta atrás e a seção continua ativa.
        SectionPreference.objects.for_user(locked).filter(section_key__in=removed).update(
            is_enabled=False, updated_at=timezone.now()
        )
        blocked = [
            impact
            for impact in (impact_of(locked, key) for key in removed if key not in confirmed)
            if impact.has_data
        ]
        if blocked:
            labels = ", ".join(f"“{impact.label}”" for impact in blocked)
            raise ConfirmDeleteRequired(
                f"Desativar {labels} apaga os dados. Confirme a exclusão para continuar."
            )

        for key in removed:
            if key in confirmed:
                purge_section(locked, key)
        for key in wanted.difference(current):
            SectionPreference.objects.update_or_create(
                owner=locked, section_key=key, defaults={"is_enabled": True}
            )
        if locked.onboarding_completed_at is None:
            locked.onboarding_completed_at = timezone.now()
            locked.save(update_fields=["onboarding_completed_at", "updated_at"])

    user.onboarding_completed_at = locked.onboarding_completed_at


def _validated(user: User, keys: Iterable[str], field: str) -> set[str]:
    """As chaves, desde que a pessoa possa ativar todas."""
    chosen = set(keys)
    refused = sorted(key for key in chosen if not is_available_to(user, key))
    if refused:
        message = f"Seção desconhecida ou indisponível: {', '.join(refused)}."
        raise ValidationError({field: [message]})
    return chosen


def _default_details(impact: Impact) -> tuple[str, ...]:
    """Linhas genéricas para um handler que só informou números."""
    lines = []
    if impact.records:
        lines.append(f"{impact.records} registro{'s' if impact.records > 1 else ''}")
    if impact.files:
        line = f"{impact.files} arquivo{'s' if impact.files > 1 else ''}"
        if impact.size_bytes:
            line += f", {human_size(impact.size_bytes)}"
        lines.append(line)
    return tuple(lines)


def human_size(size: int) -> str:
    """Tamanho curto em pt-BR, para as linhas de impacto: "1,2 MB" ou "300 KB"."""
    if size >= MEGABYTE:
        return f"{size / MEGABYTE:.1f}".removesuffix(".0").replace(".", ",") + " MB"
    return f"{max(1, round(size / 1024))} KB"


def _finish_purge(user_id: int, key: str, result: PurgeResult) -> None:
    """Depois do commit: apaga os arquivos e registra o evento, sem conteúdo (D-09)."""
    removed = 0
    for file in result.files:
        try:
            file.storage.delete(file.name)
        except OSError:
            # Sem o nome do arquivo: ele pode dizer do que se trata.
            logger.warning("sections.purge_file_failed user=%s section=%s", user_id, key)
        else:
            removed += 1
    logger.info(
        "sections.purge user=%s section=%s rows=%s files=%s", user_id, key, result.rows, removed
    )
