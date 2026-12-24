/* Foto de perfil: `POST` e `DELETE /api/v1/me/avatar/` (RF04.2). */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";

import { api } from "../../lib/api";
import { SESSION_KEY, type SessionData } from "../auth/session";
import { useSession } from "../auth/sessionContext";
import { PROFILE_KEY, type Profile } from "./profile";

/** O que a API aceita, para avisar antes do envio (PRD §15.4). */
export const PHOTO_RULES = {
  extensions: ["jpg", "jpeg", "png", "webp"],
  accept: "image/jpeg,image/png,image/webp",
  typesLabel: "JPEG, PNG ou WebP",
  subject: "A foto",
  maxBytes: 2 * 1024 * 1024,
} as const;

/** Mostra o perfil novo na tela, na sidebar e nas outras guias. */
function useApplyProfile() {
  const queryClient = useQueryClient();
  const { refresh } = useSession();
  return useCallback(
    (profile: Profile) => {
      queryClient.setQueryData<Profile>(PROFILE_KEY, profile);
      queryClient.setQueryData<SessionData>(SESSION_KEY, (current) =>
        current?.user
          ? { ...current, user: { ...current.user, avatar_url: profile.avatar_url } }
          : current,
      );
      refresh();
    },
    [queryClient, refresh],
  );
}

/** Envia ou troca a foto. */
export function useUploadPhoto() {
  const apply = useApplyProfile();
  return useMutation({
    mutationFn: (file: File) => {
      const body = new FormData();
      body.append("avatar", file);
      return api.post("/api/v1/me/avatar/", { body });
    },
    onSuccess: apply,
  });
}

/** Remove a foto; o avatar volta às iniciais. */
export function useRemovePhoto() {
  const apply = useApplyProfile();
  return useMutation({
    mutationFn: () => api.delete("/api/v1/me/avatar/"),
    onSuccess: apply,
  });
}
