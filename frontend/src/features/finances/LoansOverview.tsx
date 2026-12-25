import { Card } from "../../components/Card";
import type { LoanTotals } from "./api";
import { Figures } from "./Figures";
import { money } from "./format";
import { NO_BALANCE } from "./positions";

/** Os empréstimos na Visão geral: contratado, saldo devedor e quantidade. */
export function LoansOverview({ totals }: { totals: LoanTotals }) {
  const missing = totals.without_balance_count;
  return (
    <Card title="Empréstimos">
      {totals.count === 0 ? (
        <p className="text-muted">Nenhum empréstimo sincronizado.</p>
      ) : (
        <div className="flex flex-col gap-3">
          <Figures
            items={[
              { label: "Contratado", value: money(totals.contract_amount) },
              {
                label: "Saldo devedor",
                value:
                  totals.outstanding_balance === null
                    ? NO_BALANCE
                    : money(totals.outstanding_balance),
              },
              { label: "Contratos", value: totals.count },
            ]}
          />
          {missing > 0 && (
            <p className="text-sm text-muted">
              {missing} {missing === 1 ? "contrato" : "contratos"} sem saldo devedor informado, fora
              da soma.
            </p>
          )}
        </div>
      )}
    </Card>
  );
}
