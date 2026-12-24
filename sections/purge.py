"""Contrato pelo qual cada app de seção diz o que apagar ao ser desativada (D-09).

A app implementa :class:`SectionData` e o registra no ``AppConfig.ready()``::

    register_section_data("todos", TodoData())

Sem handler, a seção não tem dados: o impacto é zero e nada é apagado.

Este módulo não importa models, para poder ser usado no ``ready()``.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, NamedTuple, Protocol

from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import Storage

from sections.registry import find_section

if TYPE_CHECKING:
    from accounts.models import User


@dataclass(frozen=True)
class Impact:
    """O que se perde ao desativar a seção.

    ``details`` são linhas prontas para a tela, só com contagens e tamanhos
    (ex.: ``"37 tarefas"``), nunca com o conteúdo dos registros. Sem elas, o
    serviço monta as linhas a partir de ``records``, ``files`` e ``size_bytes``.
    """

    records: int = 0
    files: int = 0
    size_bytes: int = 0
    details: tuple[str, ...] = ()


class StoredFile(NamedTuple):
    """Arquivo a apagar depois do commit."""

    storage: Storage
    name: str


@dataclass(frozen=True)
class PurgeResult:
    """Quantos registros foram apagados e quais arquivos ainda faltam apagar."""

    rows: int = 0
    files: tuple[StoredFile, ...] = ()


class SectionData(Protocol):
    """Os dados de uma seção, sempre limitados ao usuário informado."""

    def impact(self, user: User) -> Impact:
        """Conta o que ``user`` tem na seção, sem alterar nada."""
        ...

    def purge(self, user: User) -> PurgeResult:
        """Apaga os registros de ``user``.

        Roda dentro da transação do serviço. Não apague arquivos aqui: devolva-os
        em ``files``, e o serviço os apaga depois do commit.
        """
        ...


_handlers: dict[str, SectionData] = {}


def register_section_data(key: str, handler: SectionData) -> None:
    """Registra o handler da seção ``key``.

    Raises:
        ImproperlyConfigured: chave fora do catálogo, ou já registrada por outro handler.

    """
    if find_section(key) is None:
        raise ImproperlyConfigured(f"Seção fora do catálogo: {key!r}.")
    if _handlers.get(key, handler) is not handler:
        raise ImproperlyConfigured(f"A seção {key!r} já tem um handler de dados.")
    _handlers[key] = handler


def unregister_section_data(key: str) -> None:
    """Remove o handler da seção, se houver."""
    _handlers.pop(key, None)


def get_section_data(key: str) -> SectionData | None:
    """Devolve o handler da seção, ou ``None``."""
    return _handlers.get(key)


@contextmanager
def override_section_data(key: str, handler: SectionData | None) -> Iterator[None]:
    """Troca (ou remove, com ``None``) o handler só dentro do bloco. Para testes."""
    previous = _handlers.get(key)
    if handler is None:
        _handlers.pop(key, None)
    else:
        _handlers[key] = handler
    try:
        yield
    finally:
        if previous is None:
            _handlers.pop(key, None)
        else:
            _handlers[key] = previous
