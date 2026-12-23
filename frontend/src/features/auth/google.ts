/* Retornos do fluxo "Continuar com Google" e o destino depois de entrar. */
import { safeNextPath } from "./redirects";
import type { AccountState } from "./sessionContext";

const UNKNOWN = "Não foi possível concluir com o Google. Tente novamente.";

/** Marcadores `?erro=` do SIGP (`accounts/adapters.py`). */
const MARKERS: Record<string, string> = {
  email_em_uso:
    "Já existe uma conta com este e-mail. Entre com seu usuário e senha e vincule o Google em Configurações → Segurança.",
  email_nao_verificado:
    "O Google não confirmou o e-mail desta conta. Use outra conta Google ou crie a conta com e-mail e senha.",
  outra_conta: "Essa não é a conta Google vinculada a este usuário. Nada foi alterado.",
  confirmacao_antiga:
    "O Google reaproveitou uma autenticação antiga. Saia da sua conta Google, entre de novo e confirme outra vez.",
  google_ja_vinculado: "Já há uma conta Google vinculada. Desvincule-a antes de vincular outra.",
  confirmacao_necessaria:
    "Confirme a sua senha atual e vincule o Google de novo. A confirmação vale por 5 minutos.",
};

/** Códigos `?error=` do allauth. */
const ERRORS: Record<string, string> = {
  cancelled: "O acesso pelo Google foi cancelado.",
  denied: "O Google recusou o acesso.",
  connected_other: "Essa conta Google já está vinculada a outro usuário.",
};

const lookup = (messages: Record<string, string>, key: string) =>
  (Object.hasOwn(messages, key) ? messages[key] : undefined) ?? UNKNOWN;

/** Mensagem do erro que veio na URL de volta, se houver. Nunca repete o que veio. */
export function googleError(params: URLSearchParams): string | undefined {
  const marker = params.get("erro");
  if (marker !== null) return lookup(MARKERS, marker);
  const code = params.get("error");
  return code === null ? undefined : lookup(ERRORS, code);
}

/** O que dizer a quem voltou do Google para Configurações → Segurança. */
export function returnNotice(
  params: URLSearchParams,
): { tone: "error" | "success"; message: string } | undefined {
  const error = googleError(params);
  if (error) return { tone: "error", message: error };
  if (params.get("google") === "vinculado")
    return { tone: "success", message: "Google vinculado." };
  if (params.get("reauth") === "ok") return { tone: "success", message: "Identidade confirmada." };
  return undefined;
}

/** Próxima tela de quem tem sessão: aceite, código, onboarding ou o destino. */
export function nextStep(account: AccountState, next: string | null): string {
  if (account.consentRequired) {
    return next ? `/aceite?next=${encodeURIComponent(next)}` : "/aceite";
  }
  if (account.showCode) return "/seu-codigo";
  if (!account.onboardingCompleted) return "/boas-vindas/secoes";
  return safeNextPath(next);
}
