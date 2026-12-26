"""Arquivos privados (PRD §15.4, D-14): caminho, validação, resposta protegida e limpeza.

Nada é servido por URL pública: não há ``MEDIA_URL`` nem rota ``/media/``. Cada app
de domínio usa daqui ``UploadTo`` no campo do arquivo, ``FileValidator`` (ou
``validate_upload``) na entrada, ``protected_file_response`` no download e
``delete_on_commit`` ao trocar ou excluir. O service grava dentro de
``discarding_new_file`` e guarda o nome com ``original_name``.

O conteúdo é conferido sem executar, converter ou descompactar nada; a única
exceção é a foto de perfil, que é regravada (``reencode_image``). O
``content_type`` declarado pelo navegador é sempre ignorado.
"""

import codecs
import logging
import re
import uuid
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from functools import partial
from io import BytesIO
from typing import IO, Any, Protocol

import pillow_heif
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile, File
from django.core.files.storage import Storage
from django.db import transaction
from django.http import FileResponse, Http404
from django.utils.deconstruct import deconstructible
from django.utils.http import content_disposition_header
from PIL import Image, ImageOps

# Ensina o Pillow a abrir HEIC/HEIF, o formato das fotos de iPhone.
pillow_heif.register_heif_opener()

logger = logging.getLogger("base.files")

MEGABYTE = 1024 * 1024
# Limites do PRD §15.4.
AVATAR_MAX_BYTES = 2 * MEGABYTE
DOCUMENT_MAX_BYTES = 10 * MEGABYTE
# Nome do arquivo como a pessoa o enviou, só para mostrar e para o download.
ORIGINAL_NAME_MAX_LENGTH = 255
# Proteção contra "zip bomb" em DOCX, XLSX e ODS: o que o índice declara.
MAX_ZIP_ENTRIES = 1_000
MAX_ZIP_UNCOMPRESSED_BYTES = 100 * MEGABYTE
# Uma imagem pequena em bytes pode ocupar gigabytes ao ser decodificada. O teto geral
# vale para documentos e exames, que só passam pelo ``verify``; a foto de perfil é
# decodificada em memória e tem o seu, menor.
MAX_IMAGE_PIXELS = 50_000_000
AVATAR_MAX_PIXELS = 16_000_000
# Lado maior da foto de perfil regravada (RF04.2).
AVATAR_MAX_SIDE = 512
_AVATAR_QUALITY = 85

IMAGE_EXTENSIONS = ("jpg", "jpeg", "png", "webp", "gif", "avif", "heic", "heif")
OFFICE_EXTENSIONS = ("docx", "xlsx", "xls", "ods", "csv")


@dataclass(frozen=True)
class FilePolicy:
    """O que um envio aceita."""

    kind: str
    # Começa a mensagem de tamanho: "A foto deve ter no máximo 2 MB."
    subject: str
    accepted: str
    extensions: tuple[str, ...]
    max_bytes: int
    max_pixels: int = MAX_IMAGE_PIXELS


AVATAR = FilePolicy(
    "avatar",
    "A foto",
    "JPEG, PNG ou WebP",
    ("jpg", "jpeg", "png", "webp"),
    AVATAR_MAX_BYTES,
    AVATAR_MAX_PIXELS,
)
EXAM = FilePolicy(
    "exam",
    "O arquivo",
    "PDF ou imagem (JPEG, PNG, WebP, GIF, AVIF ou HEIC)",
    ("pdf", *IMAGE_EXTENSIONS),
    DOCUMENT_MAX_BYTES,
)
DOCUMENT = FilePolicy(
    "document",
    "O arquivo",
    "PDF, imagem, DOCX, XLSX, XLS, ODS ou CSV",
    ("pdf", *IMAGE_EXTENSIONS, *OFFICE_EXTENSIONS),
    DOCUMENT_MAX_BYTES,
)
_POLICIES = {policy.kind: policy for policy in (AVATAR, EXAM, DOCUMENT)}

# Formato do Pillow esperado em cada extensão.
_PILLOW_FORMATS = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "gif": "GIF",
    "avif": "AVIF",
    "heic": "HEIF",
    "heif": "HEIF",
}
_AVATAR_FORMATS = ["JPEG", "PNG", "WEBP"]

_PDF_SIGNATURE = b"%PDF-"
_OLE2_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_ZIP_SIGNATURE = b"PK\x03\x04"
_HEIF_BRANDS = {b"heic", b"heix", b"heim", b"heis", b"hevc", b"hevx"}
_AVIF_BRANDS = {b"avif", b"avis"}
# Marcas genéricas do contêiner, usadas tanto por HEIF quanto por AVIF.
_GENERIC_BRANDS = {b"mif1", b"msf1"}

_ODS_MIMETYPE = b"application/vnd.oasis.opendocument.spreadsheet"
_ZIP_MAIN_ENTRY = {"docx": "word/document.xml", "xlsx": "xl/workbook.xml", "ods": "mimetype"}
# No ODS, o que está nestas pastas é macro, menos os índices de biblioteca do Basic,
# que existem sem macro nenhuma.
_ODS_CODE_FOLDERS = ("basic/", "scripts/")
_ODS_LIBRARY_INDEX = re.compile(r"basic/(?:script-lc|[^/]+/script-lb)\.xml")
_DRIVE_LETTER = re.compile(r"[a-z]:")
# Controles que um texto não tem (C0, DEL e C1), fora a tabulação e as quebras de linha.
_CSV_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")

_CONTENT_TYPES = {
    "pdf": "application/pdf",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "gif": "image/gif",
    "avif": "image/avif",
    "heic": "image/heic",
    "heif": "image/heif",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
    "ods": "application/vnd.oasis.opendocument.spreadsheet",
    "csv": "text/csv; charset=utf-8",
}

_SAFE_EXTENSION = re.compile(r"[a-z0-9]{1,8}")


def extension_of(name: str | None) -> str:
    """Devolve a extensão em minúsculas, sem o ponto; vazia quando não há."""
    _, dot, extension = (name or "").rpartition(".")
    return extension.lower() if dot else ""


def content_type_for(name: str) -> str:
    """Tipo MIME do arquivo gravado, pela extensão dele.

    Nunca pelo ``Content-Type`` do navegador. Extensão desconhecida ou ausente vira
    ``application/octet-stream``.
    """
    return _CONTENT_TYPES.get(extension_of(name), "application/octet-stream")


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


@contextmanager
def discarding_new_file() -> Iterator[list[tuple[Storage, str]]]:
    """Apaga o que foi gravado se a escrita não terminar (o banco não levou nada).

    Quem grava acrescenta ``(storage, name)`` à lista que o bloco recebe.
    """
    stored: list[tuple[Storage, str]] = []
    try:
        yield stored
    except BaseException:
        for storage, name in stored:
            # Sem mascarar o erro original se o disco também falhar.
            with suppress(OSError):
                storage.delete(name)
        raise


def _invalid_content(extension: str) -> ValidationError:
    return ValidationError(
        f"O conteúdo do arquivo não é um {extension.upper()} válido.", code="invalid_content"
    )


def _image_too_large(max_pixels: int) -> ValidationError:
    return ValidationError(
        f"A imagem é grande demais. Envie uma de até {max_pixels // 1_000_000} megapixels.",
        code="image_too_large",
    )


def validate_upload(file: File[Any], policy: FilePolicy) -> str:
    """Confere extensão, tamanho e conteúdo real. Devolve a extensão em minúsculas.

    O ponteiro do arquivo volta ao início.

    Raises:
        ValidationError: com ``code`` e mensagem para a pessoa.

    """
    extension = extension_of(file.name)
    if extension not in policy.extensions:
        raise ValidationError(
            f"Tipo de arquivo não aceito. Envie {policy.accepted}.", code="invalid_extension"
        )
    if not file.size:
        raise ValidationError("O arquivo está vazio.", code="empty_file")
    if file.size > policy.max_bytes:
        raise ValidationError(
            f"{policy.subject} deve ter no máximo {policy.max_bytes // MEGABYTE} MB.",
            code="file_too_large",
        )
    try:
        file.seek(0)
        _check_content(file, extension, policy.max_pixels)
    finally:
        file.seek(0)
    return extension


def _check_content(file: File[Any], extension: str, max_pixels: int) -> None:
    if extension in _PILLOW_FORMATS:
        _check_image(file, extension, max_pixels)
    elif extension in _ZIP_MAIN_ENTRY:
        _check_archive(file, extension)
    elif extension == "csv":
        _check_csv(file.read())
    else:
        signature = _PDF_SIGNATURE if extension == "pdf" else _OLE2_SIGNATURE
        if file.read(len(signature)) != signature:
            raise _invalid_content(extension)


def _image_signature_matches(head: bytes, extension: str) -> bool:
    expected = _PILLOW_FORMATS[extension]
    if expected == "JPEG":
        return head.startswith(b"\xff\xd8\xff")
    if expected == "PNG":
        return head.startswith(b"\x89PNG\r\n\x1a\n")
    if expected == "GIF":
        return head.startswith((b"GIF87a", b"GIF89a"))
    if expected == "WEBP":
        return head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    # AVIF e HEIF: a primeira caixa (``ftyp``) diz a marca principal e as compatíveis.
    if head[4:8] != b"ftyp":
        return False
    major = head[8:12]
    end = min(int.from_bytes(head[:4]), len(head))
    compatible = {head[start : start + 4] for start in range(16, end, 4)}
    is_avif = major in _AVIF_BRANDS or (major in _GENERIC_BRANDS and b"avif" in compatible)
    if expected == "AVIF":
        return is_avif
    return major in _HEIF_BRANDS or (major in _GENERIC_BRANDS and not is_avif)


def _open_image(file: IO[bytes], formats: list[str], max_pixels: int) -> Image.Image:
    """Abre só com os decodificadores de ``formats`` e recusa imagens enormes."""
    image = Image.open(file, formats=formats)
    if image.width * image.height > max_pixels:
        raise _image_too_large(max_pixels)
    return image


def _check_image(file: File[Any], extension: str, max_pixels: int) -> None:
    """Assinatura e ``Image.verify()``, sem decodificar os pixels.

    O ``verify`` não garante a imagem íntegra: um JPEG, GIF, AVIF ou HEIC cortado
    pode passar. Só quem decodifica (a foto de perfil) percebe.
    """
    if not _image_signature_matches(file.read(256), extension):
        raise _invalid_content(extension)
    file.seek(0)
    try:
        _open_image(file, [_PILLOW_FORMATS[extension]], max_pixels).verify()
    except ValidationError:
        raise
    except Image.DecompressionBombError as error:
        raise _image_too_large(max_pixels) from error
    except Exception as error:  # os decodificadores levantam tipos variados
        raise _invalid_content(extension) from error


def _check_archive(file: File[Any], extension: str) -> None:
    """DOCX, XLSX e ODS: lê só o índice do ZIP, sem descompactar."""
    if file.read(len(_ZIP_SIGNATURE)) != _ZIP_SIGNATURE:
        raise _invalid_content(extension)
    try:
        with zipfile.ZipFile(file) as archive:
            _check_entries(archive, extension)
    except ValidationError:
        raise
    except Exception as error:  # índice corrompido levanta tipos variados
        raise _invalid_content(extension) from error


def _entry_path(name: str, extension: str) -> str:
    """Nome de entrada do ZIP numa só grafia: ``/``, sem ``.`` nem ``//``, em minúsculas.

    Uma pasta continua terminando em ``/``. Caminho absoluto ou com ``..`` não é de um
    documento de verdade, e o arquivo é recusado.
    """
    path = name.replace("\\", "/").lower()
    parts = [part for part in path.split("/") if part not in ("", ".")]
    if path.startswith("/") or ".." in parts or (parts and _DRIVE_LETTER.match(parts[0])):
        raise _invalid_content(extension)
    folder = "/" if path.endswith("/") else ""
    return "/".join(parts) + folder


def _is_ods_macro(path: str) -> bool:
    return (
        path.startswith(_ODS_CODE_FOLDERS)
        and not path.endswith("/")
        and not _ODS_LIBRARY_INDEX.fullmatch(path)
    )


def _check_entries(archive: zipfile.ZipFile, extension: str) -> None:
    entries = archive.infolist()
    declared = sum(entry.file_size for entry in entries)
    if len(entries) > MAX_ZIP_ENTRIES or declared > MAX_ZIP_UNCOMPRESSED_BYTES:
        raise ValidationError(
            "O conteúdo compactado é grande demais para ser aceito.", code="archive_too_large"
        )
    named = [(_entry_path(entry.filename, extension), entry) for entry in entries]
    paths = [path for path, _ in named]
    if any(path.rsplit("/", 1)[-1] == "vbaproject.bin" for path in paths) or (
        extension == "ods" and any(_is_ods_macro(path) for path in paths)
    ):
        raise ValidationError("Arquivos com macro não são aceitos.", code="macro_not_allowed")
    if _ZIP_MAIN_ENTRY[extension] not in paths:
        raise _invalid_content(extension)
    if extension == "ods":
        # Um só ``mimetype``: com dois, cada leitor poderia ficar com um.
        found = [entry for path, entry in named if path == "mimetype"]
        if len(found) != 1:
            raise _invalid_content(extension)
        # O formato grava o ``mimetype`` sem compressão: lê-lo não descompacta nada.
        mimetype = found[0]
        sizes = (mimetype.file_size, mimetype.compress_size)
        if (
            mimetype.compress_type != zipfile.ZIP_STORED
            or sizes != (len(_ODS_MIMETYPE), len(_ODS_MIMETYPE))
            or archive.read(mimetype) != _ODS_MIMETYPE
        ):
            raise _invalid_content(extension)


def _check_csv(content: bytes) -> None:
    """Texto em UTF-8 ou Windows-1252 (que inclui o Latin-1), sem controles e sem ``<`` no início.

    O CSV do Excel em português sai em Windows-1252 (``€``, aspas curvas, travessão).
    Nada que comece como marcação entra: SVG e HTML nunca (D-14).
    """
    # O BOM sai antes: num 8 bits ele viraria três letras na frente da marcação.
    content = content.removeprefix(codecs.BOM_UTF8)
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = content.decode("cp1252")
        except UnicodeDecodeError as error:
            # Bytes que nem o Windows-1252 tem (0x81, 0x8D, 0x8F, 0x90, 0x9D): não é texto.
            raise _invalid_content("csv") from error
    if _CSV_CONTROL.search(text) or text.lstrip().startswith("<"):
        raise _invalid_content("csv")


@deconstructible(path="base.files.FileValidator")
class FileValidator:
    """``validate_upload`` como validator de campo (``avatar``, ``exam`` ou ``document``)."""

    def __init__(self, kind: str) -> None:
        """Escolhe a política pelo nome, para poder ir a uma migração."""
        self.policy = _POLICIES[kind]

    def __call__(self, value: File[Any]) -> None:
        """Valida o arquivo."""
        validate_upload(value, self.policy)

    def __eq__(self, other: object) -> bool:
        """Mesma política, mesmo validator (evita migrações sem fim)."""
        return isinstance(other, FileValidator) and other.policy == self.policy

    def __hash__(self) -> int:
        """Coerente com a igualdade."""
        return hash(self.policy)


@deconstructible(path="base.files.UploadTo")
class UploadTo:
    """``upload_to`` privado: ``users/<user_uuid>/<section>/<uuid4>.<ext>``.

    Serve ao próprio ``User`` (foto) e a qualquer ``OwnedModel``, cujo dono está em
    ``owner``. Do nome original só sobra a extensão.

    Campos que o usam declaram ``max_length=150``.
    """

    def __init__(self, section: str) -> None:
        """``section`` é a pasta: ``avatar``, ``documents``, ``health``..."""
        self.section = section

    def __call__(self, instance: Any, filename: str) -> str:
        """Caminho novo a cada gravação."""
        owner = getattr(instance, "owner", instance)
        extension = extension_of(filename)
        if not _SAFE_EXTENSION.fullmatch(extension):
            raise ValueError("Arquivo sem extensão utilizável.")
        return f"users/{owner.user_uuid}/{self.section}/{uuid.uuid4()}.{extension}"


class StoredFile(Protocol):
    """O que um ``FieldFile`` oferece."""

    name: str | None
    storage: Storage


def protected_file_response(
    stored: StoredFile, *, inline: bool = False, sandbox: bool = False, filename: str = ""
) -> FileResponse:
    """Entrega um arquivo privado a quem a view **já** autorizou.

    O padrão é o download (``attachment``). ``inline`` serve para a foto regravada
    e para abrir um PDF de exame, este com ``sandbox`` para que nenhum script dele
    rode na origem do SIGP. O ``Content-Type`` sai da extensão com que o servidor
    gravou o arquivo, e o download só leva nome se ``filename`` for informado.

    Raises:
        Http404: não há arquivo, ou ele sumiu do disco.

    """
    if not stored.name:
        raise Http404
    try:
        handle = stored.storage.open(stored.name, "rb")
    except FileNotFoundError as error:
        raise Http404 from error
    response = FileResponse(handle, content_type=content_type_for(stored.name))
    response["Content-Disposition"] = content_disposition_header(not inline, filename) or "inline"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    if sandbox:
        response["Content-Security-Policy"] = "sandbox"
    return response


def delete_on_commit(storage: Storage, name: str) -> None:
    """Apaga o arquivo depois do commit; um rollback o preserva.

    Guarde o ``name`` antes de trocar o campo do model. Vale para troca, remoção e
    exclusão de registros, seções e contas.
    """
    if name:
        transaction.on_commit(partial(_delete, storage, name), robust=True)


def _delete(storage: Storage, name: str) -> None:
    try:
        storage.delete(name)
    except OSError:
        # Sem o caminho: ele identifica o dono.
        logger.error("files.delete_failed")


def reencode_image(file: File[Any], *, max_side: int = AVATAR_MAX_SIDE) -> ContentFile[bytes]:
    """Regrava uma foto JPEG, PNG ou WebP como WebP, sem nenhum metadado.

    A orientação do EXIF é aplicada antes de ele ser descartado, a transparência é
    preservada, o lado maior fica em até ``max_side`` e uma foto pequena não é
    ampliada.

    Raises:
        ValidationError: o conteúdo não pôde ser decodificado.

    """
    buffer = BytesIO()
    try:
        file.seek(0)
        source = _open_image(file, _AVATAR_FORMATS, AVATAR.max_pixels)
        # Sem cópias à toa: cada uma, em 16 megapixels, são mais 64 MB.
        try:
            source.load()
            ImageOps.exif_transpose(source, in_place=True)
            image = source
            if image.mode.startswith("I"):
                # Tons de 16 bits: a conversão direta os saturaria em branco.
                image = image.convert("I").point(lambda value: value * (1 / 256)).convert("L")
            mode = "RGBA" if image.has_transparency_data else "RGB"
            if image.mode != mode:
                image = image.convert(mode)
            image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            image.info.clear()
            image.save(buffer, format="WEBP", quality=_AVATAR_QUALITY, method=4)
        finally:
            source.close()
    except ValidationError:
        raise
    except Image.DecompressionBombError as error:
        raise _image_too_large(AVATAR.max_pixels) from error
    except Exception as error:  # os decodificadores levantam tipos variados
        raise ValidationError(
            "Não foi possível ler a imagem. Tente outra foto.", code="invalid_content"
        ) from error
    return ContentFile(buffer.getvalue(), name="avatar.webp")
