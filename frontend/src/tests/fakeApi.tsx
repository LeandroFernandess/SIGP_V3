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

export const DOCUMENT_OPTIONS = {
  categories: [
    { value: "personal", label: "Pessoal" },
    { value: "professional", label: "Profissional" },
    { value: "government", label: "Governo" },
    { value: "property", label: "Imóvel" },
    { value: "vehicle", label: "Veículo" },
    { value: "financial", label: "Financeiro" },
    { value: "health", label: "Saúde" },
    { value: "education", label: "Educação" },
    { value: "other", label: "Outros" },
  ],
};

/** Um documento como `GET /api/v1/documents/` o devolve; o padrão é um PDF. */
export function storedDocument(id: number, name: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    name,
    category: "other",
    category_label: "Outros",
    description: "",
    original_filename: `${name}.pdf`,
    content_type: "application/pdf",
    size_bytes: 2048,
    file_kind: "pdf",
    file_kind_label: "PDF",
    created_at: CREATED,
    updated_at: CREATED,
    ...extra,
  };
}

export const REMINDER_OPTIONS = {
  categories: [
    { value: "home", label: "Casa" },
    { value: "documents", label: "Documentos" },
    { value: "personal", label: "Pessoal" },
    { value: "health", label: "Saúde" },
    { value: "vehicle", label: "Veículo" },
    { value: "other", label: "Outros" },
  ],
  units: [
    { value: "days", label: "Dias" },
    { value: "weeks", label: "Semanas" },
    { value: "months", label: "Meses" },
    { value: "years", label: "Anos" },
  ],
  statuses: [
    { value: "overdue", label: "Vencido" },
    { value: "upcoming", label: "Próximo" },
    { value: "on_time", label: "Em dia" },
    { value: "done", label: "Feito" },
  ],
};

/** Um lembrete como `GET /api/v1/reminders/` o devolve. */
export function reminder(id: number, title: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    title,
    category: "other",
    category_label: "Outros",
    repeat: true,
    interval_value: 1,
    interval_unit: "months",
    interval_unit_label: "Meses",
    interval_label: "a cada 1 mês",
    last_done_on: "2026-01-31",
    done_on: null,
    notes: "",
    next_due_on: "2026-02-28",
    status: "overdue",
    status_label: "Vencido",
    created_at: CREATED,
    updated_at: CREATED,
    ...extra,
  };
}

/** Sem salário cadastrado: os dois campos nulos, como a API devolve (RF09). */
export const EMPTY_SALARY = {
  amount: null as string | null,
  updated_at: null as string | null,
};

/** Um salário como `GET /api/v1/income/salary/` o devolve. */
export function salary(amount: string, updatedAt = CREATED) {
  return { amount, updated_at: updatedAt };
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
  investments_count: 3,
  loans_count: 2,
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
  investments_count: 0,
  loans_count: 0,
};

const slice = (value: string, label: string, balance: string, share_pct: string | null) => ({
  value,
  label,
  balance,
  share_pct,
});

/** As duas posições ativas do CA-24.18: um CDB e um fundo. */
export const INVESTMENT_TOTALS = {
  amount_original: "2500.00",
  amount_gross: "2622.80",
  income_tax: "25.13",
  financial_tax: "0.00",
  estimated_tax: "25.13",
  balance: "2597.67",
  gross_profit: "122.80",
  gross_profit_pct: "4.91" as string | null,
  net_profit: "97.67",
  net_profit_pct: "3.91" as string | null,
  active_count: 2,
  withdrawn_count: 1,
  pending_count: 0,
  by_type: [
    slice("FIXED_INCOME", "Renda fixa", "2079.67", "80.06"),
    slice("MUTUAL_FUND", "Fundo de investimento", "518.00", "19.94"),
  ],
  by_indexer: [slice("CDI", "CDI", "2079.67", "80.06"), slice("IPCA", "IPCA", "518.00", "19.94")],
  upcoming_maturities: [
    { id: 1, name: "CDB DI", due_date: "2030-06-10", balance: "2079.67", days_left: 1263 },
  ],
};

export const NO_INVESTMENTS = {
  ...INVESTMENT_TOTALS,
  amount_original: "0.00",
  amount_gross: "0.00",
  income_tax: "0.00",
  estimated_tax: "0.00",
  balance: "0.00",
  gross_profit: "0.00",
  gross_profit_pct: null,
  net_profit: "0.00",
  net_profit_pct: null,
  active_count: 0,
  withdrawn_count: 0,
  by_type: [],
  by_indexer: [],
  upcoming_maturities: [],
};

export const LOAN_TOTALS = {
  contract_amount: "10000.00",
  outstanding_balance: "4250.40" as string | null,
  count: 2,
  without_balance_count: 0,
};

export const NO_LOANS = {
  contract_amount: "0.00",
  outstanding_balance: "0.00" as string | null,
  count: 0,
  without_balance_count: 0,
};

export const NET_WORTH = {
  total: "-2947.78",
  bank_balance: "1520.35",
  investments_balance: "2597.67",
  card_debt: "2815.40",
  loan_debt: "4250.40",
  note: "Estimativa do SIGP. O app do banco é a fonte oficial.",
};

/** Uma posição de `GET /api/v1/finances/investments/`; o padrão é o CDB do CA-24.18. */
export function investment(id: number, extra: Record<string, unknown> = {}) {
  return {
    id,
    name: "CDB DI",
    investment_type: "FIXED_INCOME",
    type_label: "Renda fixa",
    subtype: "CDB",
    subtype_label: "CDB",
    status: "ACTIVE",
    status_label: "Ativa",
    is_active: true,
    currency: "BRL",
    issuer: "Banco Exemplo",
    amount_original: "2000.00" as string | null,
    amount_gross: "2102.80" as string | null,
    income_tax: "23.13" as string | null,
    financial_tax: "0.00" as string | null,
    balance: "2079.67",
    amount_withdrawal: "2079.67" as string | null,
    gross_profit: "102.80" as string | null,
    gross_profit_pct: "5.14" as string | null,
    net_profit: "79.67" as string | null,
    net_profit_pct: "3.98" as string | null,
    quantity: "200000.00000000" as string | null,
    unit_value: "0.01051400" as string | null,
    rate_type: "CDI",
    rate_type_label: "CDI",
    rate_text: "103% do CDI",
    rate_periodicity_label: "Diária",
    reference_date: "2026-12-23" as string | null,
    issue_date: null as string | null,
    purchase_date: "2025-06-10" as string | null,
    due_date: "2030-06-10" as string | null,
    grace_period_date: null as string | null,
    ...extra,
  };
}

/** Um contrato de `GET /api/v1/finances/loans/`. */
export function loan(id: number, extra: Record<string, unknown> = {}) {
  return {
    id,
    product_name: "Crédito pessoal",
    loan_type: "CREDITO_PESSOAL_SEM_CONSIGNACAO",
    loan_type_label: "Crédito pessoal sem consignação",
    kind: "LOAN",
    kind_label: "Empréstimo",
    currency: "BRL",
    contract_amount: "6000.00" as string | null,
    outstanding_balance: "4250.40" as string | null,
    total_remaining_amount: null as string | null,
    next_installment_amount: null as string | null,
    cet_percent: "28.40" as string | null,
    rate_text: "25,17% ao ano · pré-fixada",
    installment_periodicity_label: "Mensal",
    contract_date: "2026-04-05" as string | null,
    due_date: "2028-04-05" as string | null,
    first_installment_due_date: "2026-05-05" as string | null,
    settlement_date: null as string | null,
    total_installments: 24 as number | null,
    paid_installments: 8 as number | null,
    past_due_installments: 0 as number | null,
    remaining_installments: 16 as number | null,
    ...extra,
  };
}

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
  net_worth: NET_WORTH,
  investments: INVESTMENT_TOTALS,
  loans: LOAN_TOTALS,
};

export const EMPTY_SUMMARY = {
  sync: NEVER_SYNCED,
  bank_balance_total: "0.00",
  bank_accounts: [],
  cards: [],
  upcoming_due: [],
  net_worth: {
    ...NET_WORTH,
    total: "0.00",
    bank_balance: "0.00",
    investments_balance: "0.00",
    card_debt: "0.00",
    loan_debt: "0.00",
  },
  investments: NO_INVESTMENTS,
  loans: NO_LOANS,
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

/** Um resultado como o exame o devolve. */
export function examResult(id: number, marker: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    marker_id: id,
    marker,
    value: "92.0000",
    unit: "mg/dL",
    reference_min: "70.0000" as string | null,
    reference_max: "99.0000" as string | null,
    notes: "",
    status: "in_range",
    status_label: "Dentro",
    ...extra,
  };
}

/** Um exame como `GET /api/v1/health/exams/` o devolve. */
export function healthExam(id: number, name: string, extra: Record<string, unknown> = {}) {
  const results = (extra.results as readonly { status: string }[] | undefined) ?? [];
  return {
    id,
    collected_on: "2026-03-10",
    name,
    specialty: "",
    lab: "",
    doctor: "",
    notes: "",
    original_filename: `${name}.pdf`,
    content_type: "application/pdf",
    size_bytes: 2048,
    results,
    results_count: results.length,
    out_of_range_count: results.filter((item) => ["low", "high"].includes(item.status)).length,
    created_at: CREATED,
    updated_at: CREATED,
    ...extra,
  };
}

/** O item `index` de uma lista que o teste sabe que o tem. */
export function nth<Item>(items: readonly Item[], index: number): Item {
  const item = items[index];
  if (item === undefined) throw new Error(`a lista não tem o item ${index}`);
  return item;
}

/** `GET /api/v1/health/options/` sem exames. */
export const HEALTH_OPTIONS = {
  specialties: [] as { value: string; label: string }[],
  exams: [] as { id: number; name: string; collected_on: string }[],
  years: [] as number[],
};

/** Um ponto do histórico; o `id` vale para o resultado e para o exame. */
export function historyPoint(
  id: number,
  collectedOn: string,
  value: string,
  extra: Record<string, unknown> = {},
) {
  return {
    result_id: id,
    exam_id: id,
    exam_name: `Exame ${id}`,
    collected_on: collectedOn,
    value,
    reference_min: "70.0000" as string | null,
    reference_max: "99.0000" as string | null,
    status: "in_range" as const,
    status_label: "Dentro",
    ...extra,
  };
}

/** `GET /api/v1/ai/status/` com tudo desligado, o padrão dos testes. */
export const AI_OFF = {
  ai_enabled: false,
  health_ai_enabled: false,
  ai_consented: false,
  health_ai_consented: false,
  reasoning_effort: "medium",
  reasoning_efforts: [
    { value: "medium", label: "Média" },
    { value: "high", label: "Alta" },
  ],
};

/** Uma linha sugerida pela leitura de um laudo. */
export function suggestion(marker: string, value: string, extra: Record<string, unknown> = {}) {
  return {
    marker,
    value,
    unit: "mg/dL",
    reference_min: "70" as string | null,
    reference_max: "99" as string | null,
    page: 1 as number | null,
    needs_review: false,
    review_reasons: [] as string[],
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
    "GET /api/v1/documents/": json(200, page([])),
    "GET /api/v1/documents/options/": json(200, DOCUMENT_OPTIONS),
    "GET /api/v1/health/exams/": json(200, page([])),
    "GET /api/v1/health/options/": json(200, HEALTH_OPTIONS),
    "GET /api/v1/health/markers/": json(200, page([])),
    "GET /api/v1/bookmarks/": json(200, page([])),
    "GET /api/v1/bookmarks/options/": json(200, BOOKMARK_OPTIONS),
    "GET /api/v1/wishlist/": json(200, page([])),
    "GET /api/v1/wishlist/summary/": json(200, { total: "0.00", count: 0, priced: 0 }),
    "GET /api/v1/wishlist/options/": json(200, WISHLIST_OPTIONS),
    "GET /api/v1/income/salary/": json(200, EMPTY_SALARY),
    "GET /api/v1/reminders/": json(200, page([])),
    "GET /api/v1/reminders/options/": json(200, REMINDER_OPTIONS),
    "GET /api/v1/finances/summary/": json(200, EMPTY_SUMMARY),
    "GET /api/v1/finances/transactions/": json(200, page([])),
    "GET /api/v1/finances/installments/": json(200, page([])),
    "GET /api/v1/ai/status/": json(200, AI_OFF),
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
