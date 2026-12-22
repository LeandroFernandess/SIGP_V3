import { Navigate, Outlet, useLocation } from "react-router";

import { loginPath } from "./redirects";
import { useSession } from "./sessionContext";

/** Guarda das rotas privadas: sem sessão, vai para `/entrar?next=`. */
export function RequireSession() {
  const { session } = useSession();
  const { pathname, search } = useLocation();

  if (session.status === "authenticated") return <Outlet />;
  // Quem clicou em "Sair" não quer voltar para onde estava.
  return (
    <Navigate to={session.signedOut ? "/entrar" : loginPath(`${pathname}${search}`)} replace />
  );
}
