import { useState, type SyntheticEvent } from "react";

import { Button } from "../components/Button";
import { BUTTON_BASE, BUTTON_VARIANTS } from "../components/buttonStyles";
import { ConfirmModal } from "../components/ConfirmModal";
import { EmptyState } from "../components/EmptyState";
import { IconButton } from "../components/IconButton";
import { Input } from "../components/Input";
import { List, type ListColumn } from "../components/List";
import { LoadError } from "../components/LoadError";
import { Pagination } from "../components/Pagination";
import { Select } from "../components/Select";
import { Spinner } from "../components/Spinner";
import { useToast } from "../components/toastContext";
import { formError } from "../features/auth/forms";
import {
  downloadPath,
  useDeleteDocument,
  useDocumentOptions,
  useDocuments,
  type CategoryFilter,
  type FileKind,
  type StoredDocument,
} from "../features/documents/api";
import { DocumentForm } from "../features/documents/DocumentForm";
import { PAGE_SIZE, usePageRecovery, useReturnFocus } from "../features/sections/sectionData";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { Icon } from "../icons/Icon";
import type { IconName } from "../icons/registry";
import { cx } from "../lib/cx";
import { fileSize } from "../lib/format";
import { FormError } from "./auth/AuthLayout";

/** O ícone de cada família de arquivo que a API informa. */
const KIND_ICONS: Record<FileKind, IconName> = {
  pdf: "file-text",
  image: "image",
  spreadsheet: "file-spreadsheet",
  document: "file",
};

const columns: ListColumn<StoredDocument>[] = [
  {
    key: "name",
    header: "Documento",
    className: "w-full",
    stacked: true,
    render: (stored) => (
      <div className="flex min-w-0 items-start gap-3">
        <Icon
          name={KIND_ICONS[stored.file_kind]}
          size={24}
          label={stored.file_kind_label}
          className="mt-0.5 text-muted"
        />
        <div className="min-w-0 wrap-anywhere">
          <p className="font-semibold">{stored.name}</p>
          <p className="text-sm text-muted">{stored.original_filename}</p>
          {stored.description && (
            <p className="text-sm whitespace-pre-line text-fg-soft">{stored.description}</p>
          )}
        </div>
      </div>
    ),
  },
  { key: "category", header: "Categoria", render: (stored) => stored.category_label },
  {
    key: "size",
    header: "Tamanho",
    className: "whitespace-nowrap",
    render: (stored) => fileSize(stored.size_bytes),
  },
];

/** Tela `/documentos` (RF11). */
export function DocumentsPage({ label }: { label: string }) {
  useDocumentTitle(label);
  const toast = useToast();
  const [category, setCategory] = useState<CategoryFilter>("");
  // O que está no campo e o que foi pedido à API.
  const [term, setTerm] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const list = useDocuments(category, search, page);
  const optionsQuery = useDocumentOptions();
  const options = optionsQuery.data;
  usePageRecovery(list, page, setPage);
  const remove = useDeleteDocument();
  // `null`: enviando; um documento: editando; `undefined`: sem formulário.
  const [editing, setEditing] = useState<StoredDocument | null>();
  const [deleting, setDeleting] = useState<StoredDocument>();
  const { fallback: mainButton, ...focus } = useReturnFocus(list.data);

  const openForm = (stored: StoredDocument | null) => {
    focus.remember();
    setEditing(stored);
  };
  const closeForm = () => {
    setEditing(undefined);
    focus.back();
  };
  // Filtro ou busca novos começam da primeira página.
  const find = (value: string) => {
    setSearch(value.trim());
    setPage(1);
  };
  const submitSearch = (event: SyntheticEvent) => {
    event.preventDefault();
    find(term);
  };

  // Só sem filtro nem busca dá para dizer que não há documento algum.
  const none = !category && !search && !list.isPlaceholderData && list.data?.count === 0;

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
          Novo documento
        </Button>
      </div>

      {editing !== undefined &&
        (options ? (
          <DocumentForm
            // Trocar de documento recomeça o formulário.
            key={editing?.id ?? "novo"}
            stored={editing ?? undefined}
            options={options}
            onCancel={closeForm}
            onSaved={(created) => {
              if (created) setPage(1);
              toast({
                tone: "success",
                message: created ? "Documento enviado." : "Documento salvo.",
              });
              closeForm();
            }}
          />
        ) : optionsQuery.isError ? (
          <LoadError
            message="Não foi possível carregar as categorias de documento."
            onRetry={() => {
              void optionsQuery.refetch();
            }}
          />
        ) : (
          <Spinner size={24} />
        ))}

      {none ? (
        <EmptyState
          illustration="documents"
          title="Nenhum documento ainda"
          description="Use “Novo documento” para guardar um arquivo, só seu."
        />
      ) : (
        <>
          <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="sm:w-56">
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
            <form
              role="search"
              aria-label="Buscar documentos"
              className="flex flex-1 items-end gap-2"
              onSubmit={submitSearch}
            >
              <div className="min-w-0 flex-1 sm:max-w-sm">
                <Input
                  type="search"
                  label="Buscar por nome"
                  maxLength={200}
                  autoComplete="off"
                  value={term}
                  onChange={(event) => {
                    setTerm(event.target.value);
                    // Campo esvaziado (inclusive pelo "x" do navegador): volta tudo.
                    if (!event.target.value) find("");
                  }}
                />
              </div>
              <Button type="submit" variant="secondary">
                Buscar
              </Button>
            </form>
          </div>
          {list.isError && !list.data ? (
            <LoadError
              message="Não foi possível carregar os seus documentos."
              onRetry={() => {
                void list.refetch();
              }}
            />
          ) : (
            <>
              <List
                caption={label}
                columns={columns}
                rows={list.data?.results ?? []}
                rowKey={(stored) => stored.id}
                loading={!list.data}
                empty={<p className="py-6 text-muted">Nenhum documento encontrado.</p>}
                actions={(stored) => (
                  <div className="flex flex-wrap items-center justify-end gap-1">
                    <a
                      href={downloadPath(stored.id)}
                      download={stored.original_filename}
                      aria-label={`Baixar ${stored.name}`}
                      className={cx(BUTTON_BASE, BUTTON_VARIANTS.secondary, "px-3 text-sm")}
                    >
                      <Icon name="download" size={16} />
                      Baixar
                    </a>
                    <IconButton
                      icon="pencil"
                      label={`Editar ${stored.name}`}
                      onClick={() => {
                        openForm(stored);
                      }}
                    />
                    <IconButton
                      icon="trash"
                      label={`Excluir ${stored.name}`}
                      onClick={() => {
                        remove.reset();
                        setDeleting(stored);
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
        title="Excluir documento?"
        description={`“${deleting?.name ?? ""}” e o arquivo serão apagados. Não há como desfazer.`}
        loading={remove.isPending}
        onConfirm={() => {
          if (!deleting) return;
          const { id } = deleting;
          remove.mutate(id, {
            onSuccess: () => {
              setDeleting(undefined);
              if (editing?.id === id) setEditing(undefined);
              toast({ tone: "success", message: "Documento excluído." });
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
