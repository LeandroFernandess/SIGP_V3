import type { NavUser } from "../../components/navigation";
import { useSession } from "./sessionContext";

/** Usuário logado. Só pode ser usado atrás de `RequireSession`. */
export function useCurrentUser(): NavUser {
  const { session } = useSession();
  if (session.status !== "authenticated") throw new Error("Tela privada sem sessão.");
  return session.user;
}
