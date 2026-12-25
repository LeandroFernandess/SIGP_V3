import { useId, useState } from "react";

import { Badge, type BadgeTone } from "../../components/Badge";
import { Card } from "../../components/Card";
import { useInvestments, type Investment } from "./api";
import { Figures, type Figure } from "./Figures";
import { day, money, quantity } from "./format";
import { MirrorList } from "./MirrorList";
import { profit } from "./positions";

const STATUS_TONES: Record<string, BadgeTone> = { ACTIVE: "success", PENDING: "warning" };

/** O que só aparece quando o banco informa. */
function details(position: Investment): Figure[] {
  const value = (amount: string) => money(amount, position.currency);
  const fields: [string, string | null, (raw: string) => string][] = [
    ["Imposto de renda", position.income_tax, value],
    ["IOF", position.financial_tax, value],
    ["Disponível para saque", position.amount_withdrawal, value],
    ["Quantidade", position.quantity, quantity],
    ["Valor da cota", position.unit_value, quantity],
    ["Periodicidade da taxa", position.rate_periodicity_label || null, (label) => label],
    ["Aplicação", position.purchase_date, day],
    ["Emissão", position.issue_date, day],
    ["Carência", position.grace_period_date, day],
  ];
  return fields.flatMap(([label, raw, format]) => (raw ? [{ label, value: format(raw) }] : []));
}

function Position({ position }: { position: Investment }) {
  const value = (amount: string | null) =>
    amount === null ? "—" : money(amount, position.currency);
  const kind = [position.type_label, position.subtype_label, position.issuer]
    .filter(Boolean)
    .join(" · ");
  const extra = details(position);
  return (
    <Card title={position.name} headingLevel={3}>
      <div className="flex flex-col items-start gap-3">
        <p className="flex flex-wrap items-center gap-2 text-sm text-fg-soft">
          <Badge tone={STATUS_TONES[position.status] ?? "neutral"}>{position.status_label}</Badge>
          <span className="wrap-anywhere">{kind}</span>
        </p>
        <div className="w-full">
          <Figures
            items={[
              { label: "Aplicado", value: value(position.amount_original) },
              { label: "Bruto", value: value(position.amount_gross) },
              { label: "Líquido", value: value(position.balance) },
              {
                label: "Rendimento bruto",
                value: profit(position.gross_profit, position.gross_profit_pct, position.currency),
              },
              {
                label: "Rendimento líquido",
                value: profit(position.net_profit, position.net_profit_pct, position.currency),
              },
              { label: "Taxa", value: position.rate_text || "—" },
              { label: "Vencimento", value: day(position.due_date) },
              { label: "Data de referência", value: day(position.reference_date) },
            ]}
          />
        </div>
        {extra.length > 0 && (
          <details className="w-full">
            <summary className="flex min-h-11 cursor-pointer items-center font-semibold text-primary">
              Mais detalhes
            </summary>
            <Figures items={extra} />
          </details>
        )}
      </div>
    </Card>
  );
}

function Group({ title, positions }: { title: string; positions: readonly Investment[] }) {
  const titleId = useId();
  if (positions.length === 0) return null;
  return (
    <section aria-labelledby={titleId} className="flex flex-col gap-3">
      <h2 id={titleId} className="text-xl font-semibold">
        {title}
      </h2>
      {positions.map((position) => (
        <Position key={position.id} position={position} />
      ))}
    </section>
  );
}

/** Guia Investimentos: posições ativas e, à parte, resgatadas e pendentes (RF24.14). */
export function InvestmentsTab() {
  const [page, setPage] = useState(1);
  const query = useInvestments(page);

  return (
    <MirrorList
      query={query}
      page={page}
      onPageChange={setPage}
      messages={{
        loading: "Carregando os investimentos",
        error: "Não foi possível carregar os investimentos.",
        emptyTitle: "Nenhum investimento",
        emptyText: "As posições do seu banco aparecem aqui depois de uma atualização.",
      }}
    >
      {(positions) => (
        <>
          <Group title="Posições ativas" positions={positions.filter((p) => p.is_active)} />
          <Group title="Resgatadas e pendentes" positions={positions.filter((p) => !p.is_active)} />
        </>
      )}
    </MirrorList>
  );
}
