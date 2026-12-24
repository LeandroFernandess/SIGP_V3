import type { ReactNode } from "react";

import { Badge } from "../../components/Badge";
import { List, type ListColumn } from "../../components/List";
import { Amount } from "./Amount";
import type { Transaction } from "./api";
import { day } from "./format";

/** Categoria, conta, final do cartão e parcela de um lançamento. */
function details(row: Transaction): string {
  return [
    row.category,
    row.account.name,
    row.card_last4 && `final ${row.card_last4}`,
    row.installment_number &&
      row.total_installments &&
      `Parcela ${row.installment_number} de ${row.total_installments}`,
  ]
    .filter(Boolean)
    .join(" · ");
}

const COLUMNS: ListColumn<Transaction>[] = [
  { key: "date", header: "Data", render: (row) => day(row.date) },
  {
    key: "description",
    header: "Descrição",
    className: "w-full",
    stacked: true,
    render: (row) => (
      <div className="min-w-0 wrap-anywhere">
        <p>{row.description}</p>
        <p className="text-sm text-muted">{details(row)}</p>
      </div>
    ),
  },
  {
    key: "amount",
    header: "Valor",
    className: "text-right",
    render: (row) => <Amount row={row} />,
  },
  {
    key: "status",
    header: "Situação",
    render: (row) => (
      <Badge tone={row.status === "PENDING" ? "warning" : "neutral"}>{row.status_label}</Badge>
    ),
  },
];

/** Lançamentos em tabela (cartões no celular). */
export function TransactionList({
  caption,
  rows,
  loading = false,
  empty,
}: {
  caption: string;
  rows: readonly Transaction[];
  loading?: boolean;
  empty?: ReactNode;
}) {
  return (
    <List
      caption={caption}
      columns={COLUMNS}
      rows={rows}
      rowKey={(row) => row.id}
      loading={loading}
      empty={empty}
    />
  );
}
