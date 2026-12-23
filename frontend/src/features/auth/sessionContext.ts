import { createContext, useContext } from "react";

import type { NavUser } from "../../components/navigation";
import type { SessionData } from "./session";

/** O que as telas precisam saber da conta que está logada. */
export interface AccountState {
  /** Falta aceitar a Política de Privacidade (RF17.1). */
  consentRequired: boolean;
  hasPassword: boolean;
  /** Identidade confirmada há pouco (PRD §15.2). */
  reauthRecent: boolean;
  /** Conta recém-criada pelo Google, que ainda não viu o código. */
  showCode: boolean;
  onboardingCompleted: boolean;
}

/** Estado da sessão. `signedOut` marca a saída pedida pela pessoa. */
export type Session =
  | { status: "loading" }
  | { status: "error" }
  | { status: "authenticated"; user: NavUser; account: AccountState }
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
