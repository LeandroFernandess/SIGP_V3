import { useEffect } from "react";
import { Router } from "react-router";

import { useSession } from "../features/auth/sessionContext";
import { setUnauthorizedHandler } from "../lib/api";
import { isAppPath } from "../tabs/paths";
import { browserNavigator, useAddress } from "./address";
import { AppRoutes } from "./AppRoutes";
import { Workspace } from "./Workspace";

/**
 * Escolhe entre as guias e as telas de fora delas.
 *
 * As guias têm cada uma o seu roteador em memória (D-24), e o React Router não
 * aceita um roteador dentro de outro: por isso elas ficam fora do roteador do
 * navegador. Sem sessão ou sem a escolha de seções, um endereço do app cai nas
 * rotas de fora, onde as guardas levam ao login ou ao onboarding.
 */
export function AppRoot() {
  const path = useAddress();
  const { session, expire } = useSession();

  // 401 em qualquer guia ou tela: a sessão acabou, e as guardas levam ao login
  // guardando a rota atual (RF01.9). As guias continuam no `sessionStorage`.
  useEffect(() => setUnauthorizedHandler(expire), [expire]);

  const inTabs =
    session.status === "authenticated" && session.account.onboardingCompleted && isAppPath(path);
  // A key separa as contas: outra pessoa começa com as próprias guias.
  if (inTabs) return <Workspace key={session.user.code} />;

  return (
    <Router location={path} navigator={browserNavigator}>
      <AppRoutes />
    </Router>
  );
}
