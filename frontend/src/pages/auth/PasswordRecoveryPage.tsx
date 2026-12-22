import { useMutation } from "@tanstack/react-query";

import { Button } from "../../components/Button";
import { Input } from "../../components/Input";
import { fieldError, formError, textValue, useFocusOnError } from "../../features/auth/forms";
import { useSession } from "../../features/auth/sessionContext";
import { Icon } from "../../icons/Icon";
import { api } from "../../lib/api";
import { LoadingScreen } from "../LoadingScreen";
import { AuthLayout, FooterLink, FormError } from "./AuthLayout";

/** Tela `/recuperar-senha`. A resposta é a mesma, exista a conta ou não (CA-01.9). */
export function PasswordRecoveryPage() {
  const { session } = useSession();
  const recovery = useMutation({
    mutationFn: (identifier: string) =>
      api.post("/api/v1/auth/password/reset/", { body: { identifier } }),
  });
  const form = useFocusOnError(recovery.error);

  if (session.status === "loading") return <LoadingScreen />;

  return (
    <AuthLayout
      title="Recuperar senha"
      footer={<FooterLink to="/entrar">Voltar para Entrar</FooterLink>}
    >
      {!recovery.data && (
        <form
          ref={form}
          noValidate
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            recovery.mutate(textValue(new FormData(event.currentTarget), "identifier"));
          }}
        >
          <FormError message={formError(recovery.error)} />
          <Input
            label="Código SIGP ou e-mail"
            name="identifier"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            required
            error={fieldError(recovery.error, "identifier")}
          />
          <Button type="submit" loading={recovery.isPending}>
            Enviar link
          </Button>
        </form>
      )}
      <div role="status">
        {recovery.data && (
          <p className="status-enter flex items-start gap-2">
            <Icon name="check-circle" className="mt-0.5 shrink-0 text-success" />
            {recovery.data.detail}
          </p>
        )}
      </div>
      <p className="text-sm text-muted">
        Criou a conta pelo Google? Você não recebe este link: entre pelo Google e, se quiser, defina
        uma senha em Configurações.
      </p>
    </AuthLayout>
  );
}
