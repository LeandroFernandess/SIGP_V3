/* Renda mensal: `/api/v1/income/salary/` (RF09). */
import { useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { useSectionWrite } from "../sections/sectionData";

/** O salário gravado; `amount` é nulo enquanto não houver valor cadastrado. */
export type Salary = components["schemas"]["Salary"];

/** `GET /api/v1/income/salary/`. */
export function useSalary() {
  return useQuery({
    queryKey: ["income", "salary"],
    queryFn: ({ signal }) => api.get("/api/v1/income/salary/", { signal }),
  });
}

/** Grava o salário em reais; salvar de novo substitui o valor anterior (CA-09.3). */
export function useSaveSalary() {
  return useSectionWrite("income", (amount: string) =>
    api.put("/api/v1/income/salary/", { body: { amount } }),
  );
}
