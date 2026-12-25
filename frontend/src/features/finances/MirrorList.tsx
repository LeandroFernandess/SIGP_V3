import type { UseQueryResult } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { EmptyState } from "../../components/EmptyState";
import { LoadError } from "../../components/LoadError";
import { Pagination } from "../../components/Pagination";
import { Spinner } from "../../components/Spinner";
import { PAGE_SIZE, usePageRecovery } from "../sections/sectionData";

/** Propriedades da {@link MirrorList}. */
export interface MirrorListProps<Row> {
  query: UseQueryResult<{ count: number; results: Row[] }>;
  page: number;
  onPageChange: (page: number) => void;
  messages: { loading: string; error: string; emptyTitle: string; emptyText: string };
  children: (rows: Row[]) => ReactNode;
}

/** Uma lista paginada do espelho, com carregando, erro e estado vazio. */
export function MirrorList<Row>({
  query,
  page,
  onPageChange,
  messages,
  children,
}: MirrorListProps<Row>) {
  usePageRecovery(query, page, onPageChange);

  if (!query.data) {
    return query.isError ? (
      <LoadError
        message={messages.error}
        onRetry={() => {
          void query.refetch();
        }}
      />
    ) : (
      <Spinner size={24} label={messages.loading} />
    );
  }
  if (query.data.results.length === 0) {
    return (
      <EmptyState
        illustration="finances"
        title={messages.emptyTitle}
        description={messages.emptyText}
      />
    );
  }
  return (
    <div className="flex flex-col gap-4">
      {children(query.data.results)}
      <Pagination
        page={page}
        pageCount={Math.ceil(query.data.count / PAGE_SIZE)}
        onPageChange={onPageChange}
      />
    </div>
  );
}
