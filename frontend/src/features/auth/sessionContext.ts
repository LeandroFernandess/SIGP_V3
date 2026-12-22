import { createContext, useContext } from "react";

import type { NavUser } from "../../components/navigation";
import type { SessionData } from "./session";

/** Estado da sessão. `signedOut` marca a saída pedida pela pessoa. */
export type Session =
  | { status: "loading" }
  | { status: "error" }
  | { status: "authenticated"; user: NavUser }
  | { status: "anonymous"; signedOut: boolean };

/** Sessão e o que se pode fazer com ela. */
export interface SessionApi {
  session: Session;
  /** Guarda a sessão devolvida pelo login ou pelo cadastro. */
  signIn: (data: SessionData) => void;
  /** "Sair". Rejeita se o servidor não encerrar a sessão. */
  signOut: () => Promise<void>;
  /** A API respondeu 401. */
  expire: () => void;
  /** Consulta a sessão de novo (ex.: depois de redefinir a senha). */
  refresh: () => void;
}

export const SessionContext = createContext<SessionApi | null>(null);

/** Sessão atual. Exige o `SessionProvider` acima na árvore. */
export function useSession(): SessionApi {
  const value = useContext(SessionContext);
  if (!value) throw new Error("useSession precisa do SessionProvider.");
  return value;
}
