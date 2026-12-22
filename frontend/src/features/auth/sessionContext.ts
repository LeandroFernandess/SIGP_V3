import { createContext, useContext } from "react";

import type { NavUser } from "../../components/navigation";

/** Estado da sessão. `signedOut` marca a saída pedida pela pessoa. */
export type Session =
  { status: "authenticated"; user: NavUser } | { status: "anonymous"; signedOut?: boolean };

/** Sessão e o que se pode fazer com ela. */
export interface SessionApi {
  session: Session;
  /** Só em desenvolvimento: abre o layout com dados fictícios. */
  startDemo: (() => void) | undefined;
  /** "Sair". */
  signOut: () => void;
  /** A API respondeu 401. */
  expire: () => void;
}

export const SessionContext = createContext<SessionApi | null>(null);

/** Sessão atual. Exige o `SessionProvider` acima na árvore. */
export function useSession(): SessionApi {
  const value = useContext(SessionContext);
  if (!value) throw new Error("useSession precisa do SessionProvider.");
  return value;
}
