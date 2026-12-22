"""CA-02.3 e métrica M2: criações simultâneas não colidem."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import connection
from django.test import TransactionTestCase

from accounts.models import User
from base.tests.utils import make_user, restart_user_code_sequence

WORKERS = 20


class UserCodeConcurrencyTests(TransactionTestCase):
    def test_twenty_simultaneous_creations_get_distinct_codes(self) -> None:
        restart_user_code_sequence()
        barrier = Barrier(WORKERS, timeout=30)

        def create(index: int) -> tuple[str, int]:
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    pid = int(cursor.fetchone()[0])
                barrier.wait()
                return make_user(f"user{index}@example.com").code, pid
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            results = list(pool.map(create, range(WORKERS)))

        codes = {code for code, _ in results}
        self.assertEqual(codes, {f"SIGP{number:02d}" for number in range(1, WORKERS + 1)})
        self.assertEqual(len({pid for _, pid in results}), WORKERS, "conexões separadas")
        self.assertEqual(User.objects.count(), WORKERS)
