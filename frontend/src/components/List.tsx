import type { ReactNode } from "react";

import { Spinner } from "./Spinner";

/** Uma coluna da {@link List}. */
export interface ListColumn<Row> {
  key: string;
  header: string;
  render: (row: Row) => ReactNode;
}

/** Propriedades da {@link List}. */
export interface ListProps<Row> {
  /** Nome da lista, lido pelo leitor de tela. */
  caption: string;
  columns: readonly ListColumn<Row>[];
  rows: readonly Row[];
  rowKey: (row: Row) => string | number;
  /** Botões de cada linha. */
  actions?: (row: Row) => ReactNode;
  loading?: boolean;
  /** O que mostrar sem linhas (normalmente um `EmptyState`). */
  empty?: ReactNode;
}

/** Tabela a partir de 768 px; abaixo disso, cartões empilhados (PRD §12.5). */
export function List<Row>({
  caption,
  columns,
  rows,
  rowKey,
  actions,
  loading = false,
  empty,
}: ListProps<Row>) {
  if (loading) {
    return (
      <div className="flex justify-center py-10">
        <Spinner size={24} label={`Carregando ${caption}`} />
      </div>
    );
  }
  if (rows.length === 0) return <>{empty ?? <p className="py-6 text-muted">Nada por aqui.</p>}</>;

  return (
    <>
      <div
        role="region"
        aria-label={caption}
        // Rolagem horizontal alcançável pelo teclado em telas estreitas.
        tabIndex={0}
        className="hidden overflow-x-auto rounded-md border border-border bg-surface md:block"
      >
        <table className="w-full text-left">
          <caption className="sr-only">{caption}</caption>
          <thead className="border-b border-border text-sm text-muted">
            <tr>
              {columns.map((column) => (
                <th key={column.key} scope="col" className="px-4 py-3 font-semibold">
                  {column.header}
                </th>
              ))}
              {actions && (
                <th scope="col" className="px-4 py-3">
                  <span className="sr-only">Ações</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {rows.map((row) => (
              <tr key={rowKey(row)} className="hover:bg-surface-soft">
                {columns.map((column) => (
                  <td key={column.key} className="px-4 py-3">
                    {column.render(row)}
                  </td>
                ))}
                {actions && <td className="px-4 py-1 text-right">{actions(row)}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul aria-label={caption} className="flex flex-col gap-3 md:hidden">
        {rows.map((row) => (
          <li
            key={rowKey(row)}
            className="rounded-md border border-border bg-surface p-4 shadow-sm"
          >
            <dl className="flex flex-col gap-1">
              {columns.map((column) => (
                <div key={column.key} className="flex justify-between gap-3">
                  <dt className="text-sm text-muted">{column.header}</dt>
                  <dd className="min-w-0 text-right break-words">{column.render(row)}</dd>
                </div>
              ))}
            </dl>
            {actions && <div className="mt-2 flex justify-end gap-1">{actions(row)}</div>}
          </li>
        ))}
      </ul>
    </>
  );
}
