"""Regras dos documentos.

Toda escrita passa pela trava da seção e filtra pelo dono. O arquivo gravado numa
escrita que falha é descartado; o substituído ou excluído só sai do disco depois
do commit.
"""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from typing import Any

from django.core.files.base import File
from django.db import models
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404

from accounts.models import User
from base.files import IMAGE_EXTENSIONS, content_type_for, delete_on_commit, extension_of
from documents.models import ORIGINAL_NAME_MAX_LENGTH, Document
from sections.services import section_write

SECTION_KEY = "documents"


class FileKind(models.TextChoices):
    """Família do arquivo, para o ícone da tela."""

    PDF = "pdf", "PDF"
    IMAGE = "image", "Imagem"
    SPREADSHEET = "spreadsheet", "Planilha"
    DOCUMENT = "document", "Documento"


_KINDS: dict[str, FileKind] = {
    "pdf": FileKind.PDF,
    **dict.fromkeys(IMAGE_EXTENSIONS, FileKind.IMAGE),
    **dict.fromkeys(("xlsx", "xls", "ods", "csv"), FileKind.SPREADSHEET),
    "docx": FileKind.DOCUMENT,
}


def file_kind(name: str) -> FileKind:
    """Família do arquivo pela extensão gravada; o desconhecido é documento."""
    return _KINDS.get(extension_of(name), FileKind.DOCUMENT)


def original_name(name: str) -> str:
    """Devolve o nome que a pessoa deu ao arquivo, sem caminho nem controles.

    Sobra só o que vem depois da última barra, normal ou invertida. Sem nada antes da
    extensão, o nome vira ``arquivo.<ext>``. Um nome maior que a coluna é cortado,
    preservando a extensão.
    """
    base = name.replace("\\", "/").rsplit("/", 1)[-1]
    base = "".join(char for char in base if char.isprintable()).strip()
    stem, dot, extension = base.rpartition(".")
    if not dot:
        return base[:ORIGINAL_NAME_MAX_LENGTH] or "arquivo"
    if not stem.strip():
        return f"arquivo.{extension.lower()}"
    suffix = f".{extension}"
    return stem[: ORIGINAL_NAME_MAX_LENGTH - len(suffix)] + suffix


def filter_documents(
    queryset: QuerySet[Document], *, category: str | None = None, search: str | None = None
) -> QuerySet[Document]:
    """Aplica os filtros da listagem; sem valor, o filtro não entra.

    A busca é só pelo nome, sem diferenciar maiúsculas.
    """
    if category:
        queryset = queryset.filter(category=category)
    if search:
        queryset = queryset.filter(name__icontains=search)
    return queryset


def count_documents(user: User) -> int:
    """Quantos documentos a pessoa tem."""
    return Document.objects.for_user(user).count()


def create_document(user: User, data: Mapping[str, Any]) -> Document:
    """Grava o arquivo e o documento do usuário. ``data`` traz o ``file``."""
    fields = dict(data)
    upload = fields.pop("file")
    with _discarding_new_file() as stored, section_write(user, SECTION_KEY):
        document = Document(**fields, owner=user)
        _attach(document, upload, stored)
        document.save()
        return document


def update_document(user: User, pk: int, data: Mapping[str, Any]) -> Document:
    """Grava os campos informados; com ``file``, troca o arquivo.

    O arquivo antigo sai do disco depois do commit.
    """
    fields = dict(data)
    upload = fields.pop("file", None)
    with _discarding_new_file() as stored, section_write(user, SECTION_KEY):
        # A trava da seção serializa as escritas da pessoa: o nome antigo é o atual.
        document = _own(user, pk)
        document.owner = user
        for field, value in fields.items():
            setattr(document, field, value)
        if upload is not None:
            previous = document.file.name
            _attach(document, upload, stored)
            delete_on_commit(document.file.storage, previous)
        document.save()
        return document


def delete_document(user: User, pk: int) -> None:
    """Exclui o documento; o arquivo sai do disco depois do commit (CA-11.2)."""
    with section_write(user, SECTION_KEY):
        document = _own(user, pk)
        delete_on_commit(document.file.storage, document.file.name)
        document.delete()


def _attach(document: Document, upload: File[Any], stored: list[tuple[Any, str]]) -> None:
    """Grava o arquivo no disco e preenche os dados dele no documento."""
    name = original_name(upload.name or "")
    size = upload.size
    document.file.save(upload.name or name, upload, save=False)
    stored.append((document.file.storage, document.file.name))
    document.original_filename = name
    # Pela extensão com que o servidor gravou, nunca pelo que o navegador disse.
    document.content_type = content_type_for(document.file.name)
    document.size_bytes = size


@contextmanager
def _discarding_new_file() -> Iterator[list[tuple[Any, str]]]:
    """Apaga o que foi gravado se a escrita não terminar (o banco não levou nada)."""
    stored: list[tuple[Any, str]] = []
    try:
        yield stored
    except BaseException:
        for storage, name in stored:
            # Sem mascarar o erro original se o disco também falhar.
            with suppress(OSError):
                storage.delete(name)
        raise


def _own(user: User, pk: int) -> Document:
    """Busca o documento do usuário; o de outra pessoa é como se não existisse (404)."""
    return get_object_or_404(Document.objects.for_user(user), pk=pk)
