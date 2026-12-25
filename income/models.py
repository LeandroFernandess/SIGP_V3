"""Renda mensal (PRD RF09 e §10.2). Dados privados: sem ``admin.py`` (RF23)."""

from django.db import models

from base.models import OwnedModel


class MonthlySalary(OwnedModel):
    """O salário mensal digitado pela pessoa: um valor por usuário (D-10)."""

    amount = models.DecimalField("salário mensal", max_digits=12, decimal_places=2)

    class Meta(OwnedModel.Meta):
        verbose_name = "salário mensal"
        verbose_name_plural = "salários mensais"
        constraints = [
            models.UniqueConstraint(fields=["owner"], name="income_monthly_salary_one_per_owner"),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="income_monthly_salary_positive"
            ),
        ]

    def __str__(self) -> str:
        """Identificadores só, sem o valor."""
        return f"{self.owner_id}:{self.pk}"
