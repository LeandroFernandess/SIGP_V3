import { Card } from "../../components/Card";
import { Allocation } from "./Allocation";
import type { InvestmentTotals } from "./api";
import { Figures } from "./Figures";
import { day, money, percent } from "./format";
import { profit } from "./positions";

const daysLeft = (days: number) =>
  days === 0 ? "vence hoje" : `em ${String(days)} ${days === 1 ? "dia" : "dias"}`;

function Maturities({ items }: { items: InvestmentTotals["upcoming_maturities"] }) {
  const title = "Vencimentos de investimentos";
  if (items.length === 0) return null;
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      <ul aria-label={title} className="divide-y divide-border">
        {items.map((item) => (
          <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
            <span className="min-w-0 wrap-anywhere">
              <span>
                {day(item.due_date)} · {item.name}
              </span>
              <span className="block text-sm text-muted">{daysLeft(item.days_left)}</span>
            </span>
            <span className="font-semibold">{money(item.balance)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Os investimentos na Visão geral: números, alocação e vencimentos (RF24.16). */
export function InvestmentsOverview({ totals }: { totals: InvestmentTotals }) {
  const positions = totals.active_count + totals.withdrawn_count + totals.pending_count;
  return (
    <Card title="Investimentos">
      {positions === 0 ? (
        <p className="text-muted">Nenhum investimento sincronizado.</p>
      ) : (
        <div className="flex flex-col gap-4">
          <Figures
            items={[
              { label: "Aplicado", value: money(totals.amount_original) },
              { label: "Bruto", value: money(totals.amount_gross) },
              { label: "Líquido", value: money(totals.balance) },
              {
                label: "Rendimento bruto",
                value: profit(totals.gross_profit, totals.gross_profit_pct),
              },
              { label: "Rendimento líquido", value: money(totals.net_profit) },
              { label: "Rentabilidade líquida", value: percent(totals.net_profit_pct) },
              { label: "Imposto estimado", value: money(totals.estimated_tax) },
              { label: "Posições ativas", value: totals.active_count },
              { label: "Resgatadas", value: totals.withdrawn_count },
              ...(totals.pending_count > 0
                ? [{ label: "Pendentes", value: totals.pending_count }]
                : []),
            ]}
          />
          <div className="grid gap-4 lg:grid-cols-2">
            <Allocation title="Alocação por tipo" slices={totals.by_type} />
            <Allocation title="Alocação por indexador" slices={totals.by_indexer} />
          </div>
          <Maturities items={totals.upcoming_maturities} />
          <p className="text-sm text-muted">
            Rendimento calculado pelo SIGP com os valores que o banco informa. O app do banco é a
            fonte oficial.
          </p>
        </div>
      )}
    </Card>
  );
}
