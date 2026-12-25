"""O que a desativação de Renda mensal apaga (D-09)."""

from accounts.models import User
from income.models import MonthlySalary
from sections.purge import Impact, PurgeResult


class IncomeData:
    """Contrato de ``sections.purge``: só registros, sem arquivos."""

    def impact(self, user: User) -> Impact:
        """Se há salário cadastrado."""
        total = MonthlySalary.objects.for_user(user).count()
        details = ("1 salário mensal",) if total else ()
        return Impact(records=total, details=details)

    def purge(self, user: User) -> PurgeResult:
        """Apaga o salário do usuário."""
        rows, _ = MonthlySalary.objects.for_user(user).delete()
        return PurgeResult(rows=rows)
