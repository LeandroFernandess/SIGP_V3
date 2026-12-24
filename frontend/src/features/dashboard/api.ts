/* Cartões do Início: `GET /api/v1/dashboard/` (RF06). */
import { useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";

/** O cartão de uma seção ativa, como a API o resume. */
export type DashboardCard = components["schemas"]["DashboardCard"];

export const DASHBOARD_KEY = ["dashboard"] as const;

/** Os cartões das seções ativas. */
export function useDashboard() {
  return useQuery({
    queryKey: DASHBOARD_KEY,
    queryFn: ({ signal }) => api.get("/api/v1/dashboard/", { signal }),
  });
}
