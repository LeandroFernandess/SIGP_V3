import { useMutation } from "@tanstack/react-query";
import { useParams } from "react-router";

import { Button } from "../../components/Button";
import { Input } from "../../components/Input";
import { fieldError, formError, textValue, useFocusOnError } from "../../features/auth/forms";
import { useSession } from "../../features/auth/sessionContext";
import { api } from "../../lib/api";
import { LoadingScreen } from "../LoadingScreen";
import { AuthLayout, FooterLink, FormError } from "./AuthLayout";

/** Tela `/redefinir-senha/:uid/:token`, aberta pelo link do e-mail. */
export function PasswordResetPage() {
  const { uid = "", token = "" } = useParams();
  const { session, refresh } = useSession();
  const reset = useMutation({
    mutationFn: (passwords: { new_password: string; new_password_confirm: string }) =>
      api.post("/api/v1/auth/password/reset/confirm/", { body: { uid, token, ...passwords } }),
    // Trocar a senha encerra as sessões abertas, inclusive a deste navegador.
    onSuccess: refresh,
  });
  const form = useFocusOnError(reset.error);
  const linkError = fieldError(reset.error, "token") ?? fieldError(reset.error, "uid");

  if (session.status === "loading") return <LoadingScreen />;

  if (reset.isSuccess) {
    return (
      <AuthLayout title="Senha redefinida" focusTitle>
        <p role="status">Pronto. Entre com o seu código SIGP e a senha nova.</p>
        <FooterLink to="/entrar">Entrar</FooterLink>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Redefinir senha"
      footer={<FooterLink to="/entrar">Voltar para Entrar</FooterLink>}
    >
      <form
        ref={form}
        noValidate
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          const data = new FormData(event.currentTarget);
          reset.mutate({
            new_password: textValue(data, "new_password"),
            new_password_confirm: textValue(data, "new_password_confirm"),
          });
        }}
      >
        <FormError message={linkError ?? formError(reset.error)} />
        {linkError && <FooterLink to="/recuperar-senha">Pedir um novo link</FooterLink>}
        <Input
          label="Nova senha"
          name="new_password"
          type="password"
          autoComplete="new-password"
          hint="Pelo menos 8 caracteres. Evite senhas comuns ou só números."
          required
          error={fieldError(reset.error, "new_password")}
        />
        <Input
          label="Confirme a nova senha"
          name="new_password_confirm"
          type="password"
          autoComplete="new-password"
          required
          error={fieldError(reset.error, "new_password_confirm")}
        />
        <Button type="submit" loading={reset.isPending}>
          Salvar nova senha
        </Button>
      </form>
    </AuthLayout>
  );
}
