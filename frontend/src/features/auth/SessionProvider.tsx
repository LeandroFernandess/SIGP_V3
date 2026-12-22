import { useCallback, useMemo, useState, type ReactNode } from "react";

import { DEMO_USER } from "../demo/data";
import { SessionContext, type Session } from "./sessionContext";

const DEMO_KEY = "sigp-demo-session";

function initialSession(): Session {
  return import.meta.env.DEV && sessionStorage.getItem(DEMO_KEY)
    ? { status: "authenticated", user: DEMO_USER }
    : { status: "anonymous" };
}

/**
 * Guarda a sessão da SPA.
 *
 * Ainda não há endpoint de sessão (`/api/v1/auth/session/` é da Sprint 2): em
 * produção a pessoa é sempre anônima. Em desenvolvimento, uma sessão fictícia
 * permite navegar pelo layout. Ela não dá acesso a nada: quem protege os dados
 * é a API.
 */
export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState(initialSession);

  const end = useCallback((signedOut: boolean) => {
    sessionStorage.removeItem(DEMO_KEY);
    setSession({ status: "anonymous", signedOut });
  }, []);

  const value = useMemo(
    () => ({
      session,
      startDemo: import.meta.env.DEV
        ? () => {
            sessionStorage.setItem(DEMO_KEY, "1");
            setSession({ status: "authenticated", user: DEMO_USER });
          }
        : undefined,
      signOut: () => {
        end(true);
      },
      expire: () => {
        end(false);
      },
    }),
    [session, end],
  );

  return <SessionContext value={value}>{children}</SessionContext>;
}
