import { useState } from "react";

import { Button } from "../components/Button";
import { Checkbox } from "../components/Checkbox";
import { ConfirmModal } from "../components/ConfirmModal";
import { EmptyState } from "../components/EmptyState";
import { IconButton } from "../components/IconButton";
import { List, type ListColumn } from "../components/List";
import { LoadError } from "../components/LoadError";
import { Pagination } from "../components/Pagination";
import { Spinner } from "../components/Spinner";
import { useToast } from "../components/toastContext";
import { formError } from "../features/auth/forms";
import { PAGE_SIZE, usePageRecovery, useReturnFocus } from "../features/sections/sectionData";
import {
  useClearPurchased,
  useDeleteItem,
  useShoppingCounters,
  useShoppingItems,
  useShoppingOptions,
  useTogglePurchased,
  type ShoppingCounters,
  type ShoppingItem,
} from "../features/shopping/api";
import { ItemForm } from "../features/shopping/ItemForm";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { FormError } from "./auth/AuthLayout";

const COUNTERS: readonly { key: keyof ShoppingCounters; label: string }[] = [
  { key: "total", label: "Total" },
  { key: "pending", label: "A comprar" },
  { key: "purchased", label: "Comprados" },
];

/** As linhas seguidas de cada categoria, na ordem em que a API as entrega. */
function groupByCategory(rows: readonly ShoppingItem[]) {
  const groups: { label: string; rows: ShoppingItem[] }[] = [];
  for (const row of rows) {
    const last = groups.at(-1);
    if (last?.label === row.category_label) last.rows.push(row);
    else groups.push({ label: row.category_label, rows: [row] });
  }
  return groups;
}

const removedMessage = (count: number) =>
  count === 1 ? "1 item comprado removido." : `${count} itens comprados removidos.`;

const clearDescription = (count: number) =>
  `${
    count === 1 ? "1 item comprado será removido." : `${count} itens comprados serão removidos.`
  } Não há como desfazer.`;

/** Tela `/compras` (RF08). */
export function ShoppingPage({ label }: { label: string }) {
  useDocumentTitle(label);
  const toast = useToast();
  const [page, setPage] = useState(1);
  const list = useShoppingItems(page);
  const counters = useShoppingCounters().data;
  const options = useShoppingOptions().data;
  usePageRecovery(list, page, setPage);
  const { clicked, toggle } = useTogglePurchased();
  const remove = useDeleteItem();
  const clear = useClearPurchased();
  // `null`: criando; um item: editando; `undefined`: sem formulário.
  const [editing, setEditing] = useState<ShoppingItem | null>();
  const [deleting, setDeleting] = useState<ShoppingItem>();
  const [clearing, setClearing] = useState(false);
  const { fallback: mainButton, ...focus } = useReturnFocus(list.data);

  const openForm = (item: ShoppingItem | null) => {
    focus.remember();
    setEditing(item);
  };
  const closeForm = () => {
    setEditing(undefined);
    focus.back();
  };

  const columns: ListColumn<ShoppingItem>[] = [
    {
      key: "name",
      header: "Item",
      className: "w-full",
      stacked: true,
      render: (item) => (
        <div className="min-w-0 wrap-anywhere">
          <Checkbox
            label={item.name}
            checked={clicked.get(item.id) ?? item.is_purchased}
            onChange={(event) => {
              focus.watch(event.target);
              toggle(item.id, event.target.checked);
            }}
          />
        </div>
      ),
    },
    { key: "quantity", header: "Quantidade", render: (item) => item.quantity },
  ];

  const groups = groupByCategory(list.data?.results ?? []);
  const purchased = counters?.purchased ?? 0;

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">{label}</h1>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            icon="trash"
            disabled={purchased === 0}
            onClick={() => {
              clear.reset();
              setClearing(true);
            }}
          >
            Limpar comprados
          </Button>
          <Button
            ref={mainButton}
            icon="plus"
            onClick={() => {
              openForm(null);
            }}
          >
            Novo item
          </Button>
        </div>
      </div>

      {editing !== undefined && (
        <ItemForm
          // Trocar de item recomeça o formulário.
          key={editing?.id ?? "novo"}
          item={editing ?? undefined}
          options={options}
          onCancel={closeForm}
          onSaved={(created) => {
            toast({ tone: "success", message: created ? "Item adicionado." : "Item salvo." });
            closeForm();
          }}
        />
      )}

      {counters && counters.total > 0 && (
        <div role="group" aria-label="Contadores" className="mb-4 flex flex-wrap gap-6">
          {COUNTERS.map((counter) => (
            <div key={counter.key} className="flex flex-col">
              <span className="text-sm text-muted">{counter.label}</span>
              <strong className="text-xl">{counters[counter.key]}</strong>
            </div>
          ))}
        </div>
      )}

      {counters?.total === 0 ? (
        <EmptyState
          illustration="shopping"
          title="Nada para comprar"
          description="Use “Novo item” para montar a sua lista."
        />
      ) : list.isError && !list.data ? (
        <LoadError
          message="Não foi possível carregar a sua lista de compras."
          onRetry={() => {
            void list.refetch();
          }}
        />
      ) : !list.data ? (
        <Spinner size={24} />
      ) : (
        <div className="flex flex-col gap-5">
          {groups.map((group) => (
            <section key={group.label}>
              <h2 className="mb-2 text-lg font-semibold">{group.label}</h2>
              <List
                caption={group.label}
                columns={columns}
                rows={group.rows}
                rowKey={(item) => item.id}
                actions={(item) => (
                  <div className="flex justify-end gap-1">
                    <IconButton
                      icon="pencil"
                      label={`Editar ${item.name}`}
                      onClick={() => {
                        openForm(item);
                      }}
                    />
                    <IconButton
                      icon="trash"
                      label={`Excluir ${item.name}`}
                      onClick={() => {
                        remove.reset();
                        setDeleting(item);
                      }}
                    />
                  </div>
                )}
              />
            </section>
          ))}
          <Pagination
            page={page}
            pageCount={Math.ceil(list.data.count / PAGE_SIZE)}
            onPageChange={setPage}
          />
        </div>
      )}

      <ConfirmModal
        open={deleting !== undefined}
        title="Excluir item?"
        description={`“${deleting?.name ?? ""}” será excluído. Não há como desfazer.`}
        loading={remove.isPending}
        onConfirm={() => {
          if (!deleting) return;
          const { id } = deleting;
          remove.mutate(id, {
            onSuccess: () => {
              setDeleting(undefined);
              if (editing?.id === id) setEditing(undefined);
              toast({ tone: "success", message: "Item excluído." });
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

      <ConfirmModal
        open={clearing}
        title="Limpar comprados?"
        description={clearDescription(purchased)}
        confirmLabel="Limpar comprados"
        loading={clear.isPending}
        onConfirm={() => {
          clear.mutate(undefined, {
            onSuccess: ({ removed }) => {
              setClearing(false);
              // Um item em edição pode ter sido um dos removidos.
              if (editing?.is_purchased) setEditing(undefined);
              toast({ tone: "success", message: removedMessage(removed) });
              focus.toMain();
            },
          });
        }}
        onCancel={() => {
          setClearing(false);
        }}
      >
        <FormError message={formError(clear.error)} />
      </ConfirmModal>
    </>
  );
}
