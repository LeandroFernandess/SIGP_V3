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

/** Só o dono recebe esta seção no catálogo (RF24), depois das outras. */
export const FINANCES = {
  key: "finances",
  label: "Finanças",
  description: "Contas, cartões e extrato do seu banco.",
  icon: "landmark",
  path: "/financas",
  available: true,
};

/** O catálogo como o dono das Finanças o recebe. */
export function ownerSectionList(enabled: readonly string[] = ["finances"]) {
  return {
    onboarding_completed: true,
    sections: [...CATALOG, FINANCES].map((section) => ({
      ...section,
      enabled: enabled.includes(section.key),
    })),
  };
}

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

export const BOOKMARK_OPTIONS = {
  categories: [
    { value: "shopping", label: "Compras" },
    { value: "studies", label: "Estudos" },
    { value: "work", label: "Trabalho" },
    { value: "other", label: "Outros" },
  ],
};

/** Um link como `GET /api/v1/bookmarks/` o devolve. */
export function bookmark(id: number, title: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    title,
    url: `https://example.com/${id}`,
    category: "other",
    category_label: "Outros",
    description: "",
    created_at: CREATED,
    updated_at: CREATED,
    ...extra,
  };
}

export const WISHLIST_OPTIONS = {
  priorities: [
    { value: 1, label: "Alta" },
    { value: 2, label: "Média" },
    { value: 3, label: "Baixa" },
  ],
  orderings: [
    { value: "priority", label: "Prioridade" },
    { value: "price", label: "Menor preço" },
    { value: "-price", label: "Maior preço" },
  ],
};

/** Um desejo como `GET /api/v1/wishlist/` o devolve. */
export function wish(id: number, title: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    title,
    description: "",
    link: "",
    estimated_price: null as string | null,
    priority: 2,
    priority_label: "Média",
    created_at: CREATED,
    updated_at: CREATED,
    ...extra,
  };
}

const card = { id: 3, name: "Cartão Principal", account_type: "CREDIT", number_last4: "1111" };

/** Uma conta como a API de Finanças a devolve. */
export function account(id: number, name: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    account_type: "BANK",
    account_type_label: "Conta bancária",
    subtype: "CHECKING_ACCOUNT",
    subtype_label: "Conta corrente",
    name,
    number_last4: "0001",
    balance: "1520.35",
    currency: "BRL",
    credit_brand: "",
    credit_level: "",
    credit_limit: null as string | null,
    used_credit_limit: null as string | null,
    available_credit_limit: null as string | null,
    minimum_payment: null as string | null,
    balance_due_date: null as string | null,
    is_active: true,
    inactive_note: "",
    open_bill_estimate: null as string | null,
    open_bill_note: "",
    card_finals: [] as string[],
    ...extra,
  };
}

/** Um cartão de crédito com limite, saldo devedor e fatura aberta estimada. */
export function creditCard(id: number, name: string, extra: Record<string, unknown> = {}) {
  return account(id, name, {
    account_type: "CREDIT",
    account_type_label: "Cartão de crédito",
    subtype: "CREDIT_CARD",
    subtype_label: "Cartão de crédito",
    number_last4: "1111",
    balance: "2815.40",
    credit_brand: "VISA",
    credit_level: "PLATINUM",
    credit_limit: "8000.00",
    used_credit_limit: "2815.40",
    available_credit_limit: "5184.60",
    minimum_payment: "187.31",
    balance_due_date: "2027-01-10",
    open_bill_estimate: "1234.56",
    open_bill_note: "Estimativa: soma dos lançamentos pendentes. O app do banco é a fonte oficial.",
    card_finals: ["1111", "2222"],
    ...extra,
  });
}

export const SYNCED = {
  status: "OK" as string | null,
  status_label: "Concluída" as string | null,
  last_attempt_at: "2026-12-24T09:30:00-03:00" as string | null,
  last_success_at: "2026-12-24T09:30:00-03:00" as string | null,
  error_code: "",
  error_message: "",
  accounts_count: 3,
  transactions_count: 42,
  bills_count: 3,
};

export const NEVER_SYNCED = {
  ...SYNCED,
  status: null,
  status_label: null,
  last_attempt_at: null,
  last_success_at: null,
  accounts_count: 0,
  transactions_count: 0,
  bills_count: 0,
};

/** `GET /api/v1/finances/summary/` com uma conta, um cartão ativo e um inativo. */
export const FINANCES_SUMMARY = {
  sync: SYNCED,
  bank_balance_total: "1520.35",
  bank_accounts: [account(1, "Conta do banco")],
  cards: [
    creditCard(3, "Cartão Principal"),
    creditCard(4, "Cartão Reserva", {
      number_last4: "9999",
      balance: "0.00",
      credit_limit: "0.01",
      used_credit_limit: "0.00",
      available_credit_limit: "0.01",
      minimum_payment: null,
      balance_due_date: null,
      open_bill_estimate: "0.00",
      card_finals: [],
      is_active: false,
      inactive_note: "Cartão sem transações e com limite mínimo — pode estar inativo.",
    }),
  ],
  upcoming_due: [
    {
      kind: "bill",
      account_id: 3,
      account_name: "Cartão Principal",
      number_last4: "1111",
      due_date: "2027-01-10",
      amount: "1248.73",
      bill_id: 7,
    },
  ],
};

export const EMPTY_SUMMARY = {
  sync: NEVER_SYNCED,
  bank_balance_total: "0.00",
  bank_accounts: [],
  cards: [],
  upcoming_due: [],
};

/** Um lançamento do extrato; o padrão é uma compra no cartão. */
export function transaction(id: number, description: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    date: "2026-12-20",
    description,
    amount: "129.90",
    transaction_type: "DEBIT",
    transaction_type_label: "Débito",
    status: "POSTED",
    status_label: "Lançado",
    category: "Compras",
    payment_method: "",
    installment_number: null as number | null,
    total_installments: null as number | null,
    purchase_date: null as string | null,
    card_last4: "1111" as string | null,
    bill_forecast_date: null as string | null,
    has_bill: false,
    account: card,
    ...extra,
  };
}

/** Uma fatura fechada; o total não é a soma dos lançamentos (RF24.7). */
export function bill(id: number, extra: Record<string, unknown> = {}) {
  return {
    id,
    account: card,
    due_date: "2026-12-10",
    closing_date: "2026-12-03" as string | null,
    total_amount: "1248.73",
    minimum_payment: "187.31" as string | null,
    allows_installments: true,
    payments: [] as Record<string, unknown>[],
    finance_charges: [] as Record<string, unknown>[],
    transactions_count: 2,
    ...extra,
  };
}

/** Um agrupamento provável de compra parcelada. */
export function installmentGroup(id: number, description: string) {
  const parcel = (number: number, date: string, status: string, forecast: boolean) => ({
    number,
    date,
    amount: "129.90",
    status,
    status_label: status === "POSTED" ? "Lançado" : "Pendente",
    is_forecast: forecast,
  });
  return {
    id,
    description,
    account: card,
    card_last4: "2222",
    total_installments: 10,
    amount: "129.90",
    purchase_date: "2026-10-05",
    found: 3,
    paid: 2,
    remaining: 8,
    next_dates: ["2027-01-05"],
    installments: [
      parcel(1, "2026-11-05", "POSTED", false),
      parcel(2, "2026-12-05", "POSTED", false),
      parcel(3, "2027-01-05", "PENDING", true),
    ],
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
    "GET /api/v1/bookmarks/": json(200, page([])),
    "GET /api/v1/bookmarks/options/": json(200, BOOKMARK_OPTIONS),
    "GET /api/v1/wishlist/": json(200, page([])),
    "GET /api/v1/wishlist/summary/": json(200, { total: "0.00", count: 0, priced: 0 }),
    "GET /api/v1/wishlist/options/": json(200, WISHLIST_OPTIONS),
    "GET /api/v1/finances/summary/": json(200, EMPTY_SUMMARY),
    "GET /api/v1/finances/transactions/": json(200, page([])),
    "GET /api/v1/finances/installments/": json(200, page([])),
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
