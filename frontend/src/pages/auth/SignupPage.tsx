import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { Link, Navigate } from "react-router";

import { Button } from "../../components/Button";
import { BUTTON_BASE, BUTTON_VARIANTS } from "../../components/buttonStyles";
import { Checkbox } from "../../components/Checkbox";
import { Input } from "../../components/Input";
import { fieldError, formError, textValue, useFocusOnError } from "../../features/auth/forms";
import { useSession } from "../../features/auth/sessionContext";
import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { cx } from "../../lib/cx";
import { LoadingScreen } from "../LoadingScreen";
import { AuthLayout, FooterLink, FormError, LINK_CLASS } from "./AuthLayout";

/** O código recém-gerado, para a pessoa anotar (RF01.2). */
function CodeScreen({ code }: { code: string }) {
  return (
    <AuthLayout title="Conta criada" documentTitle="Seu código" focusTitle>
      <p>O seu código SIGP é:</p>
      <p data-testid="codigo" className="text-center font-mono text-4xl font-bold break-all">
        {code}
      </p>
      <p className="text-fg-soft">
        Anote este código: é com ele, junto com a senha, que você entra. O e-mail não serve para
        entrar, só para recuperar a senha.
      </p>
      <Link
        to="/boas-vindas/secoes"
        className={cx(BUTTON_BASE, BUTTON_VARIANTS.primary, "px-5 hover:bg-primary-hover")}
      >
        Continuar
      </Link>
    </AuthLayout>
  );
}

/** Tela `/cadastro`: cadastro local com o aceite da política (RF01.1, RF17.1). */
export function SignupPage() {
  const { session, signIn } = useSession();
  const [code, setCode] = useState<string>();
  const signup = useMutation({
    mutationFn: (body: components["schemas"]["Signup"]) =>
      api.post("/api/v1/auth/signup/", { body }),
    onSuccess: (data) => {
      setCode(data.user?.code);
      signIn(data);
    },
  });
  const form = useFocusOnError(signup.error);

  if (code) return <CodeScreen code={code} />;
  if (session.status === "loading") return <LoadingScreen />;
  if (session.status === "authenticated") return <Navigate to="/" replace />;

  return (
    <AuthLayout title="Criar conta" footer={<FooterLink to="/entrar">Já tenho conta</FooterLink>}>
      <form
        ref={form}
        noValidate
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          const data = new FormData(event.currentTarget);
          signup.mutate({
            full_name: textValue(data, "full_name"),
            email: textValue(data, "email"),
            password: textValue(data, "password"),
            password_confirm: textValue(data, "password_confirm"),
            accept_privacy: data.get("accept_privacy") !== null,
          });
        }}
      >
        <FormError message={formError(signup.error)} />
        <Input
          label="Nome completo"
          name="full_name"
          autoComplete="name"
          required
          error={fieldError(signup.error, "full_name")}
        />
        <Input
          label="E-mail"
          name="email"
          type="email"
          autoComplete="email"
          required
          error={fieldError(signup.error, "email")}
        />
        <Input
          label="Senha"
          name="password"
          type="password"
          autoComplete="new-password"
          hint="Pelo menos 8 caracteres. Evite senhas comuns ou só números."
          required
          error={fieldError(signup.error, "password")}
        />
        <Input
          label="Confirme a senha"
          name="password_confirm"
          type="password"
          autoComplete="new-password"
          required
          error={fieldError(signup.error, "password_confirm")}
        />
        <div>
          <Checkbox
            label="Li e aceito a Política de Privacidade"
            name="accept_privacy"
            error={fieldError(signup.error, "accept_privacy")}
          />
          <a href="/privacidade" target="_blank" rel="noreferrer" className={LINK_CLASS}>
            Ler a Política de Privacidade (abre em outra guia)
          </a>
        </div>
        <Button type="submit" loading={signup.isPending}>
          Criar conta
        </Button>
      </form>
    </AuthLayout>
  );
}
