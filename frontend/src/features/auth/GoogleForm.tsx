import { useRef } from "react";

import { Button } from "../../components/Button";
import type { ButtonVariant } from "../../components/buttonStyles";
import { getCsrfToken } from "../../lib/csrf";

const REDIRECT_URL = "/_allauth/browser/v1/auth/provider/redirect";

/**
 * Leva a pessoa ao Google. É um formulário comum, não XHR: a resposta é um
 * redirecionamento que o navegador precisa seguir por inteiro.
 */
export function GoogleForm({
  process,
  callbackUrl,
  label,
  variant = "secondary",
}: {
  /** `connect` vincula à conta logada; `login` entra ou confirma a identidade. */
  process: "login" | "connect";
  /** Rota da SPA para onde o servidor volta. */
  callbackUrl: string;
  label: string;
  variant?: ButtonVariant;
}) {
  const token = useRef<HTMLInputElement>(null);
  return (
    <form
      method="post"
      action={REDIRECT_URL}
      className="flex flex-col"
      onSubmit={() => {
        // O Django troca o token no login e no logout: vale o do momento do envio.
        if (token.current) token.current.value = getCsrfToken() ?? "";
      }}
    >
      <input
        ref={token}
        type="hidden"
        name="csrfmiddlewaretoken"
        defaultValue={getCsrfToken() ?? ""}
      />
      <input type="hidden" name="provider" value="google" />
      <input type="hidden" name="process" value={process} />
      <input type="hidden" name="callback_url" value={callbackUrl} />
      <Button type="submit" variant={variant} icon="google">
        {label}
      </Button>
    </form>
  );
}
