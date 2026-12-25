import { useState } from "react";

import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ConfirmModal } from "../components/ConfirmModal";
import { EmptyState } from "../components/EmptyState";
import { IconButton } from "../components/IconButton";
import { List, type ListColumn } from "../components/List";
import { LoadError } from "../components/LoadError";
import { Pagination } from "../components/Pagination";
import { Select } from "../components/Select";
import { Spinner } from "../components/Spinner";
import { useToast } from "../components/toastContext";
import { formError } from "../features/auth/forms";
import { ExternalLink } from "../features/sections/ExternalLink";
import { PAGE_SIZE, usePageRecovery, useReturnFocus } from "../features/sections/sectionData";
import {
  DEFAULT_ORDERING,
  useDeleteWish,
  useWishes,
  useWishlistOptions,
  useWishlistSummary,
  type Ordering,
  type Wish,
} from "../features/wishlist/api";
import { WishForm } from "../features/wishlist/WishForm";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { money } from "../lib/format";
import { FormError } from "./auth/AuthLayout";

const columns: ListColumn<Wish>[] = [
  {
    key: "title",
    header: "Desejo",
    className: "w-full",
    stacked: true,
    render: (wish) => (
      <div className="min-w-0 wrap-anywhere">
        <p className="font-semibold">{wish.title}</p>
        {wish.description && (
          <p className="text-sm whitespace-pre-line text-fg-soft">{wish.description}</p>
        )}
        {wish.link && (
          <ExternalLink href={wish.link} className="text-sm">
            Abrir link<span className="sr-only"> de {wish.title}</span>
          </ExternalLink>
        )}
      </div>
    ),
  },
  {
    key: "priority",
    header: "Prioridade",
    render: (wish) => (
      <Badge tone={wish.priority === 1 ? "warning" : "neutral"}>{wish.priority_label}</Badge>
    ),
  },
  {
    key: "price",
    header: "Preço",
    className: "whitespace-nowrap",
    render: (wish) =>
      wish.estimated_price ? (
        money(wish.estimated_price)
      ) : (
        <span className="text-muted">Sem preço</span>
      ),
  },
];

/** A soma de todos os desejos, como a API calculou (CA-14.1). */
function Total() {
  const summary = useWishlistSummary();
  return (
    <Card title="Soma dos preços" className="mb-4">
      {summary.data ? (
        <>
          <p className="text-2xl font-semibold">{money(summary.data.total)}</p>
          <p className="text-sm text-muted">
            {summary.data.priced} de {summary.data.count}{" "}
            {summary.data.count === 1 ? "item" : "itens"} com preço
          </p>
        </>
      ) : summary.isError ? (
        <LoadError
          message="Não foi possível calcular a soma."
          onRetry={() => {
            void summary.refetch();
          }}
        />
      ) : (
        <Spinner size={24} />
      )}
    </Card>
  );
}

/** Tela `/desejos` (RF14). */
export function WishlistPage({ label }: { label: string }) {
  useDocumentTitle(label);
  const toast = useToast();
  const [ordering, setOrdering] = useState(DEFAULT_ORDERING);
  const [page, setPage] = useState(1);
  const list = useWishes(ordering, page);
  const options = useWishlistOptions().data;
  usePageRecovery(list, page, setPage);
  const remove = useDeleteWish();
  // `null`: criando; um desejo: editando; `undefined`: sem formulário.
  const [editing, setEditing] = useState<Wish | null>();
  const [deleting, setDeleting] = useState<Wish>();
  const { fallback: mainButton, ...focus } = useReturnFocus(list.data);

  const openForm = (wish: Wish | null) => {
    focus.remember();
    setEditing(wish);
  };
  const closeForm = () => {
    setEditing(undefined);
    focus.back();
  };

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">{label}</h1>
        <Button
          ref={mainButton}
          icon="plus"
          onClick={() => {
            openForm(null);
          }}
        >
          Novo desejo
        </Button>
      </div>

      {editing !== undefined && (
        <WishForm
          // Trocar de desejo recomeça o formulário.
          key={editing?.id ?? "novo"}
          wish={editing ?? undefined}
          options={options}
          onCancel={closeForm}
          onSaved={(created) => {
            toast({ tone: "success", message: created ? "Desejo criado." : "Desejo salvo." });
            closeForm();
          }}
        />
      )}

      {list.data?.count === 0 ? (
        <EmptyState
          illustration="wishlist"
          title="Nenhum desejo ainda"
          description="Use “Novo desejo” para anotar o que você quer ter."
        />
      ) : list.isError && !list.data ? (
        <LoadError
          message="Não foi possível carregar a sua lista de desejos."
          onRetry={() => {
            void list.refetch();
          }}
        />
      ) : (
        <>
          <Total />
          <div className="mb-4 sm:max-w-xs">
            <Select
              label="Ordenar por"
              options={options?.orderings ?? []}
              value={ordering}
              onChange={(event) => {
                setOrdering(event.target.value as Ordering);
                setPage(1);
              }}
            />
          </div>
          <List
            caption={label}
            columns={columns}
            rows={list.data?.results ?? []}
            rowKey={(wish) => wish.id}
            loading={!list.data}
            actions={(wish) => (
              <div className="flex justify-end gap-1">
                <IconButton
                  icon="pencil"
                  label={`Editar ${wish.title}`}
                  onClick={() => {
                    openForm(wish);
                  }}
                />
                <IconButton
                  icon="trash"
                  label={`Excluir ${wish.title}`}
                  onClick={() => {
                    remove.reset();
                    setDeleting(wish);
                  }}
                />
              </div>
            )}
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

      <ConfirmModal
        open={deleting !== undefined}
        title="Excluir desejo?"
        description={`“${deleting?.title ?? ""}” será excluído. Não há como desfazer.`}
        loading={remove.isPending}
        onConfirm={() => {
          if (!deleting) return;
          const { id } = deleting;
          remove.mutate(id, {
            onSuccess: () => {
              setDeleting(undefined);
              if (editing?.id === id) setEditing(undefined);
              toast({ tone: "success", message: "Desejo excluído." });
              focus.toMain();
            },
          });
        }}
        onCancel={() => {
          setDeleting(undefined);
        }}
      >
        <FormError message={formError(remove.error)} />
      </ConfirmModal>
    </>
  );
}
