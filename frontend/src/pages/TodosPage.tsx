import { useState } from "react";

import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Checkbox } from "../components/Checkbox";
import { ConfirmModal } from "../components/ConfirmModal";
import { EmptyState } from "../components/EmptyState";
import { IconButton } from "../components/IconButton";
import { List, type ListColumn } from "../components/List";
import { LoadError } from "../components/LoadError";
import { Pagination } from "../components/Pagination";
import { Select } from "../components/Select";
import { useToast } from "../components/toastContext";
import { formError } from "../features/auth/forms";
import { PAGE_SIZE, usePageRecovery, useReturnFocus } from "../features/sections/sectionData";
import {
  NO_FILTERS,
  useDeleteTodo,
  useTodoCounters,
  useTodoOptions,
  useTodos,
  useToggleTodo,
  type Todo,
  type TodoCounters,
  type TodoFilters,
  type TodoStatus,
} from "../features/todos/api";
import { TodoForm } from "../features/todos/TodoForm";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { FormError } from "./auth/AuthLayout";

const STATUSES: readonly { value: TodoStatus; label: string; counter: keyof TodoCounters }[] = [
  { value: "all", label: "Todas", counter: "total" },
  { value: "pending", label: "Pendentes", counter: "pending" },
  { value: "completed", label: "Concluídas", counter: "completed" },
];

const date = (value: string) => new Date(value).toLocaleDateString("pt-BR");

/** Filtros de status (com os contadores), categoria e prioridade (RF07). */
function Filters({
  filters,
  counters,
  onChange,
}: {
  filters: TodoFilters;
  counters: TodoCounters | undefined;
  onChange: (filters: TodoFilters) => void;
}) {
  const options = useTodoOptions().data;
  return (
    <div className="mb-4 flex flex-col gap-3">
      <div role="group" aria-label="Status" className="flex flex-wrap gap-2">
        {STATUSES.map((status) => (
          <Button
            key={status.value}
            size="sm"
            variant={filters.status === status.value ? "primary" : "secondary"}
            aria-pressed={filters.status === status.value}
            onClick={() => {
              onChange({ ...filters, status: status.value });
            }}
          >
            {status.label} {counters && <span>{counters[status.counter]}</span>}
          </Button>
        ))}
      </div>
      <div className="grid gap-3 sm:max-w-md sm:grid-cols-2">
        <Select
          label="Categoria"
          placeholder="Todas"
          options={options?.categories ?? []}
          value={filters.category}
          onChange={(event) => {
            onChange({ ...filters, category: event.target.value as TodoFilters["category"] });
          }}
        />
        <Select
          label="Prioridade"
          placeholder="Todas"
          options={options?.priorities ?? []}
          value={filters.priority}
          onChange={(event) => {
            onChange({ ...filters, priority: event.target.value as TodoFilters["priority"] });
          }}
        />
      </div>
    </div>
  );
}

/** Tela `/tarefas` (RF07). */
export function TodosPage({ label }: { label: string }) {
  useDocumentTitle(label);
  const toast = useToast();
  const [filters, setFilters] = useState(NO_FILTERS);
  const [page, setPage] = useState(1);
  const list = useTodos(filters, page);
  const counters = useTodoCounters().data;
  const options = useTodoOptions().data;
  usePageRecovery(list, page, setPage);
  const { clicked, toggle } = useToggleTodo();
  const remove = useDeleteTodo();
  // `null`: criando; uma tarefa: editando; `undefined`: sem formulário.
  const [editing, setEditing] = useState<Todo | null>();
  const [deleting, setDeleting] = useState<Todo>();
  const { fallback: mainButton, ...focus } = useReturnFocus(list.data);

  const openForm = (todo: Todo | null) => {
    focus.remember();
    setEditing(todo);
  };
  const closeForm = () => {
    setEditing(undefined);
    focus.back();
  };

  const columns: ListColumn<Todo>[] = [
    {
      key: "title",
      header: "Tarefa",
      className: "w-full",
      stacked: true,
      render: (todo) => (
        <div className="min-w-0 wrap-anywhere">
          <Checkbox
            label={todo.title}
            checked={clicked.get(todo.id) ?? todo.is_completed}
            onChange={(event) => {
              focus.watch(event.target);
              toggle(todo.id, event.target.checked);
            }}
          />
          {todo.description && (
            <p className="pl-7 text-sm whitespace-pre-line text-fg-soft">{todo.description}</p>
          )}
          {todo.completed_at && (
            <p className="pl-7 text-sm text-muted">Concluída em {date(todo.completed_at)}</p>
          )}
        </div>
      ),
    },
    { key: "category", header: "Categoria", render: (todo) => todo.category_label },
    {
      key: "priority",
      header: "Prioridade",
      render: (todo) => (
        <Badge tone={todo.priority === "high" ? "warning" : "neutral"}>{todo.priority_label}</Badge>
      ),
    },
  ];

  const rows = list.data?.results ?? [];
  const total = counters?.total;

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
          Nova tarefa
        </Button>
      </div>

      {editing !== undefined && (
        <TodoForm
          // Trocar de tarefa recomeça o formulário.
          key={editing?.id ?? "nova"}
          todo={editing ?? undefined}
          options={options}
          onCancel={closeForm}
          onSaved={(created) => {
            if (created) setPage(1);
            toast({ tone: "success", message: created ? "Tarefa criada." : "Tarefa salva." });
            closeForm();
          }}
        />
      )}

      {total === 0 ? (
        <EmptyState
          illustration="todos"
          title="Nenhuma tarefa ainda"
          description="Use “Nova tarefa” para começar."
        />
      ) : (
        <>
          <Filters
            filters={filters}
            counters={counters}
            onChange={(next) => {
              setFilters(next);
              setPage(1);
            }}
          />
          {list.isError && !list.data ? (
            <LoadError
              message="Não foi possível carregar as suas tarefas."
              onRetry={() => {
                void list.refetch();
              }}
            />
          ) : (
            <>
              <List
                caption="Tarefas"
                columns={columns}
                rows={rows}
                rowKey={(todo) => todo.id}
                loading={!list.data}
                empty={<p className="py-6 text-muted">Nenhuma tarefa com esses filtros.</p>}
                actions={(todo) => (
                  <div className="flex justify-end gap-1">
                    <IconButton
                      icon="pencil"
                      label={`Editar ${todo.title}`}
                      onClick={() => {
                        openForm(todo);
                      }}
                    />
                    <IconButton
                      icon="trash"
                      label={`Excluir ${todo.title}`}
                      onClick={() => {
                        remove.reset();
                        setDeleting(todo);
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
        title="Excluir tarefa?"
        description={`“${deleting?.title ?? ""}” será excluída. Não há como desfazer.`}
        loading={remove.isPending}
        onConfirm={() => {
          if (!deleting) return;
          const { id } = deleting;
          remove.mutate(id, {
            onSuccess: () => {
              setDeleting(undefined);
              if (editing?.id === id) setEditing(undefined);
              toast({ tone: "success", message: "Tarefa excluída." });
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
