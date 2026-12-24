"""Gravar numa aba enquanto outra desativa a seção: nada sobra numa seção desativada.

Transações e conexões de verdade. Em vez de dormir um tempo e torcer, cada teste
espera até o PostgreSQL dizer que a outra ponta está parada numa trava (ou que ela
terminou sem parar, que é o defeito).
"""

import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from threading import Event
from typing import Any

from django.db import connection, transaction
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import User
from base.tests.utils import make_user
from sections import services as sections
from sections.purge import Impact, PurgeResult, override_section_data
from todos import services
from todos.models import Todo
from todos.section_data import TodoData

TIMEOUT = 10


class Actor:
    """Uma thread com a própria conexão; ``blocked`` diz se ela parou numa trava."""

    def __init__(self, pool: ThreadPoolExecutor) -> None:
        self.pool = pool
        self.pid: int | None = None
        self.started = Event()
        self.future: Future[Any]

    def run(self, work: Callable[[], Any]) -> None:
        def task() -> Any:
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    self.pid = cursor.fetchone()[0]
                self.started.set()
                return work()
            finally:
                connection.close()

        self.future = self.pool.submit(task)

    def wait_until_blocked_or_done(self) -> None:
        if not self.started.wait(TIMEOUT):
            raise AssertionError("a thread não começou")
        deadline = time.monotonic() + TIMEOUT
        while time.monotonic() < deadline:
            if self.future.done() or self.is_blocked():
                return
            time.sleep(0.02)
        raise AssertionError("nem parou numa trava nem terminou")

    def is_blocked(self) -> bool:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT wait_event_type = 'Lock' FROM pg_stat_activity WHERE pid = %s",
                [self.pid],
            )
            row = cursor.fetchone()
        return bool(row and row[0])


class PausingTodoData(TodoData):
    """O handler real, que para depois de um passo até o teste liberar."""

    def __init__(self, pause_on: str) -> None:
        self.pause_on = pause_on
        self.reached = Event()
        self.resume = Event()

    def _pause(self, step: str) -> None:
        if step == self.pause_on:
            self.reached.set()
            if not self.resume.wait(TIMEOUT):
                raise AssertionError("o teste não liberou a desativação")

    def impact(self, user: User) -> Impact:
        result = super().impact(user)
        self._pause("impact")
        return result

    def purge(self, user: User) -> PurgeResult:
        result = super().purge(user)
        self._pause("purge")
        return result


class DisableVersusWriteTests(TransactionTestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com", onboarding_completed_at=timezone.now())
        sections.set_enabled_sections(self.user, ["todos"])
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.addCleanup(self.pool.shutdown)

    def disable(self, confirm: bool) -> Callable[[], None]:
        def work() -> None:
            user = User.objects.get(pk=self.user.pk)
            sections.set_enabled_sections(user, [], confirm_delete=["todos"] if confirm else None)

        return work

    def write(self) -> None:
        services.create_todo(self.user, {"title": "de outra aba"})

    def is_enabled(self) -> bool:
        return sections.is_section_enabled(self.user, "todos")

    def test_a_write_that_arrives_after_the_purge_is_refused(self) -> None:
        """A purga já passou e a transação ainda não terminou: a escrita espera e recusa."""
        Todo.objects.create(owner=self.user, title="antiga")
        handler = PausingTodoData("purge")
        disabler, writer = Actor(self.pool), Actor(self.pool)

        with override_section_data("todos", handler), self.assertLogs("sections", "INFO"):
            disabler.run(self.disable(confirm=True))
            self.assertTrue(handler.reached.wait(TIMEOUT))
            writer.run(self.write)
            writer.wait_until_blocked_or_done()
            handler.resume.set()
            disabler.future.result(TIMEOUT)

        with self.assertRaises(sections.SectionInactive):
            writer.future.result(TIMEOUT)
        self.assertFalse(Todo.objects.exists())
        self.assertFalse(self.is_enabled())

    def test_a_write_between_the_check_and_the_disabling_does_not_survive(self) -> None:
        """Sem dados na checagem não há purga: a escrita não pode entrar depois dela."""
        handler = PausingTodoData("impact")
        disabler, writer = Actor(self.pool), Actor(self.pool)

        with override_section_data("todos", handler):
            disabler.run(self.disable(confirm=False))
            self.assertTrue(handler.reached.wait(TIMEOUT))
            writer.run(self.write)
            writer.wait_until_blocked_or_done()
            handler.resume.set()
            disabler.future.result(TIMEOUT)

        with self.assertRaises(sections.SectionInactive):
            writer.future.result(TIMEOUT)
        self.assertFalse(Todo.objects.exists())
        self.assertFalse(self.is_enabled())

    def held_write(self, written: Event, commit: Event) -> Callable[[], None]:
        """Grava e segura a transação (e a trava da seção) até o teste mandar confirmar."""

        def work() -> None:
            with transaction.atomic():
                self.write()
                written.set()
                if not commit.wait(TIMEOUT):
                    raise AssertionError("o teste não liberou a escrita")

        return work

    def test_a_write_in_progress_is_waited_for_and_then_purged(self) -> None:
        written, commit = Event(), Event()
        writer, disabler = Actor(self.pool), Actor(self.pool)

        with self.assertLogs("sections", "INFO") as logs:
            writer.run(self.held_write(written, commit))
            self.assertTrue(written.wait(TIMEOUT))
            disabler.run(self.disable(confirm=True))
            disabler.wait_until_blocked_or_done()
            self.assertFalse(disabler.future.done(), "a desativação não esperou a escrita")
            commit.set()
            writer.future.result(TIMEOUT)
            disabler.future.result(TIMEOUT)

        self.assertIn("section=todos rows=1", logs.output[0])
        self.assertFalse(Todo.objects.exists())
        self.assertFalse(self.is_enabled())

    def test_a_write_in_progress_without_confirmation_keeps_the_section_on(self) -> None:
        written, commit = Event(), Event()
        writer, disabler = Actor(self.pool), Actor(self.pool)

        writer.run(self.held_write(written, commit))
        self.assertTrue(written.wait(TIMEOUT))
        disabler.run(self.disable(confirm=False))
        disabler.wait_until_blocked_or_done()
        commit.set()
        writer.future.result(TIMEOUT)

        with self.assertRaises(sections.ConfirmDeleteRequired):
            disabler.future.result(TIMEOUT)
        self.assertEqual(Todo.objects.count(), 1)
        self.assertTrue(self.is_enabled())
