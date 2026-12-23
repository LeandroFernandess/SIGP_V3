/*
 * Contas Google vinculadas, pela API headless do allauth. Fica fora do cliente
 * tipado porque não está no OpenAPI do SIGP e tem outro envelope de erro. As
 * recusas do próprio SIGP nessas rotas (CSRF, 404) vêm no envelope da API.
 */
import { getCsrfToken } from "../csrf";
import { isErrorBody } from "./client";
import { ApiError, notifyUnauthorized } from "./index";

const PROVIDERS_URL = "/_allauth/browser/v1/account/providers";

/** Conta de um provedor vinculada ao usuário. */
export interface ProviderAccount {
  uid: string;
  /** Como a pessoa a reconhece: e-mail ou nome. */
  display: string;
  provider: { id: string; name: string };
}

interface Envelope {
  data?: ProviderAccount[];
  errors?: { code?: string }[];
}

async function request(method: "GET" | "DELETE", body?: object): Promise<ProviderAccount[]> {
  const headers = new Headers({ Accept: "application/json" });
  const token = method === "GET" ? undefined : getCsrfToken();
  if (token) headers.set("X-CSRFToken", token);
  if (body) headers.set("Content-Type", "application/json");

  const response = await fetch(PROVIDERS_URL, {
    method,
    headers,
    credentials: "same-origin",
    body: body ? JSON.stringify(body) : null,
  });
  const payload: unknown = await response.json().catch(() => null);
  if (response.status === 401) notifyUnauthorized();
  if (!response.ok && isErrorBody(payload)) {
    throw new ApiError(response.status, payload.code, payload.detail, payload.fields);
  }
  const envelope = payload as Envelope | null;
  if (!response.ok || !envelope?.data) {
    // Só o código interessa: o texto do allauth vem em inglês.
    const code = envelope?.errors?.[0]?.code ?? "unexpected_error";
    throw new ApiError(response.status, code, "");
  }
  return envelope.data;
}

export const listProviderAccounts = () => request("GET");

export const unlinkProviderAccount = (account: ProviderAccount) =>
  request("DELETE", { provider: account.provider.id, account: account.uid });
