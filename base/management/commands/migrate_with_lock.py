"""Aplica as migrations sob advisory lock (PRD §16.5)."""

from typing import Any

from django.core.management import BaseCommand, call_command
from django.db import connection

# Chave arbitrária e fixa ("SIGP" em ASCII) do lock das migrations.
MIGRATION_LOCK_KEY = 0x53494750


class Command(BaseCommand):
    """Só uma réplica migra por vez; as outras esperam o lock."""

    help = "Executa migrate e createcachetable segurando pg_advisory_lock."

    def handle(self, *args: Any, **options: Any) -> None:
        """Pega o lock, migra e libera."""
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_lock(%s)", [MIGRATION_LOCK_KEY])
            try:
                call_command("migrate", interactive=False, stdout=self.stdout)
                # Idempotente: não faz nada se a tabela do DatabaseCache já existe.
                call_command("createcachetable", stdout=self.stdout)
            finally:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [MIGRATION_LOCK_KEY])
