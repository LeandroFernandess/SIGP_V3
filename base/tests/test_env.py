"""Leitura de variáveis e Docker secrets."""

import os
import tempfile
from unittest import mock

from django.test import SimpleTestCase

from core.env import database_url, env_bool, env_list, env_value


class EnvValueTests(SimpleTestCase):
    def test_file_variant_wins_over_plain_variable(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".secret") as handle:
            handle.write("from-file\n")
            handle.flush()
            with mock.patch.dict(os.environ, {"DEMO": "from-env", "DEMO_FILE": handle.name}):
                self.assertEqual(env_value("DEMO"), "from-file")

    def test_plain_variable_and_default(self) -> None:
        with mock.patch.dict(os.environ, {"DEMO": "from-env"}, clear=True):
            self.assertEqual(env_value("DEMO"), "from-env")
            self.assertEqual(env_value("MISSING", "fallback"), "fallback")

    def test_bool_and_list_parsing(self) -> None:
        with mock.patch.dict(os.environ, {"FLAG": "True", "HOSTS": "a, b,,c"}, clear=True):
            self.assertIs(env_bool("FLAG", False), True)
            self.assertIs(env_bool("MISSING", True), True)
            self.assertEqual(env_list("HOSTS"), ["a", "b", "c"])

    def test_database_url_is_built_from_secret_parts(self) -> None:
        with tempfile.NamedTemporaryFile("w") as handle:
            handle.write("p@ss/word\n")
            handle.flush()
            parts = {
                "POSTGRES_USER": "sigp",
                "POSTGRES_DB": "sigp",
                "POSTGRES_PASSWORD_FILE": handle.name,
            }
            with mock.patch.dict(os.environ, parts, clear=True):
                self.assertEqual(database_url(), "postgres://sigp:p%40ss%2Fword@db:5432/sigp")
