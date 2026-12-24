import { useId, useState } from "react";

import { Button } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { List, type ListColumn } from "../../components/List";
import { LoadError } from "../../components/LoadError";
import { Pagination } from "../../components/Pagination";
import { PAGE_SIZE, usePageRecovery } from "../sections/sectionData";
import { useBills, type Account, type Bill } from "./api";
import { BillDetailPanel } from "./BillDetailPanel";
import { CardPanel } from "./CardPanel";
import { day, money } from "./format";

const COLUMNS: ListColumn<Bill>[] = [
  { key: "due", header: "Vencimento", render: (bill) => day(bill.due_date) },
  { key: "closing", header: "Fechamento", render: (bill) => day(bill.closing_date) },
  { key: "total", header: "Total", render: (bill) => money(bill.total_amount) },
  {
    key: "minimum",
    header: "Mínimo",
    render: (bill) => (bill.minimum_payment === null ? "—" : money(bill.minimum_payment)),
  },
];

/** As faturas fechadas de um cartão; escolher uma mostra os lançamentos dela. */
function Bills({ card }: { card: Account }) {
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<Bill>();
  const detailId = useId();
  const bills = useBills(card.id, page);
  usePageRecovery(bills, page, setPage);

  if (bills.isError && !bills.data) {
    return (
      <LoadError
        message="Não foi possível carregar as faturas."
        onRetry={() => {
          void bills.refetch();
        }}
      />
    );
  }
  return (
    <div className="flex flex-col gap-3">
      <List
        caption={`Faturas fechadas de ${card.name}`}
        columns={COLUMNS}
        rows={bills.data?.results ?? []}
        rowKey={(bill) => bill.id}
        loading={!bills.data}
        empty={<p className="text-muted">Nenhuma fatura fechada neste cartão.</p>}
        actions={(bill) => {
          const expanded = open?.id === bill.id;
          return (
            <Button
              size="sm"
              variant="secondary"
              aria-expanded={expanded}
              aria-controls={expanded ? detailId : undefined}
              aria-label={`Ver lançamentos da fatura de ${day(bill.due_date)}`}
              onClick={() => {
                setOpen(expanded ? undefined : bill);
              }}
            >
              Ver lançamentos
            </Button>
          );
        }}
      />
      <Pagination
        label={`Páginas das faturas de ${card.name}`}
        page={page}
        pageCount={Math.ceil((bills.data?.count ?? 0) / PAGE_SIZE)}
        onPageChange={(next) => {
          setOpen(undefined);
          setPage(next);
        }}
      />
      {open && <BillDetailPanel id={detailId} billId={open.id} dueDate={open.due_date} />}
    </div>
  );
}

/** Guia Cartões: limites, fatura aberta estimada e o histórico de faturas. */
export function CardsTab({ cards }: { cards: readonly Account[] }) {
  if (cards.length === 0) {
    return (
      <EmptyState
        illustration="finances"
        title="Nenhum cartão"
        description="Use “Atualizar” para buscar os cartões no seu banco."
      />
    );
  }
  return (
    <div className="flex flex-col gap-4">
      {cards.map((card) => (
        <CardPanel key={card.id} card={card}>
          <Bills card={card} />
        </CardPanel>
      ))}
    </div>
  );
}
