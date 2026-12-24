"""Utilitários compartilhados pelos testes."""

import tempfile
from pathlib import Path
from typing import Any

from django.db import connection
from django.test import SimpleTestCase, override_settings

from accounts.models import User
from accounts.services import USER_CODE_SEQUENCE, create_user_with_code

TEST_PASSWORD = "senha-de-teste-123"


def make_user(email: str, **extra: Any) -> User:
    """Cria um usuário pelo mesmo service usado em produção."""
    extra.setdefault("full_name", "Pessoa de Teste")
    return create_user_with_code(email=email, password=TEST_PASSWORD, **extra)


def restart_user_code_sequence(start: int = 1) -> None:
    """Simula um banco novo: o próximo código usa o número ``start``."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT setval(%s, %s, false)", [USER_CODE_SEQUENCE, start])


def use_temporary_media(test: SimpleTestCase) -> Path:
    """``MEDIA_ROOT`` descartável: os testes nunca escrevem no ``media/`` do repositório."""
    directory = tempfile.TemporaryDirectory()
    test.addCleanup(directory.cleanup)
    override = override_settings(MEDIA_ROOT=directory.name)
    override.enable()
    test.addCleanup(override.disable)
    return Path(directory.name)


def stored_files(media: Path) -> list[str]:
    """Os arquivos gravados sob ``media``, em caminhos relativos."""
    return sorted(str(path.relative_to(media)) for path in media.rglob("*") if path.is_file())
