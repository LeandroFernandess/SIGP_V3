import { useState, type SyntheticEvent } from "react";

import { Button } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { Input } from "../../components/Input";
import { LoadError } from "../../components/LoadError";
import { Pagination } from "../../components/Pagination";
import { Select } from "../../components/Select";
import { ApiError } from "../../lib/api";
import { PAGE_SIZE, usePageRecovery } from "../sections/sectionData";
import { NO_FILTERS, useTransactions, type Account, type TransactionFilters } from "./api";
import { TransactionList } from "./TransactionList";

const STATUSES = [
  { value: "POSTED", label: "Lançado" },
  { value: "PENDING", label: "Pendente" },
];

/** Guia Extrato: filtros aplicados pela API e páginas de 20, do mais novo ao mais antigo. */
export function StatementTab({ accounts }: { accounts: readonly Account[] }) {
  // O que está nos campos e o que foi pedido à API.
  const [draft, setDraft] = useState(NO_FILTERS);
  const [applied, setApplied] = useState(NO_FILTERS);
  const [page, setPage] = useState(1);
  const list = useTransactions(applied, page);
  usePageRecovery(list, page, setPage);

  const refused = list.error instanceof ApiError && list.error.status === 400;
  const fieldError = (name: string) =>
    list.error instanceof ApiError ? list.error.fields[name]?.[0] : undefined;
  const filtered = Object.values(applied).some(Boolean);
  const finals = [...new Set(accounts.flatMap((account) => account.card_finals))].sort();

  const change = (values: Partial<TransactionFilters>) => {
    setDraft((current) => ({ ...current, ...values }));
  };
  const apply = (filters: TransactionFilters) => {
    setDraft(filters);
    setApplied(filters);
    setPage(1);
  };
  const submit = (event: SyntheticEvent) => {
    event.preventDefault();
    apply(draft);
  };

  return (
    <>
      <form aria-label="Filtros do extrato" noValidate onSubmit={submit} className="mb-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <Select
            label="Conta"
            placeholder="Todas"
            options={accounts.map((account) => ({
              value: String(account.id),
              label: `${account.name} · final ${account.number_last4}`,
            }))}
            value={draft.account}
            error={fieldError("account")}
            onChange={(event) => {
              change({ account: event.target.value });
            }}
          />
          <Input
            type="date"
            label="De"
            value={draft.from}
            error={fieldError("from")}
            onChange={(event) => {
              change({ from: event.target.value });
            }}
          />
          <Input
            type="date"
            label="Até"
            value={draft.to}
            error={fieldError("to")}
            onChange={(event) => {
              change({ to: event.target.value });
            }}
          />
          <Input
            type="search"
            label="Texto"
            maxLength={100}
            value={draft.search}
            error={fieldError("search")}
            onChange={(event) => {
              change({ search: event.target.value });
            }}
          />
          <Select
            label="Situação"
            placeholder="Todas"
            options={STATUSES}
            value={draft.status}
            onChange={(event) => {
              change({ status: event.target.value as TransactionFilters["status"] });
            }}
          />
          <Select
            label="Final do cartão"
            placeholder="Todos"
            options={finals.map((final) => ({ value: final, label: final }))}
            value={draft.card}
            error={fieldError("card_last4")}
            onChange={(event) => {
              change({ card: event.target.value });
            }}
          />
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button type="submit">Filtrar</Button>
          <Button
            variant="secondary"
            onClick={() => {
              apply(NO_FILTERS);
            }}
          >
            Limpar filtros
          </Button>
        </div>
      </form>

      {list.isError && !list.data ? (
        refused ? (
          <p role="alert">Confira os filtros.</p>
        ) : (
          <LoadError
            message="Não foi possível carregar o extrato."
            onRetry={() => {
              void list.refetch();
            }}
          />
        )
      ) : (
        <>
          <TransactionList
            caption="Extrato"
            rows={list.data?.results ?? []}
            loading={!list.data}
            empty={
              filtered ? (
                <p className="py-6 text-muted">Nenhum lançamento com esses filtros.</p>
              ) : (
                <EmptyState
                  illustration="finances"
                  title="Nenhum lançamento"
                  description="Use “Atualizar” para buscar o extrato no seu banco."
                />
              )
            }
          />
          <div className="mt-4">
            <Pagination
              page={page}
              pageCount={Math.ceil((list.data?.count ?? 0) / PAGE_SIZE)}
              onPageChange={setPage}
            />
          </div>
        </>
      )}
    </>
  );
}
