/* Finanças: `/api/v1/finances/` (RF24). As leituras só consultam o espelho local. */
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { useSectionWrite } from "../sections/sectionData";

export type Account = components["schemas"]["Account"];
export type AccountRef = components["schemas"]["AccountRef"];
export type Bill = components["schemas"]["Bill"];
export type BillDetail = components["schemas"]["BillDetail"];
export type DueDate = components["schemas"]["DueDate"];
export type InstallmentGroup = components["schemas"]["InstallmentGroup"];
export type Investment = components["schemas"]["Investment"];
export type InvestmentTotals = components["schemas"]["InvestmentTotals"];
export type AllocationSlice = components["schemas"]["AllocationSlice"];
export type Loan = components["schemas"]["Loan"];
export type LoanTotals = components["schemas"]["LoanTotals"];
export type NetWorth = components["schemas"]["NetWorth"];
export type Summary = components["schemas"]["Summary"];
export type SyncState = components["schemas"]["SyncState"];
export type Transaction = components["schemas"]["Transaction"];

/** Filtros do extrato; vazio é "sem filtro". */
export interface TransactionFilters {
  account: string;
  from: string;
  to: string;
  search: string;
  status: "" | Transaction["status"];
  card: string;
}

export const NO_FILTERS: TransactionFilters = {
  account: "",
  from: "",
  to: "",
  search: "",
  status: "",
  card: "",
};

/** O código da API quando faltam as credenciais do provedor no servidor. */
export const NOT_CONFIGURED = "finances_not_configured";

/** Enquanto outro processo sincroniza, de quanto em quanto tempo perguntar. */
const RUNNING_POLL_MS = 5000;

const pageParam = (page: number) => (page === 1 ? undefined : page);

/** Visão geral: contas, cartões, vencimentos e a última sincronização. */
export function useSummary() {
  return useQuery({
    queryKey: ["finances", "summary"],
    queryFn: ({ signal }) => api.get("/api/v1/finances/summary/", { signal }),
    refetchInterval: (query) =>
      query.state.data?.sync.status === "RUNNING" ? RUNNING_POLL_MS : false,
  });
}

/** Uma página do extrato, já filtrada pela API. */
export function useTransactions(filters: TransactionFilters, page: number) {
  const query = {
    account: filters.account ? Number(filters.account) : undefined,
    from: filters.from || undefined,
    to: filters.to || undefined,
    search: filters.search.trim() || undefined,
    status: filters.status || undefined,
    card_last4: filters.card || undefined,
    page: pageParam(page),
  };
  return useQuery({
    queryKey: ["finances", "transactions", query],
    queryFn: ({ signal }) => api.get("/api/v1/finances/transactions/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** As faturas fechadas de um cartão, pelo vencimento mais recente. */
export function useBills(account: number, page: number) {
  const query = { account, page: pageParam(page) };
  return useQuery({
    queryKey: ["finances", "bills", query],
    queryFn: ({ signal }) => api.get("/api/v1/finances/bills/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** Uma fatura com os lançamentos agrupados nela. */
export function useBill(id: number) {
  return useQuery({
    queryKey: ["finances", "bill", id],
    queryFn: ({ signal }) => api.get("/api/v1/finances/bills/{id}/", { path: { id }, signal }),
  });
}

/** Uma página dos parcelamentos prováveis. */
export function useInstallments(page: number) {
  const query = { page: pageParam(page) };
  return useQuery({
    queryKey: ["finances", "installments", query],
    queryFn: ({ signal }) => api.get("/api/v1/finances/installments/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** Uma página das posições de investimento: ativas primeiro. */
export function useInvestments(page: number) {
  const query = { page: pageParam(page) };
  return useQuery({
    queryKey: ["finances", "investments", query],
    queryFn: ({ signal }) => api.get("/api/v1/finances/investments/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** Uma página dos contratos de crédito. */
export function useLoans(page: number) {
  const query = { page: pageParam(page) };
  return useQuery({
    queryKey: ["finances", "loans", query],
    queryFn: ({ signal }) => api.get("/api/v1/finances/loans/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** O botão Atualizar: pede ao servidor que busque no provedor. */
export function useSync() {
  return useSectionWrite("finances", () => api.post("/api/v1/finances/sync/"));
}
