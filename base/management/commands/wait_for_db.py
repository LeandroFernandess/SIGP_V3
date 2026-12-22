"""Espera o PostgreSQL aceitar conexões."""

import time
from argparse import ArgumentParser
from typing import Any

from django.core.management import BaseCommand, CommandError
from django.db import OperationalError, connection


class Command(BaseCommand):
    """``wait_for_db``: usado pelo entrypoint antes das migrations."""

    help = "Espera o banco de dados ficar disponível."

    def add_arguments(self, parser: ArgumentParser) -> None:
        """Define o tempo máximo de espera."""
        parser.add_argument("--timeout", type=int, default=60, help="segundos (padrão: 60)")

    def handle(self, *args: Any, **options: Any) -> None:
        """Tenta conectar uma vez por segundo até o tempo limite."""
        deadline = time.monotonic() + options["timeout"]
        while True:
            try:
                connection.ensure_connection()
                break
            except OperationalError as error:
                if time.monotonic() >= deadline:
                    raise CommandError(
                        f"Banco de dados indisponível após {options['timeout']}s."
                    ) from error
                self.stdout.write("Aguardando o banco de dados...")
                time.sleep(1)
        self.stdout.write(self.style.SUCCESS("Banco de dados disponível."))
