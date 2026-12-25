/* Lembretes: `/api/v1/reminders/` (RF15). */
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { useSectionWrite } from "../sections/sectionData";

export type Reminder = components["schemas"]["Reminder"];
export type ReminderOptions = components["schemas"]["ReminderOptions"];
export type ReminderStatus = Reminder["status"];
export type ReminderCategory = NonNullable<Reminder["category"]>;
export type ReminderUnit = NonNullable<Reminder["interval_unit"]>;

/** Os campos que o formulário grava. */
export interface ReminderValues {
  title: string;
  category: ReminderCategory;
  repeat: boolean;
  interval_value: number;
  interval_unit: ReminderUnit;
  last_done_on: string;
  notes: string;
}

/** Uma página, do mais antigo em "última vez" para o mais recente. */
export function useReminders(page: number) {
  return useQuery({
    queryKey: ["reminders", "list", page],
    queryFn: ({ signal }) =>
      api.get("/api/v1/reminders/", {
        query: { page: page === 1 ? undefined : page },
        signal,
      }),
    placeholderData: keepPreviousData,
  });
}

/** Categorias, unidades e situações, com os rótulos da API. */
export function useReminderOptions() {
  return useQuery({
    queryKey: ["reminders", "options"],
    queryFn: ({ signal }) => api.get("/api/v1/reminders/options/", { signal }),
    staleTime: Infinity,
  });
}

/** Cria, ou altera só os campos enviados. */
export function useSaveReminder() {
  return useSectionWrite(
    "reminders",
    ({ id, values }: { id: number | undefined; values: Partial<ReminderValues> }) =>
      id === undefined
        ? api.post("/api/v1/reminders/", { body: values as Reminder })
        : api.patch("/api/v1/reminders/{id}/", { path: { id }, body: values }),
  );
}

export function useDeleteReminder() {
  return useSectionWrite("reminders", (id: number) =>
    api.delete("/api/v1/reminders/{id}/", { path: { id } }),
  );
}

/** "Feito hoje": o servidor grava a data de hoje em São Paulo e recalcula (CA-15.2). */
export function useDoneReminder() {
  return useSectionWrite("reminders", (id: number) =>
    api.post("/api/v1/reminders/{id}/done/", { path: { id } }),
  );
}
