/* Compras: `/api/v1/shopping/` (RF08). */
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { useRowToggle, useSectionWrite } from "../sections/sectionData";

export type ShoppingItem = components["schemas"]["ShoppingItem"];
export type ShoppingOptions = components["schemas"]["ShoppingOptions"];
export type ShoppingCounters = components["schemas"]["ShoppingCounters"];

/** O que o formulário grava. Marcar como comprado é uma ação à parte. */
export interface ItemValues {
  name: string;
  quantity: number;
  category: NonNullable<ShoppingItem["category"]>;
}

/** Uma página, já agrupada por categoria pela API. */
export function useShoppingItems(page: number) {
  const query = { page: page === 1 ? undefined : page };
  return useQuery({
    queryKey: ["shopping", "list", query],
    queryFn: ({ signal }) => api.get("/api/v1/shopping/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

export function useShoppingCounters() {
  return useQuery({
    queryKey: ["shopping", "counters"],
    queryFn: ({ signal }) => api.get("/api/v1/shopping/counters/", { signal }),
  });
}

/** Categorias, com os rótulos da API. */
export function useShoppingOptions() {
  return useQuery({
    queryKey: ["shopping", "options"],
    queryFn: ({ signal }) => api.get("/api/v1/shopping/options/", { signal }),
    staleTime: Infinity,
  });
}

/** Cria, ou altera só os campos enviados. */
export function useSaveItem() {
  return useSectionWrite(
    "shopping",
    ({ id, values }: { id: number | undefined; values: Partial<ItemValues> }) =>
      id === undefined
        ? api.post("/api/v1/shopping/", { body: values as ShoppingItem })
        : api.patch("/api/v1/shopping/{id}/", { path: { id }, body: values }),
  );
}

export function useDeleteItem() {
  return useSectionWrite("shopping", (id: number) =>
    api.delete("/api/v1/shopping/{id}/", { path: { id } }),
  );
}

export function useClearPurchased() {
  return useSectionWrite("shopping", () => api.post("/api/v1/shopping/clear-purchased/"));
}

/** Marca (`true`) ou desmarca como comprado, com efeito imediato na tela. */
export function useTogglePurchased() {
  return useRowToggle<ShoppingItem>(
    "shopping",
    (id, purchased) =>
      api.post(
        purchased ? "/api/v1/shopping/{id}/purchase/" : "/api/v1/shopping/{id}/unpurchase/",
        { path: { id } },
      ),
    (item, purchased) => ({ ...item, is_purchased: purchased }),
  );
}
