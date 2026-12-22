"""Limite de tentativas no DatabaseCache (RF01.4)."""

from concurrent.futures import ThreadPoolExecutor
from typing import Any
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.db import connections
from django.test import SimpleTestCase, TestCase, TransactionTestCase

from accounts.attempts import TooManyAttempts, start_attempt

NOW = 1_800_000_000.0
MINUTE = 60


class AttemptTests(TestCase):
    def setUp(self) -> None:
        patcher = mock.patch("accounts.attempts.time.time", return_value=NOW)
        self.clock = patcher.start()
        self.addCleanup(patcher.stop)

    def at(self, minutes: float) -> None:
        self.clock.return_value = NOW + minutes * MINUTE

    def fail_attempts(
        self, identifier: str = "SIGP01", ip: str = "10.0.0.1", times: int = 1
    ) -> None:
        for _ in range(times):
            start_attempt("login", identifier=identifier, ip=ip).commit()

    def assert_blocked(self, identifier: str = "SIGP01", ip: str = "10.0.0.1") -> None:
        with self.assertRaises(TooManyAttempts):
            start_attempt("login", identifier=identifier, ip=ip)

    def assert_allowed(self, identifier: str = "SIGP01", ip: str = "10.0.0.1") -> None:
        start_attempt("login", identifier=identifier, ip=ip).release()

    def test_four_failures_do_not_block(self) -> None:
        self.fail_attempts(times=4)
        self.assert_allowed()

    def test_five_failures_block_the_identifier_from_any_address(self) -> None:
        for index in range(5):
            self.fail_attempts(ip=f"10.0.0.{index}")
        self.assert_blocked(ip="10.9.9.9")
        self.assert_allowed(identifier="SIGP02", ip="10.9.9.9")

    def test_five_failures_block_the_address_for_any_identifier(self) -> None:
        for index in range(5):
            self.fail_attempts(identifier=f"SIGP0{index}")
        self.assert_blocked(identifier="SIGP09")
        self.assert_allowed(identifier="SIGP09", ip="10.9.9.9")

    def test_the_block_lasts_fifteen_minutes_and_is_not_extended_by_retries(self) -> None:
        self.fail_attempts(times=5)
        self.at(10)
        self.assert_blocked()
        self.at(14.9)
        self.assert_blocked()
        self.at(15.1)
        self.assert_allowed()

    def test_the_block_starts_at_the_fifth_failure(self) -> None:
        self.fail_attempts(times=4)
        self.at(14)
        self.fail_attempts()
        self.at(28)
        self.assert_blocked()
        self.at(29.1)
        self.assert_allowed()

    def test_old_failures_leave_the_window(self) -> None:
        self.fail_attempts(times=4)
        self.at(16)
        self.fail_attempts()
        self.assert_allowed()

    def test_success_clears_the_identifier_but_not_the_address(self) -> None:
        self.fail_attempts(times=4)
        self.assert_allowed()
        self.fail_attempts(identifier="SIGP01", ip="10.0.0.2", times=4)
        self.assert_allowed(ip="10.0.0.3")  # o código foi zerado pelo sucesso
        self.fail_attempts(identifier="SIGP05")  # quinta falha do 10.0.0.1
        self.assert_blocked(identifier="SIGP06")

    def test_scopes_are_counted_separately(self) -> None:
        self.fail_attempts(times=5)
        start_attempt("reset", identifier="SIGP01", ip="10.0.0.1").release()

    def test_message_is_in_portuguese_and_the_status_is_429(self) -> None:
        self.fail_attempts(times=5)
        with self.assertRaises(TooManyAttempts) as raised:
            start_attempt("login", identifier="SIGP01", ip="10.0.0.1")
        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(raised.exception.get_codes(), "too_many_attempts")
        self.assertIn("15 minutos", str(raised.exception.detail))

    def test_keys_do_not_store_what_was_typed(self) -> None:
        with mock.patch.object(cache, "set", wraps=cache.set) as stored:
            self.fail_attempts(identifier="alguem@example.com", ip="203.0.113.7")
        keys = " ".join(str(call.args[0]) for call in stored.call_args_list)
        self.assertNotIn("alguem", keys)


class ConcurrentAttemptTests(TransactionTestCase):
    """Rajadas em paralelo não passam do limite."""

    def setUp(self) -> None:
        cache.clear()
        self.addCleanup(cache.clear)

    def test_parallel_attempts_are_counted_one_by_one(self) -> None:
        def attempt(_: int) -> bool:
            try:
                start_attempt("login", identifier="SIGP01", ip="10.0.0.1")
            except TooManyAttempts:
                return False
            else:
                return True
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=10) as pool:
            allowed: list[Any] = list(pool.map(attempt, range(20)))

        self.assertEqual(allowed.count(True), 5)


class CacheSettingsTests(SimpleTestCase):
    def test_the_counters_live_in_the_database_cache(self) -> None:
        default: dict[str, Any] = settings.CACHES["default"]
        self.assertEqual(default["BACKEND"], "django.core.cache.backends.db.DatabaseCache")
        # O padrão (300) deixaria uma enxurrada de chaves apagar bloqueios.
        self.assertGreaterEqual(default["OPTIONS"]["MAX_ENTRIES"], 100_000)
