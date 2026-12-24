/* API falsa e o app montado numa rota, para os testes de tela. */
import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { vi } from "vitest";

import { AppRoutes } from "../app/AppRoutes";
import { createQueryClient } from "../app/queryClient";
import { UnauthorizedRedirect } from "../app/UnauthorizedRedirect";
import { ToastProvider } from "../components/Toast";
import { SessionProvider } from "../features/auth/SessionProvider";

export const USER = {
  code: "SIGP07",
  full_name: "Ana Beatriz",
  email: "ana@example.com",
  onboarding_completed: true,
};

export const anonymous = {
  user: null,
  consent_required: false,
  has_password: false,
  reauth_recent: false,
  show_code: false,
  build_version: "teste",
};
export const signedIn = { ...anonymous, user: USER, has_password: true };
/** Conta que ainda não passou pela escolha de seções. */
export const pending = { ...signedIn, user: { ...USER, onboarding_completed: false } };

/** O catálogo do backend (`sections/registry.py`), na mesma ordem. */
export const CATALOG = (
  [
    ["shopping", "Compras", "cart", "/compras"],
    ["todos", "Lista de tarefas", "list-checks", "/tarefas"],
    ["income", "Renda mensal", "wallet", "/renda"],
    ["health", "Exames médicos e controles", "stethoscope", "/exames"],
    ["documents", "Documentos", "folder", "/documentos"],
    ["bookmarks", "Links úteis", "link", "/links"],
    ["studies", "Estudos", "book-open", "/estudos"],
    ["ai", "IA", "sparkles", "/ia"],
    ["vault", "Senhas", "lock", "/senhas"],
    ["wishlist", "Lista de desejos", "heart", "/desejos"],
    ["reminders", "Lembretes", "bell", "/lembretes"],
  ] as const
).map(([key, label, icon, path]) => ({
  key,
  label,
  description: `Sobre ${label}.`,
  icon,
  path,
  available: true,
}));

export const ALL_KEYS = CATALOG.map((section) => section.key);

/** Resposta de `/api/v1/sections/` com as seções `enabled` ativas. */
export function sectionList(enabled: readonly string[] = [], onboardingCompleted = true) {
  return {
    onboarding_completed: onboardingCompleted,
    sections: CATALOG.map((section) => ({ ...section, enabled: enabled.includes(section.key) })),
  };
}

export const profile = { code: USER.code, full_name: USER.full_name, email: USER.email };

export interface Call {
  method: string;
  path: string;
  body: unknown;
  headers: Headers;
}

type Handler = (call: Call) => Response;

export const json = (status: number, body: unknown) => () =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });

export const noContent = () => new Response(null, { status: 204 });

export const refusal = (
  status: number,
  code: string,
  detail: string,
  fields: Record<string, string[]> = {},
) => json(status, { code, detail, fields });

const SESSION = "GET /api/v1/auth/session/";

/**
 * Troca o `fetch` por respostas fixas, indexadas por "MÉTODO /caminho".
 * A sessão começa anônima; chamada não prevista derruba o teste.
 */
export function fakeApi(routes: Record<string, Handler> = {}) {
  const calls: Call[] = [];
  const handlers: Record<string, Handler> = {
    [SESSION]: json(200, anonymous),
    "GET /api/v1/sections/": json(200, sectionList()),
    "GET /api/v1/me/": json(200, profile),
    ...routes,
  };
  vi.stubGlobal("fetch", (url: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    const call: Call = {
      method,
      path: url,
      body: typeof init.body === "string" ? JSON.parse(init.body) : undefined,
      headers: new Headers(init.headers),
    };
    calls.push(call);
    const handler = handlers[`${method} ${url}`];
    if (!handler) return Promise.reject(new Error(`sem resposta para ${method} ${url}`));
    return Promise.resolve(handler(call));
  });
  return {
    calls,
    /** Troca a resposta de uma rota no meio do teste. */
    on(route: string, handler: Handler) {
      handlers[route] = handler;
    },
    last(method: string, path: string): Call | undefined {
      return calls.findLast((call) => call.method === method && call.path === path);
    },
  };
}

function Address() {
  const { pathname, search } = useLocation();
  return <output data-testid="address">{`${pathname}${search}`}</output>;
}

export const address = () => screen.getByTestId("address").textContent;

export function renderAt(path: string) {
  const queryClient = createQueryClient();
  queryClient.setDefaultOptions({ queries: { retry: false } });
  const view = render(
    <QueryClientProvider client={queryClient}>
      <SessionProvider>
        <ToastProvider>
          <MemoryRouter initialEntries={[path]}>
            <UnauthorizedRedirect />
            <AppRoutes />
            <Address />
          </MemoryRouter>
        </ToastProvider>
      </SessionProvider>
    </QueryClientProvider>,
  );
  return { ...view, queryClient };
}

export const heading = (name: string | RegExp) => screen.findByRole("heading", { level: 1, name });
