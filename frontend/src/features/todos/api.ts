/* Lista de tarefas: `/api/v1/todos/` (RF07). */
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { useRowToggle, useSectionWrite } from "../sections/sectionData";

export type Todo = components["schemas"]["Todo"];
export type TodoOptions = components["schemas"]["TodoOptions"];
export type TodoCounters = components["schemas"]["TodoCounters"];

/** O que o formulário grava. Concluir e reabrir são ações à parte. */
export interface TodoValues {
  title: string;
  description: string;
  category: NonNullable<Todo["category"]>;
  priority: NonNullable<Todo["priority"]>;
}

export type TodoStatus = "all" | "completed" | "pending";

/** Filtros da listagem; vazio é "sem filtro". */
export interface TodoFilters {
  status: TodoStatus;
  category: "" | TodoValues["category"];
  priority: "" | TodoValues["priority"];
}

export const NO_FILTERS: TodoFilters = { status: "all", category: "", priority: "" };

/** Uma página, já filtrada pela API. A anterior fica na tela enquanto a nova chega. */
export function useTodos(filters: TodoFilters, page: number) {
  const query = {
    status: filters.status === "all" ? undefined : filters.status,
    category: filters.category || undefined,
    priority: filters.priority || undefined,
    page: page === 1 ? undefined : page,
  };
  return useQuery({
    queryKey: ["todos", "list", query],
    queryFn: ({ signal }) => api.get("/api/v1/todos/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** Totais de todas as tarefas, sem os filtros. */
export function useTodoCounters() {
  return useQuery({
    queryKey: ["todos", "counters"],
    queryFn: ({ signal }) => api.get("/api/v1/todos/counters/", { signal }),
  });
}

/** Categorias e prioridades, com os rótulos da API. */
export function useTodoOptions() {
  return useQuery({
    queryKey: ["todos", "options"],
    queryFn: ({ signal }) => api.get("/api/v1/todos/options/", { signal }),
    staleTime: Infinity,
  });
}

/** Cria, ou altera só os campos enviados. */
export function useSaveTodo() {
  return useSectionWrite(
    "todos",
    ({ id, values }: { id: number | undefined; values: Partial<TodoValues> }) =>
      id === undefined
        ? api.post("/api/v1/todos/", { body: values as Todo })
        : api.patch("/api/v1/todos/{id}/", { path: { id }, body: values }),
  );
}

export function useDeleteTodo() {
  return useSectionWrite("todos", (id: number) =>
    api.delete("/api/v1/todos/{id}/", { path: { id } }),
  );
}

/** Conclui (`true`) ou reabre (`false`), com efeito imediato na tela. */
export function useToggleTodo() {
  return useRowToggle<Todo>(
    "todos",
    (id, done) =>
      api.post(done ? "/api/v1/todos/{id}/complete/" : "/api/v1/todos/{id}/reopen/", {
        path: { id },
      }),
    (todo, done) => ({ ...todo, is_completed: done, completed_at: null }),
  );
}
