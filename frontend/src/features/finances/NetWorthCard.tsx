import { Card } from "../../components/Card";
import type { NetWorth } from "./api";
import { Figures } from "./Figures";
import { money } from "./format";

/** Patrimônio líquido estimado, com as parcelas da conta e o aviso (RF24.16). */
export function NetWorthCard({ worth }: { worth: NetWorth }) {
  return (
    <Card title="Patrimônio líquido estimado">
      <div className="flex flex-col gap-3">
        <p className="text-2xl font-semibold break-words" data-testid="patrimonio">
          {money(worth.total)}
        </p>
        <Figures
          items={[
            { label: "Saldo nas contas", value: money(worth.bank_balance) },
            { label: "Investimentos (líquido)", value: money(worth.investments_balance) },
            { label: "Dívida nos cartões", value: money(worth.card_debt) },
            { label: "Dívida em empréstimos", value: money(worth.loan_debt) },
          ]}
        />
        <p className="text-sm text-muted">{worth.note}</p>
      </div>
    </Card>
  );
}
