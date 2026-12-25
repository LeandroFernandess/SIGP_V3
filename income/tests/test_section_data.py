"""O que a desativação de Renda mensal apaga e informa antes (D-09)."""

from decimal import Decimal

from accounts.models import User
from income.models import MonthlySalary
from income.section_data import IncomeData
from income.tests.support import SalaryApiTestCase, make_person


class IncomeDataTests(SalaryApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.handler = IncomeData()

    def test_without_a_salary_there_is_nothing_to_lose(self) -> None:
        impact = self.handler.impact(self.user)

        self.assertEqual((impact.records, impact.details), (0, ()))

    def test_with_a_salary_the_impact_counts_one_record(self) -> None:
        MonthlySalary.objects.create(owner=self.user, amount=Decimal("4250.50"))

        impact = self.handler.impact(self.user)

        self.assertEqual((impact.records, impact.details), (1, ("1 salário mensal",)))

    def test_the_purge_deletes_only_the_users_salary(self) -> None:
        other: User = make_person("bruno@example.com")
        MonthlySalary.objects.create(owner=self.user, amount=Decimal("4250.50"))
        MonthlySalary.objects.create(owner=other, amount=Decimal("7000.00"))

        result = self.handler.purge(self.user)

        self.assertEqual(result.rows, 1)
        self.assertFalse(MonthlySalary.objects.for_user(self.user).exists())
        self.assertTrue(MonthlySalary.objects.for_user(other).exists())
