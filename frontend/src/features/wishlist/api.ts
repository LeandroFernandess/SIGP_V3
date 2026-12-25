/* Lista de desejos: `/api/v1/wishlist/` (RF14). */
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components, operations } from "../../lib/api/schema";
import { useSectionWrite } from "../sections/sectionData";

export type Wish = components["schemas"]["WishlistItem"];
export type WishlistOptions = components["schemas"]["WishlistOptions"];
export type WishlistSummary = components["schemas"]["WishlistSummary"];

/** As ordens que a API aceita. */
export type Ordering = NonNullable<
  NonNullable<operations["wishlist_list"]["parameters"]["query"]>["ordering"]
>;

/** A ordem da API quando nenhuma é pedida. */
export const DEFAULT_ORDERING: Ordering = "priority";

/** O que o formulário grava. O preço vai como texto decimal, ou nulo. */
export interface WishValues {
  title: string;
  description: string;
  link: string;
  estimated_price: string | null;
  priority: NonNullable<Wish["priority"]>;
}

/** Uma página, já ordenada pela API. A anterior fica na tela enquanto a nova chega. */
export function useWishes(ordering: Ordering, page: number) {
  const query = {
    ordering: ordering === DEFAULT_ORDERING ? undefined : ordering,
    page: page === 1 ? undefined : page,
  };
  return useQuery({
    queryKey: ["wishlist", "list", query],
    queryFn: ({ signal }) => api.get("/api/v1/wishlist/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** A soma dos preços de todos os desejos, calculada no servidor (CA-14.1). */
export function useWishlistSummary() {
  return useQuery({
    queryKey: ["wishlist", "summary"],
    queryFn: ({ signal }) => api.get("/api/v1/wishlist/summary/", { signal }),
  });
}

/** Prioridades e ordens, com os rótulos da API. */
export function useWishlistOptions() {
  return useQuery({
    queryKey: ["wishlist", "options"],
    queryFn: ({ signal }) => api.get("/api/v1/wishlist/options/", { signal }),
    staleTime: Infinity,
  });
}

/** Cria, ou altera só os campos enviados. */
export function useSaveWish() {
  return useSectionWrite(
    "wishlist",
    ({ id, values }: { id: number | undefined; values: Partial<WishValues> }) =>
      id === undefined
        ? api.post("/api/v1/wishlist/", { body: values as Wish })
        : api.patch("/api/v1/wishlist/{id}/", { path: { id }, body: values }),
  );
}

export function useDeleteWish() {
  return useSectionWrite("wishlist", (id: number) =>
    api.delete("/api/v1/wishlist/{id}/", { path: { id } }),
  );
}
