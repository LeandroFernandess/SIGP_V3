"""Travas das configurações, verificadas num processo limpo."""

import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

FILE_BACKEND = "django.core.mail.backends.filebased.EmailBackend"


def load_settings(**env: str) -> subprocess.CompletedProcess[str]:
    """Importa ``core.settings`` com o ambiente dado (o ``.env`` não o sobrescreve)."""
    base = {
        "DJANGO_SECRET_KEY": "teste-sem-valor",
        "DATABASE_URL": "postgres://u:p@127.0.0.1:5432/db",
    }
    return subprocess.run(
        [sys.executable, "-c", "import core.settings as s; print(s.EMAIL_FILE_PATH)"],
        cwd=settings.BASE_DIR,
        env={**os.environ, **base, **env},
        capture_output=True,
        text=True,
        check=False,
    )


class DevelopmentMailTests(SimpleTestCase):
    """E-mail em arquivo guarda links de redefinição: só em desenvolvimento."""

    def test_the_file_backend_is_accepted_with_debug(self) -> None:
        result = load_settings(DEBUG="True", EMAIL_BACKEND=FILE_BACKEND)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(settings.BASE_DIR / ".mail"))

    def test_the_file_backend_does_not_exist_without_debug(self) -> None:
        result = load_settings(DEBUG="False", EMAIL_BACKEND=FILE_BACKEND)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("só para desenvolvimento", result.stderr)
