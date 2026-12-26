/*
 * O que as telas de seção com registros têm em comum: gravar, marcar com um
 * clique, paginar e cuidar do foco. A chave de consulta de cada uma começa pela
 * chave da seção (`["todos", "list", ...]`), e as opções fixas usam `"options"`.
 */
import { useMutation, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

import { useToast } from "../../components/toastContext";
import { ApiError } from "../../lib/api";
import { DASHBOARD_KEY } from "../dashboard/api";
import { formError } from "../auth/forms";
import { SECTIONS_KEY } from "./catalog";

/** Seções que já têm registros. */
export type DataSectionKey =
  | "bookmarks"
  | "documents"
  | "finances"
  | "health"
  | "income"
  | "reminders"
  | "shopping"
  | "todos"
  | "wishlist";

/** O tamanho de página da API (CA-SEC.5). */
export const PAGE_SIZE = 20;

/** Busca de novo o que mostra dados da seção: listas, contadores e o Início. */
function refreshSectionData(queryClient: QueryClient, key: DataSectionKey): void {
  void queryClient.invalidateQueries({
    queryKey: [key],
    predicate: (query) => query.queryKey[1] !== "options",
  });
  void queryClient.invalidateQueries({ queryKey: DASHBOARD_KEY });
}

/** A seção foi desativada em outra aba: o catálogo novo fecha a tela e avisa. */
function refreshIfInactive(queryClient: QueryClient, error: Error): void {
  if (error instanceof ApiError && error.code === "section_inactive") {
    void queryClient.invalidateQueries({ queryKey: SECTIONS_KEY });
  }
}

/** Uma gravação da seção. Depois dela, dê certo ou não, os dados são buscados de novo. */
export function useSectionWrite<Data, Variables = void>(
  key: DataSectionKey,
  mutationFn: (variables: Variables) => Promise<Data>,
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onError: (error) => {
      refreshIfInactive(queryClient, error);
    },
    onSettled: () => {
      refreshSectionData(queryClient, key);
    },
  });
}

/**
 * Marca ou desmarca uma linha da lista (concluir, comprar) mostrando o novo
 * estado na hora; se a API recusar, volta atrás e avisa. Um segundo clique na
 * mesma linha é ignorado até a resposta.
 *
 * O cache das listas (comum às guias) avisa a tela um instante depois; o valor
 * clicado fica também em `clicked` para o checkbox não voltar atrás no clique.
 *
 * @param key - seção
 * @param send - a ação na API
 * @param apply - a linha como fica na tela
 * @returns `clicked`, o valor esperando resposta por id, e `toggle`
 */
export function useRowToggle<Row extends { id: number }>(
  key: DataSectionKey,
  send: (id: number, on: boolean) => Promise<unknown>,
  apply: (row: Row, on: boolean) => Row,
): { clicked: ReadonlyMap<number, boolean>; toggle: (id: number, on: boolean) => void } {
  const [clicked, setClicked] = useState<ReadonlyMap<number, boolean>>(new Map());
  const queryClient = useQueryClient();
  const toast = useToast();
  const busy = useRef(new Set<number>());
  const patch = (id: number, on: boolean) => {
    queryClient.setQueriesData<{ results: Row[] }>(
      { queryKey: [key, "list"] },
      (data) =>
        data && {
          ...data,
          results: data.results.map((row) => (row.id === id ? apply(row, on) : row)),
        },
    );
  };
  const mutation = useMutation({
    mutationFn: ({ id, on }: { id: number; on: boolean }) => send(id, on),
    onMutate: async ({ id, on }) => {
      await queryClient.cancelQueries({ queryKey: [key, "list"] });
      patch(id, on);
    },
    onError: (error, { id, on }) => {
      patch(id, !on);
      refreshIfInactive(queryClient, error);
      toast({ tone: "error", message: formError(error) ?? error.message });
    },
    onSettled: (_data, _error, { id }) => {
      busy.current.delete(id);
      setClicked((current) => new Map([...current].filter(([other]) => other !== id)));
      refreshSectionData(queryClient, key);
    },
  });

  const toggle = (id: number, on: boolean) => {
    if (busy.current.has(id)) return;
    busy.current.add(id);
    setClicked((current) => new Map(current).set(id, on));
    mutation.mutate({ id, on });
  };
  return { clicked, toggle };
}

/**
 * Volta à página anterior quando a atual deixa de existir (o último item dela
 * saiu). Chame a cada renderização.
 */
export function usePageRecovery(
  query: { error: Error | null; isFetching: boolean },
  page: number,
  setPage: (page: number) => void,
): void {
  const { error, isFetching } = query;
  if (page > 1 && !isFetching && error instanceof ApiError && error.status === 404) {
    setPage(page - 1);
  }
}

/**
 * Para onde o foco volta quando um formulário ou diálogo fecha: a quem o abriu,
 * se ainda estiver na tela, ou ao botão principal. Sem isto, excluir uma linha
 * ou fechar o formulário deixaria o teclado no `body`.
 *
 * `rows` são as linhas à vista: quando a linha marcada sai delas (o filtro a
 * esconde) e o foco se perdeu junto, ele vai ao botão principal.
 */
export function useReturnFocus(rows: unknown) {
  const fallback = useRef<HTMLButtonElement>(null);
  const opener = useRef<HTMLElement | null>(null);
  const [request, setRequest] = useState<{ toOpener: boolean }>();
  const marked = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!request) return;
    const previous = request.toOpener ? opener.current : null;
    (previous?.isConnected ? previous : fallback.current)?.focus();
  }, [request]);

  useEffect(() => {
    if (!marked.current || marked.current.isConnected) return;
    marked.current = null;
    if (document.activeElement === document.body) fallback.current?.focus();
  }, [rows]);

  return {
    /** `ref` do botão principal da tela. */
    fallback,
    /** Antes de abrir o formulário. */
    remember: () => {
      opener.current = document.activeElement as HTMLElement | null;
    },
    /** Depois de fechar o formulário. */
    back: () => {
      setRequest({ toOpener: true });
    },
    /** Depois de excluir: quem abriu o diálogo vai sumir. */
    toMain: () => {
      setRequest({ toOpener: false });
    },
    /** A linha deste checkbox pode sair da lista. */
    watch: (checkbox: HTMLElement) => {
      marked.current = checkbox;
    },
  };
}
