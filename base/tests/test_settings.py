"""Travas das configurações, verificadas num processo limpo."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

FILE_BACKEND = "django.core.mail.backends.filebased.EmailBackend"


def load_settings(code: str = "EMAIL_FILE_PATH", **env: str) -> subprocess.CompletedProcess[str]:
    """Importa ``core.settings`` com o ambiente dado (o ``.env`` não o sobrescreve)."""
    base = {
        "DJANGO_SECRET_KEY": "teste-sem-valor",
        "DATABASE_URL": "postgres://u:p@127.0.0.1:5432/db",
    }
    # Os simuladores ficam fora do ambiente herdado: o CI liga o Google na etapa
    # inteira, e cada caso aqui manda só o que quer testar (senão um gate esconde o outro).
    inherited = {
        name: value
        for name, value in os.environ.items()
        if name not in {"GOOGLE_OAUTH_SIMULATED", "PLUGGY_SIMULATED"}
    }
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "import os, core.settings as s; print(getattr(s, os.environ['SHOW']))",
        ],
        cwd=settings.BASE_DIR,
        env={**inherited, **base, **env, "SHOW": code},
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


class PluggySimulatorGateTests(SimpleTestCase):
    """A Pluggy simulada é só para testes: fora de DEBUG o processo não sobe."""

    def test_it_is_off_by_default(self) -> None:
        result = load_settings(DEBUG="True", PLUGGY_SIMULATED="", code="PLUGGY_SIMULATED")
        self.assertEqual(result.stdout.strip(), "False", result.stderr)

    def test_it_is_accepted_with_debug(self) -> None:
        result = load_settings(DEBUG="True", PLUGGY_SIMULATED="true", code="PLUGGY_SIMULATED")
        self.assertEqual(result.stdout.strip(), "True", result.stderr)

    def test_the_process_does_not_start_without_debug(self) -> None:
        result = load_settings(DEBUG="False", PLUGGY_SIMULATED="true")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PLUGGY_SIMULATED", result.stderr)


class FinancesSettingsTests(SimpleTestCase):
    def test_the_owner_code_defaults_to_the_first_account(self) -> None:
        result = load_settings(DEBUG="True", FINANCES_OWNER_CODE="", code="FINANCES_OWNER_CODE")
        self.assertEqual(result.stdout.strip(), "SIGP01", result.stderr)

    def test_the_credentials_accept_docker_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            for name in ("PLUGGY_CLIENT_ID", "PLUGGY_CLIENT_SECRET", "PLUGGY_ITEM_ID"):
                with self.subTest(name=name):
                    secret = Path(folder) / name
                    secret.write_text(f"do-arquivo-{name}\n", encoding="utf-8")
                    result = load_settings(
                        DEBUG="True",
                        code=name,
                        **{name: "do-ambiente", f"{name}_FILE": str(secret)},
                    )
                    self.assertEqual(result.stdout.strip(), f"do-arquivo-{name}", result.stderr)
