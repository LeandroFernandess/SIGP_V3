"""O que a desativação de Finanças apaga (D-09): o espelho inteiro do dono."""

from accounts.models import User
from finances.models import (
    FinanceAccount,
    FinanceBill,
    FinanceInvestment,
    FinanceLoan,
    FinanceSyncState,
    FinanceTransaction,
)
from sections.purge import Impact, PurgeResult

#: Na ordem em que o modal mostra.
NOUNS = (
    (FinanceAccount, "conta", "contas"),
    (FinanceBill, "fatura", "faturas"),
    (FinanceTransaction, "lançamento", "lançamentos"),
    (FinanceInvestment, "investimento", "investimentos"),
    (FinanceLoan, "empréstimo", "empréstimos"),
)


class FinancesData:
    """Contrato de ``sections.purge``: só registros, sem arquivos."""

    def impact(self, user: User) -> Impact:
        """Quantos registros o espelho do usuário tem."""
        counts = [
            (model.objects.for_user(user).count(), singular, plural)
            for model, singular, plural in NOUNS
        ]
        records = sum(total for total, _, _ in counts)
        records += FinanceSyncState.objects.for_user(user).count()
        details = tuple(
            f"{total} {singular if total == 1 else plural}"
            for total, singular, plural in counts
            if total
        )
        if records and not details:
            details = ("situação da sincronização",)
        return Impact(records=records, details=details)

    def purge(self, user: User) -> PurgeResult:
        """Apaga o espelho inteiro do usuário e o estado do sync."""
        rows = 0
        for model in (
            FinanceTransaction,
            FinanceBill,
            FinanceAccount,
            FinanceInvestment,
            FinanceLoan,
            FinanceSyncState,
        ):
            _, deleted = model.objects.for_user(user).delete()
            rows += deleted.get(model._meta.label, 0)
        return PurgeResult(rows=rows)
