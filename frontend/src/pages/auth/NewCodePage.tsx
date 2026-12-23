import { useMutation } from "@tanstack/react-query";
import { Navigate, useNavigate } from "react-router";

import { Button } from "../../components/Button";
import { formError } from "../../features/auth/forms";
import { nextStep } from "../../features/auth/google";
import { useSession } from "../../features/auth/sessionContext";
import { api } from "../../lib/api";
import { FormError } from "./AuthLayout";
import { CodeScreen } from "./CodeScreen";

/** Tela `/seu-codigo`: o código da conta criada pelo Google (RF01.5). */
export function NewCodePage() {
  const { session, refresh } = useSession();
  const navigate = useNavigate();
  const seen = useMutation({
    mutationFn: () => api.post("/api/v1/auth/code/seen/"),
    onSuccess: () => {
      void navigate("/boas-vindas/secoes", { replace: true });
      refresh();
    },
  });

  // A rota já é privada (`RequireSession`).
  if (session.status !== "authenticated") return null;
  const { account, user } = session;
  if ((account.consentRequired || !account.showCode) && !seen.isSuccess) {
    return <Navigate to={nextStep(account, null)} replace />;
  }

  return (
    <CodeScreen code={user.code}>
      <p className="text-fg-soft">
        Anote este código. Você entra pelo Google; para entrar também com o código, defina uma senha
        em Configurações → Segurança.
      </p>
      <FormError message={formError(seen.error)} />
      <Button
        loading={seen.isPending}
        onClick={() => {
          seen.mutate();
        }}
      >
        Continuar
      </Button>
    </CodeScreen>
  );
}
