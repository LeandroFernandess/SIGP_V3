import { useState } from "react";

import { Badge } from "../../components/Badge";
import { Card } from "../../components/Card";
import { useLoans, type Loan } from "./api";
import { Figures } from "./Figures";
import { day, money, percent } from "./format";
import { MirrorList } from "./MirrorList";
import { NO_BALANCE } from "./positions";

function Contract({ loan }: { loan: Loan }) {
  const value = (amount: string | null) => (amount === null ? "—" : money(amount, loan.currency));
  // Sem total de parcelas (ou zerado), o banco não informou parcelas.
  const total = loan.total_installments ?? 0;
  const pastDue = loan.past_due_installments ?? 0;
  return (
    <Card title={loan.product_name}>
      <div className="flex flex-col items-start gap-3">
        <p className="flex flex-wrap items-center gap-2 text-sm text-fg-soft">
          <span className="wrap-anywhere">
            {[loan.kind_label, loan.loan_type_label].filter(Boolean).join(" · ")}
          </span>
          {pastDue > 0 && (
            <Badge tone="warning">
              {pastDue} {pastDue === 1 ? "parcela em atraso" : "parcelas em atraso"}
            </Badge>
          )}
        </p>
        <div className="w-full">
          <Figures
            items={[
              { label: "Contratado", value: value(loan.contract_amount) },
              {
                label: "Saldo devedor",
                value:
                  loan.outstanding_balance === null ? NO_BALANCE : value(loan.outstanding_balance),
              },
              {
                label: "Parcelas pagas",
                value:
                  total > 0 && loan.paid_installments !== null
                    ? `${String(loan.paid_installments)} de ${String(total)}`
                    : "—",
              },
              {
                label: "Parcelas restantes",
                value: total > 0 ? (loan.remaining_installments ?? "—") : "—",
              },
              { label: "Próxima parcela", value: value(loan.next_installment_amount) },
              ...(loan.total_remaining_amount === null
                ? []
                : [{ label: "Total restante", value: value(loan.total_remaining_amount) }]),
              { label: "Taxa de juros", value: loan.rate_text || "—" },
              { label: "CET", value: percent(loan.cet_percent) },
              { label: "Periodicidade", value: loan.installment_periodicity_label || "—" },
              { label: "Contratação", value: day(loan.contract_date) },
              { label: "Primeira parcela", value: day(loan.first_installment_due_date) },
              { label: "Vencimento", value: day(loan.due_date) },
              ...(loan.settlement_date === null
                ? []
                : [{ label: "Liquidação", value: day(loan.settlement_date) }]),
            ]}
          />
        </div>
      </div>
    </Card>
  );
}

/** Guia Empréstimos: os contratos de crédito do espelho (RF24.15). */
export function LoansTab() {
  const [page, setPage] = useState(1);
  const query = useLoans(page);

  return (
    <MirrorList
      query={query}
      page={page}
      onPageChange={setPage}
      messages={{
        loading: "Carregando os empréstimos",
        error: "Não foi possível carregar os empréstimos.",
        emptyTitle: "Nenhum empréstimo",
        emptyText: "Contratos de crédito aparecem aqui depois de uma atualização.",
      }}
    >
      {(loans) => loans.map((loan) => <Contract key={loan.id} loan={loan} />)}
    </MirrorList>
  );
}
