"""Regras da renda mensal. A escrita passa pela trava da seção e é do dono."""

from collections.abc import Mapping
from typing import Any

from accounts.models import User
from income.models import MonthlySalary
from sections.services import section_write

SECTION_KEY = "income"


def get_salary(user: User) -> MonthlySalary | None:
    """O salário do usuário, ou ``None`` enquanto não houver (RF09)."""
    return MonthlySalary.objects.for_user(user).first()


def save_salary(user: User, data: Mapping[str, Any]) -> MonthlySalary:
    """Grava o salário; salvar de novo substitui o valor anterior (CA-09.3)."""
    with section_write(user, SECTION_KEY):
        salary: MonthlySalary | None = MonthlySalary.objects.for_user(user).first()
        if salary is None:
            salary = MonthlySalary(**data, owner=user)
            salary.save()
            return salary
        for field, value in data.items():
            setattr(salary, field, value)
        salary.save()
        return salary
