import { useId } from "react";

import { LoadError } from "../../components/LoadError";
import { Spinner } from "../../components/Spinner";
import { useBill, type BillDetail } from "./api";
import { Figures } from "./Figures";
import { day, money } from "./format";
import { TransactionList } from "./TransactionList";

/** Tipos de encargo do provedor; um código novo aparece como "Encargo". */
const CHARGES: Partial<Record<string, string>> = {
  IOF: "IOF",
  LATE_PAYMENT_FEE: "Multa por atraso",
  LATE_PAYMENT_INTEREST: "Juros de mora",
  LATE_PAYMENT_REMUNERATIVE_INTEREST: "Juros remuneratórios por atraso",
  OTHER: "Outros encargos",
};

const amountOf = (value: string | null) => (value === null ? "—" : money(value));

function Loaded({ bill }: { bill: BillDetail }) {
  return (
    <div className="flex flex-col gap-3">
      <Figures
        items={[
          { label: "Total da fatura", value: money(bill.total_amount) },
          { label: "Fechamento", value: day(bill.closing_date) },
          { label: "Pagamento mínimo", value: amountOf(bill.minimum_payment) },
        ]}
      />
      <p className="text-sm text-muted">
        O total é o informado pelo banco; ele pode não ser a soma dos lançamentos abaixo.
      </p>
      {(bill.payments.length > 0 || bill.finance_charges.length > 0) && (
        <ul className="text-sm">
          {bill.payments.map((payment, index) => (
            <li key={`payment-${index}`}>
              Pagamento em {day(payment.payment_date)}: {amountOf(payment.amount)}
            </li>
          ))}
          {bill.finance_charges.map((charge, index) => (
            <li key={`charge-${index}`}>
              {CHARGES[charge.type ?? ""] ?? "Encargo"}: {amountOf(charge.amount)}
            </li>
          ))}
        </ul>
      )}
      <TransactionList
        caption={`Lançamentos da fatura de ${day(bill.due_date)}`}
        rows={bill.transactions}
        empty={<p className="text-muted">Nenhum lançamento agrupado nesta fatura.</p>}
      />
    </div>
  );
}

/** Uma fatura aberta na tela, com os lançamentos dela. */
export function BillDetailPanel({
  id,
  billId,
  dueDate,
}: {
  id: string;
  billId: number;
  dueDate: string;
}) {
  const titleId = useId();
  const bill = useBill(billId);
  return (
    <section id={id} aria-labelledby={titleId} className="border-t border-border pt-3">
      <h3 id={titleId} className="mb-2 font-semibold">
        Fatura com vencimento em {day(dueDate)}
      </h3>
      {bill.data ? (
        <Loaded bill={bill.data} />
      ) : bill.isError ? (
        <LoadError
          message="Não foi possível carregar os lançamentos da fatura."
          onRetry={() => {
            void bill.refetch();
          }}
        />
      ) : (
        <Spinner size={24} label="Carregando a fatura" />
      )}
    </section>
  );
}
