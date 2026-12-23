import { Navigate, useSearchParams } from "react-router";

import { googleError, nextStep } from "../../features/auth/google";
import { useSession } from "../../features/auth/sessionContext";
import { FailurePage } from "../FailurePage";
import { LoadingScreen } from "../LoadingScreen";
import { AuthLayout, FooterLink, FormError } from "./AuthLayout";

/** Tela `/retorno-google`: decide o que vem depois do Google (RF01.5, RF01.6). */
export function GoogleReturnPage() {
  const { session } = useSession();
  const [params] = useSearchParams();
  const error = googleError(params);

  if (error === undefined) {
    if (session.status === "loading") return <LoadingScreen />;
    if (session.status === "error") return <FailurePage />;
    if (session.status === "authenticated") {
      return <Navigate to={nextStep(session.account, params.get("next"))} replace />;
    }
  }

  return (
    <AuthLayout
      title="Entrar com Google"
      focusTitle
      footer={<FooterLink to="/entrar">Ir para Entrar</FooterLink>}
    >
      <FormError message={error ?? "Não foi possível concluir com o Google. Tente novamente."} />
    </AuthLayout>
  );
}
