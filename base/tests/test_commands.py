"""wait_for_db e migrate_with_lock."""

from io import StringIO
from typing import Any
from unittest import mock

from django.core.management import CommandError, call_command
from django.db import OperationalError, connection
from django.test import TestCase

WAIT_MODULE = "base.management.commands.wait_for_db"
MIGRATE_MODULE = "base.management.commands.migrate_with_lock"


class WaitForDbTests(TestCase):
    def test_returns_as_soon_as_the_database_answers(self) -> None:
        output = StringIO()
        call_command("wait_for_db", stdout=output)
        self.assertIn("disponível", output.getvalue())

    def test_retries_until_the_connection_works(self) -> None:
        with (
            mock.patch(
                f"{WAIT_MODULE}.connection.ensure_connection",
                side_effect=[OperationalError, OperationalError, None],
            ) as ensure,
            mock.patch(f"{WAIT_MODULE}.time.sleep"),
        ):
            call_command("wait_for_db", stdout=StringIO())
        self.assertEqual(ensure.call_count, 3)

    def test_gives_up_after_the_timeout(self) -> None:
        with (
            mock.patch(f"{WAIT_MODULE}.connection.ensure_connection", side_effect=OperationalError),
            self.assertRaisesMessage(CommandError, "indisponível"),
        ):
            call_command("wait_for_db", "--timeout=0", stdout=StringIO())


class MigrateWithLockTests(TestCase):
    def advisory_locks(self) -> int:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT count(*) FROM pg_locks "
                "WHERE locktype = 'advisory' AND pid = pg_backend_pid()"
            )
            return int(cursor.fetchone()[0])

    def test_migrate_runs_while_holding_the_advisory_lock(self) -> None:
        held: list[tuple[str, int]] = []

        def fake_command(name: str, *args: Any, **kwargs: Any) -> None:
            held.append((name, self.advisory_locks()))

        with mock.patch(f"{MIGRATE_MODULE}.call_command", side_effect=fake_command):
            call_command("migrate_with_lock", stdout=StringIO())

        # A tabela do DatabaseCache (limite de tentativas) sai do mesmo lock.
        self.assertEqual(held, [("migrate", 1), ("createcachetable", 1)])
        self.assertEqual(self.advisory_locks(), 0)
