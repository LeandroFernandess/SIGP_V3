"""Arquivos de exemplo gerados na hora, um de cada tipo da D-14. Nada é baixado."""

import io
import random
import zipfile
from collections.abc import Mapping

import pillow_heif
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

pillow_heif.register_heif_opener()

OLE2_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
ODS_MIMETYPE = b"application/vnd.oasis.opendocument.spreadsheet"


def image_bytes(
    fmt: str, size: tuple[int, int] = (64, 48), mode: str = "RGB", **save: object
) -> bytes:
    """Imagem lisa no formato pedido (``PNG``, ``JPEG``, ``WEBP``, ``GIF``, ``AVIF``, ``HEIF``)."""
    color = (200, 40, 40, 128)[: len(mode)] if mode in ("RGB", "RGBA") else 1
    buffer = io.BytesIO()
    Image.new(mode, size, color).save(buffer, format=fmt, **save)
    return buffer.getvalue()


def noise_png(side: int = 600) -> bytes:
    """PNG de cerca de 1 MB (ruído não comprime)."""
    pixels = random.Random(7).randbytes(side * side * 3)  # noqa: S311 - só dado de teste
    buffer = io.BytesIO()
    Image.frombytes("RGB", (side, side), pixels).save(buffer, format="PNG")
    return buffer.getvalue()


def zip_bytes(entries: Mapping[str, bytes], stored: tuple[str, ...] = ()) -> bytes:
    """ZIP com as entradas dadas; as de ``stored`` vão sem compressão."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            method = zipfile.ZIP_STORED if name in stored else zipfile.ZIP_DEFLATED
            archive.writestr(name, content, compress_type=method)
    return buffer.getvalue()


def docx_bytes(**extra: bytes) -> bytes:
    """DOCX mínimo."""
    return zip_bytes({"[Content_Types].xml": b"<x/>", "word/document.xml": b"<w/>", **extra})


def xlsx_bytes(**extra: bytes) -> bytes:
    """XLSX mínimo."""
    return zip_bytes({"[Content_Types].xml": b"<x/>", "xl/workbook.xml": b"<w/>", **extra})


def ods_bytes(mimetype: bytes = ODS_MIMETYPE, extra: Mapping[str, bytes] | None = None) -> bytes:
    """ODS mínimo, com o ``mimetype`` sem compressão, como manda o formato."""
    entries = {"mimetype": mimetype, "content.xml": b"<office/>", **(extra or {})}
    return zip_bytes(entries, stored=("mimetype",))


def valid_samples() -> dict[str, bytes]:
    """Um conteúdo válido para cada extensão aceita pelos documentos."""
    jpeg = image_bytes("JPEG")
    return {
        "pdf": b"%PDF-1.7\n1 0 obj<<>>endobj\n%%EOF",
        "jpg": jpeg,
        "jpeg": jpeg,
        "png": image_bytes("PNG"),
        "webp": image_bytes("WEBP"),
        "gif": image_bytes("GIF"),
        "avif": image_bytes("AVIF"),
        "heic": image_bytes("HEIF"),
        "heif": image_bytes("HEIF"),
        "docx": docx_bytes(),
        "xlsx": xlsx_bytes(),
        "xls": OLE2_SIGNATURE + b"\x00" * 504,
        "ods": ods_bytes(),
        "csv": "nome;valor\nágua;1,50\n".encode(),
    }


def upload(
    name: str, content: bytes, content_type: str = "application/octet-stream"
) -> SimpleUploadedFile:
    """Arquivo enviado, com o tipo que o "navegador" quiser declarar."""
    return SimpleUploadedFile(name, content, content_type=content_type)
