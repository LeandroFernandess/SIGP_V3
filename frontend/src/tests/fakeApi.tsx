/* API falsa e o app montado numa rota, para os testes de tela. */
import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { vi } from "vitest";

import { AppRoot } from "../app/AppRoot";
import { createQueryClient } from "../app/queryClient";
import { ToastProvider } from "../components/Toast";
import { SessionProvider } from "../features/auth/SessionProvider";

export const USER = {
  code: "SIGP07",
  full_name: "Ana Beatriz",
  email: "ana@example.com",
  onboarding_completed: true,
  theme: "light",
  avatar_url: null as string | null,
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

export const profile = {
  code: USER.code,
  full_name: USER.full_name,
  email: USER.email,
  theme: "light",
  avatar_url: null as string | null,
};

/** Uma página da listagem, como o DRF a devolve. */
export const page = <Row,>(results: readonly Row[], count = results.length) => ({
  count,
  next: null,
  previous: null,
  results,
});

const CREATED = "2026-12-20T12:00:00-03:00";

export const TODO_OPTIONS = {
  statuses: [
    { value: "all", label: "Todas" },
    { value: "pending", label: "Pendentes" },
    { value: "completed", label: "Concluídas" },
  ],
  categories: [
    { value: "personal", label: "Pessoal" },
    { value: "work", label: "Trabalho" },
    { value: "other", label: "Outros" },
  ],
  priorities: [
    { value: "high", label: "Alta" },
    { value: "medium", label: "Média" },
    { value: "low", label: "Baixa" },
  ],
};

/** Uma tarefa como `GET /api/v1/todos/` a devolve. */
export function todo(id: number, title: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    title,
    description: "",
    category: "other",
    category_label: "Outros",
    priority: "medium",
    priority_label: "Média",
    is_completed: false,
    completed_at: null as string | null,
    created_at: CREATED,
    updated_at: CREATED,
    ...extra,
  };
}

export const SHOPPING_OPTIONS = {
  categories: [
    { value: "food", label: "Alimentos" },
    { value: "drinks", label: "Bebidas" },
    { value: "other", label: "Outros" },
  ],
};

/** Um item como `GET /api/v1/shopping/` o devolve. */
export function item(id: number, name: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    name,
    quantity: 1,
    category: "food",
    category_label: "Alimentos",
    is_purchased: false,
    created_at: CREATED,
    updated_at: CREATED,
    ...extra,
  };
}

export interface Call {
  method: string;
  path: string;
  body: unknown;
  headers: Headers;
}

type Handler = (call: Call) => Response | Promise<Response>;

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
    "GET /api/v1/dashboard/": json(200, { cards: [] }),
    "GET /api/v1/todos/": json(200, page([])),
    "GET /api/v1/todos/counters/": json(200, { total: 0, pending: 0, completed: 0 }),
    "GET /api/v1/todos/options/": json(200, TODO_OPTIONS),
    "GET /api/v1/shopping/": json(200, page([])),
    "GET /api/v1/shopping/counters/": json(200, { total: 0, pending: 0, purchased: 0 }),
    "GET /api/v1/shopping/options/": json(200, SHOPPING_OPTIONS),
    ...routes,
  };
  vi.stubGlobal("fetch", (url: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    const call: Call = {
      method,
      path: url,
      body: typeof init.body === "string" ? JSON.parse(init.body) : (init.body ?? undefined),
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

/** O endereço na barra do navegador. */
export const address = () => `${window.location.pathname}${window.location.search}`;

/** O app como no navegador, aberto em `path`. */
export function renderAt(path: string) {
  window.history.replaceState(null, "", path);
  const queryClient = createQueryClient();
  queryClient.setDefaultOptions({ queries: { retry: false } });
  const view = render(
    <QueryClientProvider client={queryClient}>
      <SessionProvider>
        <ToastProvider>
          <AppRoot />
        </ToastProvider>
      </SessionProvider>
    </QueryClientProvider>,
  );
  return { ...view, queryClient };
}

export const heading = (name: string | RegExp) => screen.findByRole("heading", { level: 1, name });
