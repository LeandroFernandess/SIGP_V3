import { Navigate, Outlet } from "react-router";

import { ONBOARDING_PATH } from "../../app/sections";
import { useSession } from "../auth/sessionContext";

/**
 * Guarda das telas do app: sem a escolha de seções, tudo leva a ela (CA-03.1).
 * Fica dentro do `RequireSession`; quem protege os dados é a API.
 */
export function RequireOnboarding() {
  const { session } = useSession();
  if (session.status === "authenticated" && !session.account.onboardingCompleted) {
    return <Navigate to={ONBOARDING_PATH} replace />;
  }
  return <Outlet />;
}
