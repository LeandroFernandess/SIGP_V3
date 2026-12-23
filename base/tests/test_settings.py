"""Travas das configurações, verificadas num processo limpo."""

import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

FILE_BACKEND = "django.core.mail.backends.filebased.EmailBackend"


def load_settings(code: str = "EMAIL_FILE_PATH", **env: str) -> subprocess.CompletedProcess[str]:
    """Importa ``core.settings`` com o ambiente dado (o ``.env`` não o sobrescreve)."""
    base = {
        "DJANGO_SECRET_KEY": "teste-sem-valor",
        "DATABASE_URL": "postgres://u:p@127.0.0.1:5432/db",
    }
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "import os, core.settings as s; print(getattr(s, os.environ['SHOW']))",
        ],
        cwd=settings.BASE_DIR,
        env={**os.environ, **base, **env, "SHOW": code},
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


class GoogleSimulatorGateTests(SimpleTestCase):
    """O Google simulado é só para testes: fora de DEBUG o processo não sobe."""

    def test_it_is_off_by_default(self) -> None:
        result = load_settings(
            DEBUG="True", GOOGLE_OAUTH_SIMULATED="", code="GOOGLE_OAUTH_SIMULATED"
        )
        self.assertEqual(result.stdout.strip(), "False", result.stderr)

    def test_it_is_accepted_with_debug(self) -> None:
        result = load_settings(
            DEBUG="True", GOOGLE_OAUTH_SIMULATED="true", code="GOOGLE_OAUTH_SIMULATED"
        )
        self.assertEqual(result.stdout.strip(), "True", result.stderr)

    def test_the_process_does_not_start_without_debug(self) -> None:
        result = load_settings(DEBUG="False", GOOGLE_OAUTH_SIMULATED="true")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GOOGLE_OAUTH_SIMULATED", result.stderr)
