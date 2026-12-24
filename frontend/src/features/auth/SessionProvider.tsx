import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useLayoutEffect, useMemo, useState, type ReactNode } from "react";

import { api, ApiError } from "../../lib/api";
import { setTheme } from "../../lib/theme";
import { clearTabs } from "../../tabs/storage";
import { SESSION_KEY, type SessionData } from "./session";
import { SessionContext, type Session } from "./sessionContext";

const isSessionQuery = (query: { queryKey: readonly unknown[] }) =>
  query.queryKey[0] === SESSION_KEY[0];

/**
 * Guarda a sessão da SPA, lida de `GET /api/v1/auth/session/`.
 *
 * A sessão é o cookie `HttpOnly` do Django: aqui fica só o que a tela mostra, em
 * memória. Quem protege os dados é a API, não a guarda de rotas.
 */
export function SessionProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [signedOut, setSignedOut] = useState(false);
  const query = useQuery({
    queryKey: SESSION_KEY,
    queryFn: async ({ signal }) => {
      const next = await api.get("/api/v1/auth/session/", { signal });
      const previous = queryClient.getQueryData<SessionData>(SESSION_KEY);
      // Outra aba pode ter saído ou entrado com outra conta (PRD §15.5).
      if (previous && previous.user?.code !== next.user?.code) {
        queryClient.removeQueries({ predicate: (item) => !isSessionQuery(item) });
      }
      if (next.user) setSignedOut(false);
      return next;
    },
  });
  const { data, isError } = query;

  // O tema da conta vale assim que a sessão chega (login, outra aba, outro
  // aparelho). Sem sessão fica o último, que o cookie lembra.
  const theme = data?.user?.theme;
  useLayoutEffect(() => {
    if (theme) setTheme(theme);
  }, [theme]);

  const session = useMemo<Session>(() => {
    if (data?.user) {
      return {
        status: "authenticated",
        user: {
          name: data.user.full_name,
          code: data.user.code,
          avatarUrl: data.user.avatar_url ?? undefined,
        },
        account: {
          consentRequired: data.consent_required,
          hasPassword: data.has_password,
          reauthRecent: data.reauth_recent,
          showCode: data.show_code,
          onboardingCompleted: data.user.onboarding_completed,
        },
      };
    }
    if (data) return { status: "anonymous", signedOut };
    return { status: isError ? "error" : "loading" };
  }, [data, isError, signedOut]);

  /** Troca a sessão e descarta os dados de quem estava antes (PRD §15.5). */
  const replace = useCallback(
    (next: (current: SessionData | undefined) => SessionData | undefined) => {
      // Uma consulta em voo traria a sessão antiga por cima da nova.
      void queryClient.cancelQueries({ queryKey: SESSION_KEY });
      queryClient.removeQueries({ predicate: (item) => !isSessionQuery(item) });
      queryClient.setQueryData<SessionData>(SESSION_KEY, next);
    },
    [queryClient],
  );

  const end = useCallback(
    (requested: boolean) => {
      setSignedOut(requested);
      replace((current) => current && { ...current, user: null, consent_required: false });
    },
    [replace],
  );

  const value = useMemo(
    () => ({
      session,
      signIn: (next: SessionData) => {
        setSignedOut(false);
        replace(() => next);
      },
      signOut: async () => {
        try {
          await api.post("/api/v1/auth/logout/");
        } catch (error) {
          // 401: a sessão já tinha acabado.
          if (!(error instanceof ApiError && error.status === 401)) throw error;
        }
        // Quem sai não deixa as guias para a próxima conta neste navegador.
        clearTabs();
        end(true);
      },
      expire: () => {
        end(false);
      },
      refresh: () => {
        void queryClient.invalidateQueries({ queryKey: SESSION_KEY });
      },
    }),
    [session, replace, end, queryClient],
  );

  return <SessionContext value={value}>{children}</SessionContext>;
}
