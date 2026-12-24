/* Perfil da conta: `GET` e `PATCH /api/v1/me/` (RF05.1). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { useSession } from "../auth/sessionContext";

export type Profile = components["schemas"]["Profile"];
/** O código nunca vai no corpo: ele não muda (CA-05.2). */
export type ProfileUpdate = components["schemas"]["PatchedProfileUpdate"];

export const PROFILE_KEY = ["me"] as const;

/** O perfil de quem está logado. */
export function useProfile() {
  return useQuery({
    queryKey: PROFILE_KEY,
    queryFn: ({ signal }) => api.get("/api/v1/me/", { signal }),
  });
}

/** Grava o perfil e atualiza o que a sessão mostra (nome, iniciais). */
export function useSaveProfile() {
  const queryClient = useQueryClient();
  const { refresh } = useSession();
  return useMutation({
    mutationFn: (body: ProfileUpdate) => api.patch("/api/v1/me/", { body }),
    onSuccess: (profile) => {
      queryClient.setQueryData<Profile>(PROFILE_KEY, profile);
      refresh();
    },
  });
}
