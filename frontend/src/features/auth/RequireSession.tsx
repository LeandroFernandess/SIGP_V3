import { Navigate, Outlet, useLocation } from "react-router";

import { LoadingScreen } from "../../pages/LoadingScreen";
import { FailurePage } from "../../pages/FailurePage";
import { loginPath } from "./redirects";
import { useSession } from "./sessionContext";

/** Guarda das rotas privadas: sem sessão, vai para `/entrar?next=`. */
export function RequireSession() {
  const { session } = useSession();
  const { pathname, search } = useLocation();

  if (session.status === "loading") return <LoadingScreen />;
  // Sem saber quem é a pessoa, pedir login de novo seria engano.
  if (session.status === "error") return <FailurePage />;
  if (session.status === "authenticated") return <Outlet />;
  // Quem clicou em "Sair" não quer voltar para onde estava.
  return (
    <Navigate to={session.signedOut ? "/entrar" : loginPath(`${pathname}${search}`)} replace />
  );
}
