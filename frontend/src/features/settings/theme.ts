/* Escolha do tema: vale na hora e, com sessão, é gravada na conta (RF04.3). */
import { useMutation, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { useCallback } from "react";

import { useToast } from "../../components/toastContext";
import { api, ApiError } from "../../lib/api";
import { setTheme, type Theme } from "../../lib/theme";
import { SESSION_KEY, type SessionData } from "../auth/session";
import { useSession } from "../auth/sessionContext";
import { PROFILE_KEY, type Profile } from "./profile";

const THEME_KEY = ["theme"] as const;
/** O último tema que o servidor confirmou, para voltar a ele se a gravação falhar. */
const confirmedThemes = new WeakMap<QueryClient, Theme>();

/**
 * Troca o tema. Sem sessão, só este navegador lembra (cookie). Com sessão, a
 * escolha aparece na hora em todas as guias, as gravações seguem em ordem e, se a
 * última falhar, a tela volta ao que o servidor tem e avisa.
 */
export function useThemeChoice(): (theme: Theme) => void {
  const { session } = useSession();
  const signedIn = session.status === "authenticated";
  const queryClient = useQueryClient();
  const toast = useToast();

  /** Aplica o tema à página e o guarda na sessão em memória. */
  const show = useCallback(
    (theme: Theme) => {
      // Direto também: se a sessão voltar ao valor anterior antes de a tela ser
      // redesenhada, o `SessionProvider` não vê mudança nenhuma.
      setTheme(theme);
      queryClient.setQueryData<SessionData>(SESSION_KEY, (current) =>
        current?.user ? { ...current, user: { ...current.user, theme } } : current,
      );
    },
    [queryClient],
  );
  /** Se esta é a única gravação em andamento. */
  const isLast = () => queryClient.isMutating({ mutationKey: THEME_KEY }) === 1;

  const { mutate } = useMutation({
    mutationKey: THEME_KEY,
    // Uma de cada vez, na ordem dos cliques.
    scope: { id: "theme" },
    mutationFn: (theme: Theme) => api.patch("/api/v1/me/", { body: { theme } }),
    onSuccess: (profile, theme) => {
      confirmedThemes.set(queryClient, theme);
      queryClient.setQueryData<Profile>(PROFILE_KEY, (current) => current && profile);
      if (isLast()) show(theme);
    },
    onError: (error) => {
      // 401: a sessão acabou, e a tela de login fica com o tema escolhido.
      if (!isLast() || (error instanceof ApiError && error.status === 401)) return;
      const confirmed = confirmedThemes.get(queryClient);
      if (confirmed) show(confirmed);
      toast({ tone: "error", message: "Não foi possível salvar o tema. Tente novamente." });
    },
  });

  return useCallback(
    (theme: Theme) => {
      const saved = queryClient.getQueryData<SessionData>(SESSION_KEY)?.user?.theme;
      if (!signedIn || !saved) {
        setTheme(theme);
        return;
      }
      if (queryClient.isMutating({ mutationKey: THEME_KEY }) === 0) {
        confirmedThemes.set(queryClient, saved);
      }
      // Uma consulta da sessão em voo traria o tema anterior.
      void queryClient.cancelQueries({ queryKey: SESSION_KEY });
      show(theme);
      mutate(theme);
    },
    [signedIn, queryClient, show, mutate],
  );
}
