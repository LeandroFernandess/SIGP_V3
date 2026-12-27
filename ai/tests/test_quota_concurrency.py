"""Liberar uma reserva enquanto outra pessoa reserva não zera a janela de 5 horas.

Transações e conexões de verdade, como em `todos/tests/test_concurrency.py`.
"""

import time
from concurrent.futures import Future, ThreadPoolExecutor
from threading import Event
from typing import Any

from django.db import connection, transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from accounts.models import User
from ai import services
from ai.models import AIQuotaWindow, AIUsage
from ai.tests.support import AI_SETTINGS
from base.tests.utils import make_user

TIMEOUT = 10
HEALTH = AIUsage.Feature.HEALTH_READ


class ReleaseConcurrencyTests(TransactionTestCase):
    def setUp(self) -> None:
        self.user = make_user("ana@example.com", onboarding_completed_at=timezone.now())
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.addCleanup(self.pool.shutdown)

    def backend_pid(self) -> int:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_backend_pid()")
            pid: int = cursor.fetchone()[0]
        return pid

    def is_blocked(self, pid: int) -> bool:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT wait_event_type = 'Lock' FROM pg_stat_activity WHERE pid = %s",
                [pid],
            )
            row = cursor.fetchone()
        return bool(row and row[0])

    def wait_blocked(self, pid: int, future: Future[Any]) -> None:
        deadline = time.monotonic() + TIMEOUT
        while time.monotonic() < deadline:
            if future.done() or self.is_blocked(pid):
                return
            time.sleep(0.02)
        raise AssertionError("a liberação nem parou numa trava nem terminou")

    @override_settings(
        **{
            **AI_SETTINGS,
            "HEALTH_AI_5H_LIMIT": 2,
            "HEALTH_AI_DAILY_LIMIT": 10,
            "HEALTH_AI_WEEKLY_LIMIT": 100,
        }
    )
    def test_release_waits_for_a_concurrent_reservation_and_keeps_the_window(self) -> None:
        first = services.reserve_usage(self.user, HEALTH, "m")
        started, commit = Event(), Event()

        def holder() -> None:
            try:
                with transaction.atomic():
                    # Trava a pessoa e deixa a reserva por commitar até o teste liberar.
                    services.reserve_usage(User.objects.get(pk=self.user.pk), HEALTH, "m")
                    started.set()
                    if not commit.wait(TIMEOUT):
                        raise AssertionError("o teste não liberou a reserva")
            finally:
                connection.close()

        pid: list[int] = []

        def releaser() -> None:
            try:
                pid.append(self.backend_pid())
                services.release_usage(AIUsage.objects.get(pk=first.pk))
            finally:
                connection.close()

        writing = self.pool.submit(holder)
        self.assertTrue(started.wait(TIMEOUT))
        releasing = self.pool.submit(releaser)
        while not pid:
            self.assertFalse(releasing.done(), "a liberação terminou antes de começar")
            time.sleep(0.01)
        self.wait_blocked(pid[0], releasing)
        self.assertFalse(releasing.done(), "a liberação não esperou a reserva concorrente")
        commit.set()
        writing.result(TIMEOUT)
        releasing.result(TIMEOUT)

        window = AIQuotaWindow.objects.get(user=self.user, feature=HEALTH)
        self.assertIsNotNone(window.five_hour_started_at)
        self.assertEqual(AIUsage.objects.filter(owner=self.user).count(), 1)
