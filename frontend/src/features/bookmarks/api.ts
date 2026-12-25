/* Links úteis: `/api/v1/bookmarks/` (RF12). */
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { useSectionWrite } from "../sections/sectionData";

export type Bookmark = components["schemas"]["Bookmark"];
export type BookmarkOptions = components["schemas"]["BookmarkOptions"];

/** O que o formulário grava. */
export interface BookmarkValues {
  title: string;
  url: string;
  category: NonNullable<Bookmark["category"]>;
  description: string;
}

/** O filtro da listagem; vazio é "todas". */
export type CategoryFilter = "" | BookmarkValues["category"];

/** Uma página, já filtrada pela API. A anterior fica na tela enquanto a nova chega. */
export function useBookmarks(category: CategoryFilter, page: number) {
  const query = { category: category || undefined, page: page === 1 ? undefined : page };
  return useQuery({
    queryKey: ["bookmarks", "list", query],
    queryFn: ({ signal }) => api.get("/api/v1/bookmarks/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** Categorias com os rótulos da API. */
export function useBookmarkOptions() {
  return useQuery({
    queryKey: ["bookmarks", "options"],
    queryFn: ({ signal }) => api.get("/api/v1/bookmarks/options/", { signal }),
    staleTime: Infinity,
  });
}

/** Cria, ou altera só os campos enviados. */
export function useSaveBookmark() {
  return useSectionWrite(
    "bookmarks",
    ({ id, values }: { id: number | undefined; values: Partial<BookmarkValues> }) =>
      id === undefined
        ? api.post("/api/v1/bookmarks/", { body: values as Bookmark })
        : api.patch("/api/v1/bookmarks/{id}/", { path: { id }, body: values }),
  );
}

export function useDeleteBookmark() {
  return useSectionWrite("bookmarks", (id: number) =>
    api.delete("/api/v1/bookmarks/{id}/", { path: { id } }),
  );
}
