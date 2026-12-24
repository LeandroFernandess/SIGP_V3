import type { ReactNode } from "react";

import { Badge } from "../../components/Badge";
import { Card } from "../../components/Card";
import type { Account } from "./api";
import { Figures } from "./Figures";
import { day, money } from "./format";

const optionalMoney = (value: string | null, currency: string) =>
  value === null ? "—" : money(value, currency);

/**
 * Um cartão de crédito: limites, saldo devedor e, ao lado dele, a fatura aberta
 * estimada com a explicação (RF24.8). Cartão inativo leva o aviso (RF24.6).
 */
export function CardPanel({ card, children }: { card: Account; children?: ReactNode }) {
  const value = (amount: string | null) => optionalMoney(amount, card.currency);
  const kind = [card.credit_brand, card.credit_level].filter(Boolean).join(" · ");
  return (
    <Card title={card.name}>
      <div className="flex flex-col gap-3">
        <p className="flex flex-wrap items-center gap-2 text-sm text-fg-soft">
          <span>{[kind, `final ${card.number_last4}`].filter(Boolean).join(" · ")}</span>
          {!card.is_active && <Badge tone="warning">Inativo</Badge>}
        </p>
        {!card.is_active && <p className="text-sm">{card.inactive_note}</p>}
        <Figures
          items={[
            { label: "Saldo devedor", value: value(card.balance) },
            { label: "Fatura aberta (estimada)", value: value(card.open_bill_estimate) },
            { label: "Vencimento", value: day(card.balance_due_date) },
            { label: "Limite usado", value: value(card.used_credit_limit) },
            { label: "Limite disponível", value: value(card.available_credit_limit) },
            { label: "Limite total", value: value(card.credit_limit) },
            { label: "Pagamento mínimo", value: value(card.minimum_payment) },
          ]}
        />
        <p className="text-sm text-muted">{card.open_bill_note}</p>
        {children}
      </div>
    </Card>
  );
}
