/* IA: o que está ligado no servidor e os consentimentos, `/api/v1/ai/` (§15.10). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";

export type AiStatus = components["schemas"]["AIStatus"];
export type Consents = components["schemas"]["Consents"];
export type Preferences = components["schemas"]["AIPreferences"];

export const AI_STATUS_KEY = ["ai", "status"] as const;

/** Recursos ligados e consentimentos da pessoa. */
export function useAiStatus() {
  return useQuery({
    queryKey: AI_STATUS_KEY,
    queryFn: ({ signal }) => api.get("/api/v1/ai/status/", { signal }),
  });
}

/** Grava um ou os dois consentimentos; o que não vai fica como está. */
export function useSaveConsents() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: Consents) => api.put("/api/v1/ai/consents/", { body }),
    onSuccess: async (data) => {
      await queryClient.cancelQueries({ queryKey: AI_STATUS_KEY });
      queryClient.setQueryData<AiStatus>(AI_STATUS_KEY, data);
    },
  });
}

/** Grava a potência de raciocínio escolhida (média ou alta, D-44). */
export function useSavePreferences() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: Preferences) => api.put("/api/v1/ai/preferences/", { body }),
    onSuccess: async (data) => {
      await queryClient.cancelQueries({ queryKey: AI_STATUS_KEY });
      queryClient.setQueryData<AiStatus>(AI_STATUS_KEY, data);
    },
  });
}
