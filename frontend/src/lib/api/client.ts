import { getCsrfToken } from "../csrf";
import type { components } from "./schema";

/** Envelope de erro da API, gerado a partir do OpenAPI. */
export type ApiErrorBody = components["schemas"]["ApiError"];

/** Erro de uma chamada à API. `message` é o texto em português para o usuário. */
export class ApiError extends Error {
  override readonly name = "ApiError";

  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fields: ApiErrorBody["fields"] = {},
  ) {
    super(message);
  }
}

type Method = "get" | "post" | "put" | "patch" | "delete";

/** Caminhos do esquema que declaram o método `M`. */
type PathsWith<Paths, M extends Method> = {
  [P in keyof Paths]: [Paths[P]] extends [never]
    ? never
    : Paths[P] extends Record<M, object>
      ? P
      : never;
}[keyof Paths] &
  string;

type Operation<Paths, P, M> = P extends keyof Paths
  ? M extends keyof Paths[P]
    ? Paths[P][M]
    : never
  : never;

type JsonContent<T> = T extends { content: { "application/json": infer Body } } ? Body : undefined;

type ResponseBody<Op> = Op extends { responses: infer R }
  ? JsonContent<R[Extract<keyof R, 200 | 201 | 202 | 204>]>
  : never;

type RequestBody<Op> = Op extends { requestBody?: infer B } ? JsonContent<NonNullable<B>> : never;

type Parameter<Op, Kind extends "path" | "query"> = Op extends { parameters: infer P }
  ? Kind extends keyof P
    ? P[Kind]
    : never
  : never;

/** Parâmetros e corpo de uma chamada, derivados da operação do esquema. */
export interface RequestOptions<Op> {
  path?: Parameter<Op, "path">;
  query?: Parameter<Op, "query">;
  body?: RequestBody<Op> | FormData;
  signal?: AbortSignal;
}

type Caller<Paths, M extends Method> = <P extends PathsWith<Paths, M>>(
  path: P,
  options?: RequestOptions<Operation<Paths, P, M>>,
) => Promise<ResponseBody<Operation<Paths, P, M>>>;

/** Dependências do cliente; os testes substituem o `fetch`. */
export interface ClientOptions {
  fetch?: typeof fetch;
  onUnauthorized?: () => void;
}

const NETWORK_MESSAGE = "Não foi possível falar com o servidor. Verifique a sua conexão.";
const UNEXPECTED_MESSAGE = "Algo deu errado. Tente novamente em instantes.";

function buildUrl(template: string, path: unknown, query: unknown): string {
  const values = (path ?? {}) as Record<string, unknown>;
  const url = template.replace(/\{(\w+)\}/g, (_, name: string) => {
    const value = values[name];
    if (typeof value !== "string" && typeof value !== "number") {
      throw new Error(`Parâmetro de caminho ausente: ${name}`);
    }
    return encodeURIComponent(value);
  });
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries((query ?? {}) as Record<string, unknown>)) {
    for (const item of Array.isArray(value) ? value : [value]) {
      if (item !== undefined && item !== null) search.append(key, String(item));
    }
  }
  return search.size > 0 ? `${url}?${search.toString()}` : url;
}

/** Se o corpo está no envelope de erro da API. */
export function isErrorBody(body: unknown): body is ApiErrorBody {
  return (
    typeof body === "object" &&
    body !== null &&
    "code" in body &&
    "detail" in body &&
    "fields" in body
  );
}

async function toApiError(response: Response): Promise<ApiError> {
  const body: unknown = await response.json().catch(() => null);
  return isErrorBody(body)
    ? new ApiError(response.status, body.code, body.detail, body.fields)
    : new ApiError(response.status, "unexpected_error", UNEXPECTED_MESSAGE);
}

/**
 * Cria o cliente HTTP da API: sessão por cookie, CSRF em toda escrita e aviso
 * quando a sessão acaba (401).
 */
export function createApiClient<Paths extends object>(options: ClientOptions = {}) {
  async function request(
    method: Method,
    template: string,
    init: RequestOptions<unknown> = {},
  ): Promise<unknown> {
    const { path, query, body, signal } = init as Record<string, unknown>;
    const url = buildUrl(template, path, query);
    const headers = new Headers({ Accept: "application/json" });
    const token = method === "get" ? undefined : getCsrfToken();
    if (token) headers.set("X-CSRFToken", token);

    let payload: BodyInit | undefined;
    if (body instanceof FormData) {
      payload = body;
    } else if (body !== undefined) {
      headers.set("Content-Type", "application/json");
      payload = JSON.stringify(body);
    }

    let response: Response;
    try {
      response = await (options.fetch ?? fetch)(url, {
        method: method.toUpperCase(),
        headers,
        credentials: "same-origin",
        body: payload ?? null,
        signal: (signal as AbortSignal | undefined) ?? null,
      });
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") throw error;
      throw new ApiError(0, "network_error", NETWORK_MESSAGE);
    }

    if (!response.ok) {
      if (response.status === 401) options.onUnauthorized?.();
      throw await toApiError(response);
    }
    if (response.status === 204) return undefined;
    return response.json().catch(() => {
      throw new ApiError(response.status, "unexpected_error", UNEXPECTED_MESSAGE);
    });
  }

  const caller = <M extends Method>(method: M) =>
    ((path: string, init?: RequestOptions<unknown>) => request(method, path, init)) as Caller<
      Paths,
      M
    >;

  return {
    get: caller("get"),
    post: caller("post"),
    put: caller("put"),
    patch: caller("patch"),
    delete: caller("delete"),
  };
}
