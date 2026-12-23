import { useMutation } from "@tanstack/react-query";
import { Navigate, useSearchParams } from "react-router";

import { Button } from "../../components/Button";
import { Input } from "../../components/Input";
import { fieldError, formError, textValue, useFocusOnError } from "../../features/auth/forms";
import { safeNextPath } from "../../features/auth/redirects";
import { GoogleForm } from "../../features/auth/GoogleForm";
import { useSession } from "../../features/auth/sessionContext";
import { api } from "../../lib/api";
import { LoadingScreen } from "../LoadingScreen";
import { AuthLayout, FooterLink, FormError } from "./AuthLayout";

/** Tela `/entrar`: código SIGP e senha (D-03), ou a conta Google (RF01.5). */
export function LoginPage() {
  const { session, signIn } = useSession();
  const [params] = useSearchParams();
  const login = useMutation({
    mutationFn: (body: { username: string; password: string }) =>
      api.post("/api/v1/auth/login/", { body }),
    onSuccess: signIn,
  });
  const form = useFocusOnError(login.error);

  const next = safeNextPath(params.get("next"));
  const googleReturn =
    next === "/" ? "/retorno-google" : `/retorno-google?next=${encodeURIComponent(next)}`;

  // A sessão traz o cookie CSRF: antes dela o envio seria recusado.
  if (session.status === "loading") return <LoadingScreen />;
  // Vale depois do login e para quem já estava logado (CA-01.17).
  if (session.status === "authenticated") {
    return <Navigate to={next} replace />;
  }

  return (
    <AuthLayout
      title="Entrar"
      footer={
        <>
          <FooterLink to="/cadastro">Criar conta</FooterLink>
          <FooterLink to="/privacidade">Política de privacidade</FooterLink>
        </>
      }
    >
      <form
        ref={form}
        noValidate
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          const data = new FormData(event.currentTarget);
          login.mutate({
            username: textValue(data, "username"),
            password: textValue(data, "password"),
          });
        }}
      >
        <FormError message={formError(login.error)} />
        <Input
          label="Usuário"
          name="username"
          hint="O seu código SIGP, como SIGP01."
          autoComplete="username"
          autoCapitalize="characters"
          spellCheck={false}
          required
          error={fieldError(login.error, "username")}
        />
        <Input
          label="Senha"
          name="password"
          type="password"
          autoComplete="current-password"
          required
          error={fieldError(login.error, "password")}
        />
        <Button type="submit" loading={login.isPending}>
          Entrar
        </Button>
      </form>
      <GoogleForm process="login" callbackUrl={googleReturn} label="Continuar com Google" />
      <div className="text-center">
        <FooterLink to="/recuperar-senha">Esqueceu a senha?</FooterLink>
      </div>
    </AuthLayout>
  );
}
