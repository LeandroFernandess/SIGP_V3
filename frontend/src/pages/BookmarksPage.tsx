import { useState } from "react";

import { Button } from "../components/Button";
import { ConfirmModal } from "../components/ConfirmModal";
import { EmptyState } from "../components/EmptyState";
import { IconButton } from "../components/IconButton";
import { List, type ListColumn } from "../components/List";
import { LoadError } from "../components/LoadError";
import { Pagination } from "../components/Pagination";
import { Select } from "../components/Select";
import { useToast } from "../components/toastContext";
import { formError } from "../features/auth/forms";
import {
  useBookmarkOptions,
  useBookmarks,
  useDeleteBookmark,
  type Bookmark,
  type CategoryFilter,
} from "../features/bookmarks/api";
import { BookmarkForm } from "../features/bookmarks/BookmarkForm";
import { ExternalLink } from "../features/sections/ExternalLink";
import { PAGE_SIZE, usePageRecovery, useReturnFocus } from "../features/sections/sectionData";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { FormError } from "./auth/AuthLayout";

const columns: ListColumn<Bookmark>[] = [
  {
    key: "title",
    header: "Link",
    className: "w-full",
    stacked: true,
    render: (bookmark) => (
      <div className="min-w-0 wrap-anywhere">
        <ExternalLink href={bookmark.url} className="font-semibold">
          {bookmark.title}
        </ExternalLink>
        <p className="text-sm text-muted">{bookmark.url}</p>
        {bookmark.description && (
          <p className="text-sm whitespace-pre-line text-fg-soft">{bookmark.description}</p>
        )}
      </div>
    ),
  },
  { key: "category", header: "Categoria", render: (bookmark) => bookmark.category_label },
];

/** Tela `/links` (RF12). */
export function BookmarksPage({ label }: { label: string }) {
  useDocumentTitle(label);
  const toast = useToast();
  const [category, setCategory] = useState<CategoryFilter>("");
  const [page, setPage] = useState(1);
  const list = useBookmarks(category, page);
  const options = useBookmarkOptions().data;
  usePageRecovery(list, page, setPage);
  const remove = useDeleteBookmark();
  // `null`: criando; um link: editando; `undefined`: sem formulário.
  const [editing, setEditing] = useState<Bookmark | null>();
  const [deleting, setDeleting] = useState<Bookmark>();
  const { fallback: mainButton, ...focus } = useReturnFocus(list.data);

  const openForm = (bookmark: Bookmark | null) => {
    focus.remember();
    setEditing(bookmark);
  };
  const closeForm = () => {
    setEditing(undefined);
    focus.back();
  };

  // Só sem filtro dá para dizer que não há link algum.
  const none = !category && !list.isPlaceholderData && list.data?.count === 0;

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
          Novo link
        </Button>
      </div>

      {editing !== undefined && (
        <BookmarkForm
          // Trocar de link recomeça o formulário.
          key={editing?.id ?? "novo"}
          bookmark={editing ?? undefined}
          options={options}
          onCancel={closeForm}
          onSaved={(created) => {
            if (created) setPage(1);
            toast({ tone: "success", message: created ? "Link criado." : "Link salvo." });
            closeForm();
          }}
        />
      )}

      {none ? (
        <EmptyState
          illustration="bookmarks"
          title="Nenhum link ainda"
          description="Use “Novo link” para guardar um endereço."
        />
      ) : (
        <>
          <div className="mb-4 sm:max-w-xs">
            <Select
              label="Categoria"
              placeholder="Todas"
              options={options?.categories ?? []}
              value={category}
              onChange={(event) => {
                setCategory(event.target.value as CategoryFilter);
                setPage(1);
              }}
            />
          </div>
          {list.isError && !list.data ? (
            <LoadError
              message="Não foi possível carregar os seus links."
              onRetry={() => {
                void list.refetch();
              }}
            />
          ) : (
            <>
              <List
                caption="Links úteis"
                columns={columns}
                rows={list.data?.results ?? []}
                rowKey={(bookmark) => bookmark.id}
                loading={!list.data}
                empty={<p className="py-6 text-muted">Nenhum link nessa categoria.</p>}
                actions={(bookmark) => (
                  <div className="flex justify-end gap-1">
                    <IconButton
                      icon="pencil"
                      label={`Editar ${bookmark.title}`}
                      onClick={() => {
                        openForm(bookmark);
                      }}
                    />
                    <IconButton
                      icon="trash"
                      label={`Excluir ${bookmark.title}`}
                      onClick={() => {
                        remove.reset();
                        setDeleting(bookmark);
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
        </>
      )}

      <ConfirmModal
        open={deleting !== undefined}
        title="Excluir link?"
        description={`“${deleting?.title ?? ""}” será excluído. Não há como desfazer.`}
        loading={remove.isPending}
        onConfirm={() => {
          if (!deleting) return;
          const { id } = deleting;
          remove.mutate(id, {
            onSuccess: () => {
              setDeleting(undefined);
              if (editing?.id === id) setEditing(undefined);
              toast({ tone: "success", message: "Link excluído." });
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
