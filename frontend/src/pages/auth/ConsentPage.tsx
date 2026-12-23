import { useMutation } from "@tanstack/react-query";
import { Navigate, useSearchParams } from "react-router";

import { Button } from "../../components/Button";
import { Checkbox } from "../../components/Checkbox";
import { fieldError, formError, useFocusOnError } from "../../features/auth/forms";
import { nextStep } from "../../features/auth/google";
import { useSession } from "../../features/auth/sessionContext";
import { api } from "../../lib/api";
import { AuthLayout, FormError, LINK_CLASS } from "./AuthLayout";

/** Tela `/aceite`: aceite da política por quem já tem sessão (RF17.1). */
export function ConsentPage() {
  const { session, signIn, signOut } = useSession();
  const [params] = useSearchParams();
  const consent = useMutation({
    mutationFn: (accept: boolean) =>
      api.post("/api/v1/auth/consent/", { body: { accept_privacy: accept } }),
    onSuccess: signIn,
  });
  const leave = useMutation({ mutationFn: signOut });
  const form = useFocusOnError(consent.error);

  // A rota já é privada (`RequireSession`).
  if (session.status !== "authenticated") return null;
  if (!session.account.consentRequired) {
    return <Navigate to={nextStep(session.account, params.get("next"))} replace />;
  }

  return (
    <AuthLayout title="Política de privacidade" documentTitle="Aceite da política" focusTitle>
      <p>
        {session.account.showCode
          ? "Este é o seu primeiro acesso pelo Google. Para continuar, leia a política e marque o aceite."
          : "Para continuar usando o SIGP, leia a política e marque o aceite."}
      </p>
      <form
        ref={form}
        noValidate
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          consent.mutate(new FormData(event.currentTarget).get("accept_privacy") !== null);
        }}
      >
        <FormError message={formError(consent.error) ?? formError(leave.error)} />
        <div>
          <Checkbox
            label="Li e aceito a Política de Privacidade"
            name="accept_privacy"
            error={fieldError(consent.error, "accept_privacy")}
          />
          <a href="/privacidade" target="_blank" rel="noreferrer" className={LINK_CLASS}>
            Ler a Política de Privacidade (abre em outra guia)
          </a>
        </div>
        <Button type="submit" loading={consent.isPending}>
          Continuar
        </Button>
        <Button
          variant="ghost"
          loading={leave.isPending}
          onClick={() => {
            leave.mutate();
          }}
        >
          Sair sem aceitar
        </Button>
      </form>
    </AuthLayout>
  );
}
