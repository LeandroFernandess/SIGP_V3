/*
 * Tela Finanças (RF24): as seis guias, o botão Atualizar, os estados de erro e
 * como os valores aparecem. CA-24.1, 24.2, 24.3, 24.6, 24.8 a 24.12 e 24.18 a
 * 24.22 na tela.
 */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { createQueryClient } from "../app/queryClient";
import { ApiError } from "../lib/api";
import {
  bill,
  EMPTY_SUMMARY,
  fakeApi,
  FINANCES_SUMMARY,
  heading,
  installmentGroup,
  investment,
  INVESTMENT_TOTALS,
  json,
  loan,
  LOAN_TOTALS,
  NET_WORTH,
  NO_INVESTMENTS,
  NO_LOANS,
  ownerSectionList,
  page,
  refusal,
  renderAt,
  sectionList,
  signedIn,
  SYNCED,
  transaction,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const SUMMARY = "GET /api/v1/finances/summary/";
const LIST = "GET /api/v1/finances/transactions/";
const BILLS = "GET /api/v1/finances/bills/?account=3";
const NO_BILLS = "GET /api/v1/finances/bills/?account=4";
const INSTALLMENTS = "GET /api/v1/finances/installments/";
const INVESTMENTS = "GET /api/v1/finances/investments/";
const LOANS = "GET /api/v1/finances/loans/";
const SYNC = "POST /api/v1/finances/sync/";
const SYNC_PATH = "/api/v1/finances/sync/";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const checking = { id: 1, name: "Conta do banco", account_type: "BANK", number_last4: "0001" };
const purchase = transaction(1, "Mercado do Bairro", { amount: "89.90" });
const payment = transaction(2, "Pagamento recebido", {
  amount: "-900.00",
  transaction_type: "CREDIT",
});
const salary = transaction(3, "Crédito de salário", {
  amount: "4200.00",
  transaction_type: "CREDIT",
  card_last4: null,
  account: checking,
});
const pix = transaction(4, "PIX enviado", {
  amount: "-35.00",
  card_last4: null,
  account: checking,
});
const forecast = transaction(5, "Loja de Eletrônicos", {
  status: "PENDING",
  status_label: "Pendente",
  installment_number: 4,
  total_installments: 10,
});

function start(routes: Parameters<typeof fakeApi>[0] = {}) {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, ownerSectionList()),
    [SUMMARY]: json(200, FINANCES_SUMMARY),
    [LIST]: json(200, page([purchase, payment, salary, pix, forecast])),
    [BILLS]: json(200, page([bill(7)])),
    [NO_BILLS]: json(200, page([])),
    [INSTALLMENTS]: json(200, page([installmentGroup(11, "Loja de Eletrônicos")])),
    [INVESTMENTS]: json(
      200,
      page([
        investment(1),
        investment(2, {
          name: "CDB resgatado",
          status: "TOTAL_WITHDRAWAL",
          status_label: "Resgatada",
          is_active: false,
          balance: "0.00",
          amount_original: "0.00",
          gross_profit_pct: null,
          net_profit_pct: null,
          due_date: null,
          rate_text: "",
        }),
      ]),
    ),
    [LOANS]: json(
      200,
      page([
        loan(1, {
          product_name: "Cheque especial",
          loan_type_label: "Cheque especial",
          contract_amount: "4000.00",
          outstanding_balance: "0.00",
          cet_percent: null,
          total_installments: 0,
          paid_installments: 0,
          remaining_installments: 0,
        }),
        loan(2, {
          product_name: "Financiamento",
          outstanding_balance: null,
          past_due_installments: 1,
          next_installment_amount: "350.10",
        }),
      ]),
    ),
    ...routes,
  });
  const view = renderAt("/financas");
  return { api, ...view };
}

const tab = (name: string) => screen.findByRole("tab", { name });
const open = async (name: string) => userEvent.click(await tab(name));
const panel = (name: string) => screen.getByRole("tabpanel", { name });
const region = async (name: string | RegExp) => screen.findByRole("region", { name });
/** O valor ao lado de um rótulo, dentro de um bloco. */
const figure = (scope: HTMLElement, label: string) =>
  within(scope).getByText(label, { selector: "dt" }).nextElementSibling;
/** O botão do topo; no estado vazio há outro igual mais abaixo. */
const refresh = () =>
  screen.findAllByRole("button", { name: "Atualizar" }).then(([first]) => first as HTMLElement);
const calls = (api: ReturnType<typeof fakeApi>, path: string) =>
  api.calls.filter((call) => call.path === path).length;

describe("acesso (CA-24.1)", () => {
  it("quem não é o dono vê 404, sem o item na barra e sem chamar a API", async () => {
    const { api } = start({ [SECTIONS]: json(200, sectionList(["todos"])) });

    expect(await heading("Página não encontrada")).toBeDefined();
    expect(screen.queryByRole("link", { name: "Finanças" })).toBeNull();
    expect(screen.getByRole("tab", { name: /Página não encontrada/ })).toBeDefined();
    expect(api.calls.filter((call) => call.path.startsWith("/api/v1/finances/"))).toEqual([]);
  });
});

describe("guias (CA-24.2)", () => {
  it("abre em Visão geral, com título e as seis guias ligadas aos painéis", async () => {
    start();

    await heading("Finanças");
    const list = await screen.findByRole("tablist", { name: "Visões de Finanças" });
    const tabs = within(list).getAllByRole("tab");
    expect(tabs.map((item) => item.textContent)).toEqual([
      "Visão geral",
      "Extrato",
      "Cartões",
      "Parcelamentos",
      "Investimentos",
      "Empréstimos",
    ]);
    expect(tabs[0]?.getAttribute("aria-selected")).toBe("true");
    expect(panel("Visão geral").id).toBe(tabs[0]?.getAttribute("aria-controls"));
    expect(document.title).toBe("Finanças — SIGP");
  });

  it("troca de guia pelas setas, Home e End, com um só ponto de tabulação", async () => {
    start();
    const first = await tab("Visão geral");
    const chosen = () => document.activeElement?.textContent;

    first.focus();
    await userEvent.keyboard("{ArrowRight}");
    expect(chosen()).toBe("Extrato");
    expect((await tab("Extrato")).getAttribute("aria-selected")).toBe("true");
    expect(first.getAttribute("tabindex")).toBe("-1");
    await userEvent.keyboard("{End}");
    expect(chosen()).toBe("Empréstimos");
    await userEvent.keyboard("{ArrowRight}");
    expect(chosen()).toBe("Visão geral");
    await userEvent.keyboard("{ArrowLeft}");
    expect(chosen()).toBe("Empréstimos");
    await userEvent.keyboard("{Home}");
    expect(chosen()).toBe("Visão geral");
  });
});

describe("Visão geral", () => {
  it("mostra a última sincronização, os saldos e os vencimentos", async () => {
    start();

    const sync = await region("Última atualização");
    expect(sync.textContent).toMatch(/24\/12\/2026,? 09:30/);
    expect(within(sync).getByText("Concluída")).toBeDefined();
    const bank = await region("Saldo nas contas");
    expect(within(bank).getByText("Conta do banco")).toBeDefined();
    expect(within(bank).getAllByText("R$ 1.520,35")).toHaveLength(2);
    const due = await region("Próximos vencimentos");
    expect(due.textContent).toContain("10/01/2027");
    expect(due.textContent).toContain("Fatura fechada");
    expect(within(due).getByText("R$ 1.248,73")).toBeDefined();
  });

  it("mostra a fatura aberta estimada ao lado do saldo devedor, com a explicação (CA-24.9)", async () => {
    start();

    const card = await region("Cartão Principal");
    expect(figure(card, "Saldo devedor")?.textContent).toBe("R$\u00a02.815,40");
    expect(figure(card, "Fatura aberta (estimada)")?.textContent).toBe("R$\u00a01.234,56");
    expect(figure(card, "Limite usado")?.textContent).toBe("R$\u00a02.815,40");
    expect(figure(card, "Limite disponível")?.textContent).toBe("R$\u00a05.184,60");
    expect(figure(card, "Vencimento")?.textContent).toBe("10/01/2027");
    expect(within(card).getByText(/app do banco é a fonte oficial/)).toBeDefined();
  });

  it("marca o cartão inativo com aviso, sem escondê-lo (CA-24.11)", async () => {
    start();

    const card = await region("Cartão Reserva");
    expect(within(card).getByText("Inativo")).toBeDefined();
    expect(within(card).getByText(/pode estar inativo/)).toBeDefined();
    expect(figure(card, "Vencimento")?.textContent).toBe("—");
    expect(within(await region("Cartão Principal")).queryByText("Inativo")).toBeNull();
  });

  it("mostra o erro da última tentativa sem apagar o que há", async () => {
    start({
      [SUMMARY]: json(200, {
        ...FINANCES_SUMMARY,
        sync: {
          ...SYNCED,
          status: "ERROR",
          status_label: "Falhou",
          error_code: "provider_auth_error",
          error_message: "O provedor recusou o acesso.",
        },
      }),
    });

    const sync = await region("Última atualização");
    expect(within(sync).getByText("Falhou")).toBeDefined();
    expect(within(sync).getByText("O provedor recusou o acesso.")).toBeDefined();
    expect(within(await region("Saldo nas contas")).getByText("Conta do banco")).toBeDefined();
  });

  it("sem dados, convida a atualizar", async () => {
    const { api } = start({ [SUMMARY]: json(200, EMPTY_SUMMARY), [SYNC]: json(200, SYNCED) });

    const title = await screen.findByRole("heading", { name: "Nenhum dado ainda" });
    const empty = title.parentElement as HTMLElement;
    api.on(SUMMARY, json(200, FINANCES_SUMMARY));
    await userEvent.click(within(empty).getByRole("button", { name: "Atualizar" }));

    expect(await region("Cartão Principal")).toBeDefined();
    expect(api.last("POST", SYNC_PATH)?.headers.get("X-CSRFToken")).toBe("abc123");
  });
});

describe("botão Atualizar", () => {
  it("fica ocupado enquanto roda, avisa o sucesso e busca tudo de novo", async () => {
    let finish: (response: Response) => void = () => undefined;
    const { api } = start({
      [SYNC]: () =>
        new Promise<Response>((resolve) => {
          finish = resolve;
        }),
    });
    await region("Cartão Principal");

    await userEvent.click(await refresh());
    const button = await refresh();
    expect(button.getAttribute("aria-busy")).toBe("true");
    expect(button).toHaveProperty("disabled", true);
    await userEvent.click(button);
    expect(calls(api, SYNC_PATH)).toBe(1);

    finish(json(200, SYNCED)());
    expect(await screen.findByText("Finanças atualizadas.")).toBeDefined();
    await waitFor(() => {
      expect(calls(api, "/api/v1/finances/summary/")).toBe(2);
    });
    expect((await refresh()).getAttribute("aria-busy")).toBeNull();
  });

  it("fica bloqueado quando outra atualização está em andamento", async () => {
    start({
      [SUMMARY]: json(200, {
        ...FINANCES_SUMMARY,
        sync: { ...SYNCED, status: "RUNNING", status_label: "Em andamento" },
      }),
    });

    await region("Cartão Principal");
    expect(await refresh()).toHaveProperty("disabled", true);
  });

  it.each([
    [429, "sync_rate_limited", "Aguarde 4 minutos e 5 segundos para atualizar de novo."],
    [503, "provider_rate_limited", "O provedor atingiu um limite operacional (HTTP 423)."],
    [409, "sync_in_progress", "Já há uma atualização em andamento."],
  ])(
    "na recusa %i (%s) mostra a mensagem e mantém os dados (CA-24.6, CA-24.14)",
    async (status, code, message) => {
      start({ [SYNC]: refusal(status, code, message) });
      await region("Cartão Principal");

      await userEvent.click(await refresh());

      expect((await screen.findByText(message)).closest('[role="alert"]')).not.toBeNull();
      expect(await region("Cartão Principal")).toBeDefined();
      expect(screen.queryByText("Finanças atualizadas.")).toBeNull();
    },
  );

  it("se a seção foi desativada em outra aba, recarrega o catálogo", async () => {
    const { api } = start({
      [SYNC]: refusal(403, "section_inactive", "Esta seção está desativada."),
    });
    await region("Cartão Principal");

    await userEvent.click(await refresh());

    await waitFor(() => {
      expect(calls(api, "/api/v1/sections/")).toBe(2);
    });
  });
});

describe("estados de erro", () => {
  it("sem credenciais, explica o Passport e não oferece atualizar (CA-24.3)", async () => {
    start({
      [SUMMARY]: refusal(503, "finances_not_configured", "Finanças ainda não configuradas."),
    });

    expect(await screen.findByRole("heading", { name: "Finanças não configuradas" })).toBeDefined();
    expect(screen.getByText(/PLUGGY_CLIENT_ID/).textContent).toMatch(/Pluggy Passport/);
    expect(screen.queryByRole("button", { name: "Atualizar" })).toBeNull();
    expect(screen.queryByRole("tablist", { name: "Visões de Finanças" })).toBeNull();
  });

  it("não repete a consulta quando falta configurar", () => {
    const retry = createQueryClient().getDefaultOptions().queries?.retry;
    const refused = new ApiError(503, "finances_not_configured", "");
    expect(typeof retry === "function" && retry(0, refused)).toBe(false);
  });

  it("na falha de carregamento, permite tentar de novo", async () => {
    const { api } = start({ [SUMMARY]: refusal(500, "server_error", "Erro.") });

    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    api.on(SUMMARY, json(200, FINANCES_SUMMARY));
    await userEvent.click(retry);

    expect(await region("Cartão Principal")).toBeDefined();
  });
});

describe("Extrato", () => {
  const table = () => screen.findByRole("table", { name: "Extrato" });
  const row = async (text: string) =>
    within(await table()).getByRole("row", { name: new RegExp(text) });

  async function openStatement(routes: Parameters<typeof fakeApi>[0] = {}) {
    const view = start(routes);
    await open("Extrato");
    return view;
  }

  it("mostra data, final, situação, parcela e a direção de cada valor (CA-24.10)", async () => {
    await openStatement();

    expect((await row("Mercado do Bairro")).textContent).toContain("20/12/2026");
    expect((await row("Mercado do Bairro")).textContent).toContain("Saída");
    expect((await row("Mercado do Bairro")).textContent).toContain("−R$\u00a089,90");
    expect((await row("Mercado do Bairro")).textContent).toContain("final 1111");
    expect((await row("Pagamento recebido")).textContent).toContain("Entrada");
    expect((await row("Pagamento recebido")).textContent).toContain("+R$\u00a0900,00");
    expect((await row("Crédito de salário")).textContent).toContain("+R$\u00a04.200,00");
    expect((await row("PIX enviado")).textContent).toContain("−R$\u00a035,00");
    expect((await row("Loja de Eletrônicos")).textContent).toContain("Parcela 4 de 10");
    expect((await row("Loja de Eletrônicos")).textContent).toContain("Pendente");
  });

  it("manda os filtros para a API e volta à primeira página", async () => {
    const filtered =
      `${LIST}?account=3&from=2026-12-01&to=2026-12-31&search=mercado` +
      "&status=POSTED&card_last4=2222";
    const { api } = await openStatement({
      [LIST]: json(200, page([purchase], 41)),
      [`${LIST}?page=2`]: json(200, page([payment], 41)),
      [filtered]: json(200, page([forecast])),
    });
    await table();
    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));
    expect(await within(await table()).findByText("Pagamento recebido")).toBeDefined();

    const form = screen.getByRole("form", { name: "Filtros do extrato" });
    const field = (label: string) => within(form).getByLabelText(label);
    await userEvent.selectOptions(field("Conta"), "3");
    await userEvent.type(field("De"), "2026-12-01");
    await userEvent.type(field("Até"), "2026-12-31");
    await userEvent.type(field("Texto"), "mercado");
    await userEvent.selectOptions(field("Situação"), "POSTED");
    await userEvent.selectOptions(field("Final do cartão"), "2222");
    await userEvent.click(within(form).getByRole("button", { name: "Filtrar" }));

    expect(await within(await table()).findByText("Loja de Eletrônicos")).toBeDefined();
    expect(api.last("GET", filtered.slice(4))).toBeDefined();

    await userEvent.click(within(form).getByRole("button", { name: "Limpar filtros" }));
    expect(await within(await table()).findByText("Mercado do Bairro")).toBeDefined();
    expect(field("Texto")).toHaveProperty("value", "");
  });

  it("mostra o erro da API no campo da data final", async () => {
    await openStatement({
      [`${LIST}?from=2026-12-31&to=2026-12-01`]: refusal(400, "validation_error", "Inválido.", {
        to: ["A data final precisa ser igual ou posterior à inicial."],
      }),
    });
    await table();

    await userEvent.type(screen.getByLabelText("De"), "2026-12-31");
    await userEvent.type(screen.getByLabelText("Até"), "2026-12-01");
    await userEvent.click(screen.getByRole("button", { name: "Filtrar" }));

    expect(await screen.findByText(/igual ou posterior/)).toBeDefined();
    expect(screen.getByLabelText("Até").getAttribute("aria-invalid")).toBe("true");
  });

  it("diferencia extrato vazio de filtro sem resultado", async () => {
    await openStatement({
      [LIST]: json(200, page([])),
      [`${LIST}?search=nada`]: json(200, page([])),
    });

    expect(await screen.findByRole("heading", { name: "Nenhum lançamento" })).toBeDefined();
    await userEvent.type(screen.getByLabelText("Texto"), "nada");
    await userEvent.click(screen.getByRole("button", { name: "Filtrar" }));

    expect(await screen.findByText("Nenhum lançamento com esses filtros.")).toBeDefined();
  });

  it("oferece tentar de novo quando a lista falha", async () => {
    const { api } = await openStatement({ [LIST]: refusal(500, "server_error", "Erro.") });

    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    api.on(LIST, json(200, page([purchase])));
    await userEvent.click(retry);

    expect(await row("Mercado do Bairro")).toBeDefined();
  });
});

describe("Cartões", () => {
  const detail = {
    ...bill(7, {
      payments: [
        {
          value_type: "FULL",
          payment_date: "2026-12-09",
          payment_mode: null,
          amount: "1248.73",
          currency_code: "BRL",
        },
      ],
      finance_charges: [{ type: "IOF", amount: "3.20", currency_code: "BRL" }],
    }),
    transactions: [purchase, payment],
  };

  it("mostra por cartão os limites e as faturas pelo total do banco (CA-24.8)", async () => {
    start();
    await open("Cartões");

    const card = await within(panel("Cartões")).findByRole("region", { name: "Cartão Principal" });
    expect(figure(card, "Fatura aberta (estimada)")?.textContent).toBe("R$\u00a01.234,56");
    const bills = await within(card).findByRole("table", { name: /Faturas fechadas/ });
    const row = within(bills).getAllByRole("row")[1] as HTMLElement;
    expect(row.textContent).toContain("10/12/2026");
    expect(row.textContent).toContain("03/12/2026");
    expect(row.textContent).toContain("R$\u00a01.248,73");
    expect(row.textContent).toContain("R$\u00a0187,31");
    const idle = within(panel("Cartões")).getByRole("region", { name: "Cartão Reserva" });
    expect(within(idle).getByText("Inativo")).toBeDefined();
    expect(await within(idle).findByText("Nenhuma fatura fechada neste cartão.")).toBeDefined();
  });

  it("abre e fecha os lançamentos de uma fatura sem recalcular o total", async () => {
    start({ "GET /api/v1/finances/bills/7/": json(200, detail) });
    await open("Cartões");

    const bills = await screen.findByRole("table", { name: /Faturas fechadas/ });
    const toggle = within(bills).getByRole("button", {
      name: "Ver lançamentos da fatura de 10/12/2026",
    });
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    await userEvent.click(toggle);

    const chosen = await region("Fatura com vencimento em 10/12/2026");
    expect(
      await within(chosen).findByRole("table", { name: /Lançamentos da fatura/ }),
    ).toBeDefined();
    expect(figure(chosen, "Total da fatura")?.textContent).toBe("R$\u00a01.248,73");
    expect(chosen.textContent).toContain("IOF");
    expect(chosen.textContent).toContain("09/12/2026");
    expect(toggle.getAttribute("aria-expanded")).toBe("true");

    await userEvent.click(toggle);
    expect(screen.queryByRole("region", { name: /Fatura com vencimento/ })).toBeNull();
  });

  it("sem cartões, diz que não há", async () => {
    start({ [SUMMARY]: json(200, { ...FINANCES_SUMMARY, cards: [] }) });
    await open("Cartões");

    expect(await screen.findByRole("heading", { name: "Nenhum cartão" })).toBeDefined();
  });

  it("pagina as faturas de um cartão", async () => {
    start({
      [BILLS]: json(200, page([bill(7)], 25)),
      [`${BILLS}&page=2`]: json(200, page([bill(8, { due_date: "2025-12-10" })], 25)),
    });
    await open("Cartões");

    await screen.findByRole("table", { name: /Faturas fechadas/ });
    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));

    expect(await screen.findByText("10/12/2025", { selector: "td" })).toBeDefined();
  });
});

describe("Parcelamentos (CA-24.12)", () => {
  it("rotula o agrupamento como provável e marca as parcelas previstas", async () => {
    start();
    await open("Parcelamentos");

    const group = await region("Loja de Eletrônicos");
    expect(within(group).getByText("Agrupamento provável")).toBeDefined();
    expect(figure(group, "Pagas")?.textContent).toBe("2 de 10");
    expect(figure(group, "Restantes")?.textContent).toBe("8");
    expect(figure(group, "Valor da parcela")?.textContent).toBe("R$\u00a0129,90");
    expect(figure(group, "Próximas datas")?.textContent).toBe("05/01/2027");
    expect(group.textContent).toContain("final 2222");
    await userEvent.click(within(group).getByText("Ver parcelas encontradas (3)"));
    const parcels = within(group).getAllByRole("listitem");
    expect(parcels).toHaveLength(3);
    expect(parcels[0]?.textContent).not.toContain("Prevista");
    expect(parcels[2]?.textContent).toContain("Prevista");
    expect(parcels[2]?.textContent).toContain("05/01/2027");
  });

  it("sem parcelas, mostra o estado vazio", async () => {
    start({ [INSTALLMENTS]: json(200, page([])) });
    await open("Parcelamentos");

    expect(await screen.findByRole("heading", { name: "Nenhum parcelamento" })).toBeDefined();
  });

  it("pagina os agrupamentos", async () => {
    start({
      [INSTALLMENTS]: json(200, page([installmentGroup(11, "Primeira")], 30)),
      [`${INSTALLMENTS}?page=2`]: json(200, page([installmentGroup(12, "Segunda")], 30)),
    });
    await open("Parcelamentos");

    await region("Primeira");
    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));

    expect(await region("Segunda")).toBeDefined();
  });
});

const rows = (scope: HTMLElement, name: string) =>
  within(within(scope).getByRole("list", { name }))
    .getAllByRole("listitem")
    .map((item) => item.textContent.replaceAll("\u00a0", " "));
const text = (element: Element | null | undefined) =>
  element?.textContent.replaceAll("\u00a0", " ");

const overview = (extra: Record<string, unknown>) => ({
  [SUMMARY]: json(200, { ...FINANCES_SUMMARY, ...extra }),
});

describe("patrimônio na Visão geral (CA-24.21)", () => {
  it("mostra o patrimônio líquido, as parcelas dele e que é estimativa", async () => {
    start();

    const worth = await region("Patrimônio líquido estimado");

    expect(text(within(worth).getByTestId("patrimonio"))).toBe("-R$ 2.947,78");
    expect(text(figure(worth, "Saldo nas contas"))).toBe("R$ 1.520,35");
    expect(text(figure(worth, "Investimentos (líquido)"))).toBe("R$ 2.597,67");
    expect(text(figure(worth, "Dívida nos cartões"))).toBe("R$ 2.815,40");
    expect(text(figure(worth, "Dívida em empréstimos"))).toBe("R$ 4.250,40");
    expect(within(worth).getByText(NET_WORTH.note)).toBeDefined();
  });

  it("resume os investimentos, a alocação e os vencimentos (CA-24.18, CA-24.19)", async () => {
    start();

    const block = await region("Investimentos");

    expect(text(figure(block, "Aplicado"))).toBe("R$ 2.500,00");
    expect(text(figure(block, "Bruto"))).toBe("R$ 2.622,80");
    expect(text(figure(block, "Líquido"))).toBe("R$ 2.597,67");
    expect(text(figure(block, "Rendimento bruto"))).toBe("R$ 122,80 (4,91%)");
    expect(text(figure(block, "Rendimento líquido"))).toBe("R$ 97,67");
    expect(text(figure(block, "Rentabilidade líquida"))).toBe("3,91%");
    expect(text(figure(block, "Imposto estimado"))).toBe("R$ 25,13");
    expect(figure(block, "Posições ativas")?.textContent).toBe("2");
    expect(figure(block, "Resgatadas")?.textContent).toBe("1");
    expect(rows(block, "Alocação por tipo")).toEqual([
      "Renda fixaR$ 2.079,67 · 80,06%",
      "Fundo de investimentoR$ 518,00 · 19,94%",
    ]);
    expect(rows(block, "Alocação por indexador")).toEqual([
      "CDIR$ 2.079,67 · 80,06%",
      "IPCAR$ 518,00 · 19,94%",
    ]);
    expect(rows(block, "Vencimentos de investimentos")).toEqual([
      "10/06/2030 · CDB DIem 1263 diasR$ 2.079,67",
    ]);
    // A barra é desenho: a proporção já está escrita ao lado.
    const bar = block.querySelector("svg rect:last-of-type");
    expect(bar?.getAttribute("width")).toBe("80.06");
    expect(bar?.closest("svg")?.getAttribute("aria-hidden")).toBe("true");
  });

  it("escreve o vencimento de hoje e o de amanhã", async () => {
    const maturity = (id: number, days_left: number) => ({
      id,
      name: `Posição ${String(id)}`,
      due_date: "2026-12-25",
      balance: "1.00",
      days_left,
    });
    start(
      overview({
        investments: {
          ...INVESTMENT_TOTALS,
          upcoming_maturities: [maturity(1, 0), maturity(2, 1)],
        },
      }),
    );

    const [today, tomorrow] = rows(await region("Investimentos"), "Vencimentos de investimentos");

    expect(today).toContain("vence hoje");
    expect(tomorrow).toContain("em 1 dia");
    expect(tomorrow).not.toContain("em 1 dias");
  });

  it("resume os empréstimos (CA-24.20)", async () => {
    start();

    const block = await region("Empréstimos");

    expect(text(figure(block, "Contratado"))).toBe("R$ 10.000,00");
    expect(text(figure(block, "Saldo devedor"))).toBe("R$ 4.250,40");
    expect(figure(block, "Contratos")?.textContent).toBe("2");
  });

  it("saldo que ninguém informou não vira zero", async () => {
    start(
      overview({
        loans: { ...LOAN_TOTALS, outstanding_balance: null, without_balance_count: 2 },
      }),
    );

    const block = await region("Empréstimos");

    expect(figure(block, "Saldo devedor")?.textContent).toBe("sem saldo devedor informado");
    expect(block.textContent).toContain("2 contratos sem saldo devedor informado");
  });

  it("sem posições nem contratos, diz que não há, sem percentuais inventados", async () => {
    start(overview({ investments: NO_INVESTMENTS, loans: NO_LOANS }));

    const investments = await region("Investimentos");
    expect(within(investments).getByText("Nenhum investimento sincronizado.")).toBeDefined();
    expect(within(investments).queryByRole("list")).toBeNull();
    const loans = await region("Empréstimos");
    expect(within(loans).getByText("Nenhum empréstimo sincronizado.")).toBeDefined();
    expect(document.body.textContent).not.toContain("NaN");
  });

  it("mostra os investimentos mesmo sem contas no espelho", async () => {
    start(overview({ bank_accounts: [], cards: [], upcoming_due: [] }));

    expect(await region("Investimentos")).toBeDefined();
    expect(screen.queryByRole("heading", { name: "Nenhum dado ainda" })).toBeNull();
  });
});

describe("Investimentos (CA-24.18, CA-24.22)", () => {
  const section = async (name: string) => {
    await open("Investimentos");
    return within(panel("Investimentos")).findByRole("region", { name });
  };

  it("lista as ativas com valores, rendimento, taxa e datas", async () => {
    start();

    const card = await section("CDB DI");

    expect(card.textContent).toContain("Renda fixa · CDB · Banco Exemplo");
    expect(within(card).getByText("Ativa")).toBeDefined();
    expect(text(figure(card, "Aplicado"))).toBe("R$ 2.000,00");
    expect(text(figure(card, "Bruto"))).toBe("R$ 2.102,80");
    expect(text(figure(card, "Líquido"))).toBe("R$ 2.079,67");
    expect(text(figure(card, "Rendimento bruto"))).toBe("R$ 102,80 (5,14%)");
    expect(text(figure(card, "Rendimento líquido"))).toBe("R$ 79,67 (3,98%)");
    expect(figure(card, "Taxa")?.textContent).toBe("103% do CDI");
    expect(figure(card, "Vencimento")?.textContent).toBe("10/06/2030");
    expect(figure(card, "Data de referência")?.textContent).toBe("23/12/2026");
    await userEvent.click(within(card).getByText("Mais detalhes"));
    expect(text(figure(card, "Imposto de renda"))).toBe("R$ 23,13");
    expect(figure(card, "Quantidade")?.textContent).toBe("200.000");
    expect(figure(card, "Valor da cota")?.textContent).toBe("0,010514");
    expect(figure(card, "Aplicação")?.textContent).toBe("10/06/2025");
    expect(within(card).queryByText("Carência")).toBeNull();
  });

  it("separa as resgatadas, com rótulo e sem percentual", async () => {
    start();

    const card = await section("CDB resgatado");
    const redeemed = within(panel("Investimentos")).getByRole("heading", {
      name: "Resgatadas e pendentes",
    });

    expect(within(card).getByText("Resgatada")).toBeDefined();
    expect(redeemed.parentElement?.contains(card)).toBe(true);
    expect(text(figure(card, "Rendimento líquido"))).toBe("R$ 79,67 (—)");
    expect(figure(card, "Taxa")?.textContent).toBe("—");
    expect(figure(card, "Vencimento")?.textContent).toBe("—");
  });

  it("vazia, mostra o estado vazio", async () => {
    start({ [INVESTMENTS]: json(200, page([])) });
    await open("Investimentos");

    expect(await screen.findByRole("heading", { name: "Nenhum investimento" })).toBeDefined();
  });

  it("enquanto carrega, avisa; na falha, permite tentar de novo", async () => {
    let finish: (response: Response) => void = () => undefined;
    const { api } = start({
      [INVESTMENTS]: () =>
        new Promise<Response>((resolve) => {
          finish = resolve;
        }),
    });
    await open("Investimentos");
    expect(await screen.findByText("Carregando os investimentos")).toBeDefined();

    finish(refusal(500, "server_error", "Erro.")());
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    api.on(INVESTMENTS, json(200, page([investment(1)])));
    await userEvent.click(retry);

    expect(await region("CDB DI")).toBeDefined();
  });

  it("pagina as posições", async () => {
    start({
      [INVESTMENTS]: json(200, page([investment(1, { name: "Primeira" })], 30)),
      [`${INVESTMENTS}?page=2`]: json(200, page([investment(2, { name: "Segunda" })], 30)),
    });
    await open("Investimentos");

    await region("Primeira");
    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));

    expect(await region("Segunda")).toBeDefined();
  });
});

describe("Empréstimos (CA-24.20, CA-24.22)", () => {
  const contract = async (name: string) => {
    await open("Empréstimos");
    return within(panel("Empréstimos")).findByRole("region", { name });
  };

  it("mostra o contrato com saldo, parcelas, taxa e datas", async () => {
    start({ [LOANS]: json(200, page([loan(1)])) });

    const card = await contract("Crédito pessoal");

    expect(card.textContent).toContain("Empréstimo · Crédito pessoal sem consignação");
    expect(text(figure(card, "Contratado"))).toBe("R$ 6.000,00");
    expect(text(figure(card, "Saldo devedor"))).toBe("R$ 4.250,40");
    expect(figure(card, "Parcelas pagas")?.textContent).toBe("8 de 24");
    expect(figure(card, "Parcelas restantes")?.textContent).toBe("16");
    expect(figure(card, "Próxima parcela")?.textContent).toBe("—");
    expect(figure(card, "Taxa de juros")?.textContent).toBe("25,17% ao ano · pré-fixada");
    expect(figure(card, "CET")?.textContent).toBe("28,40%");
    expect(figure(card, "Periodicidade")?.textContent).toBe("Mensal");
    expect(figure(card, "Contratação")?.textContent).toBe("05/04/2026");
    expect(figure(card, "Primeira parcela")?.textContent).toBe("05/05/2026");
    expect(figure(card, "Vencimento")?.textContent).toBe("05/04/2028");
    expect(within(card).queryByText(/em atraso/)).toBeNull();
    expect(within(card).queryByText("Liquidação")).toBeNull();
  });

  it("zero informado é zero; sem parcelas e sem CET, não inventa", async () => {
    start();

    const card = await contract("Cheque especial");

    expect(text(figure(card, "Saldo devedor"))).toBe("R$ 0,00");
    expect(figure(card, "Parcelas pagas")?.textContent).toBe("—");
    expect(figure(card, "Parcelas restantes")?.textContent).toBe("—");
    expect(figure(card, "CET")?.textContent).toBe("—");
  });

  it("sem saldo informado, diz isso; parcela em atraso leva o selo", async () => {
    start();

    const card = await contract("Financiamento");

    expect(figure(card, "Saldo devedor")?.textContent).toBe("sem saldo devedor informado");
    expect(within(card).getByText("1 parcela em atraso")).toBeDefined();
    expect(text(figure(card, "Próxima parcela"))).toBe("R$ 350,10");
  });

  it("vazia, mostra o estado vazio", async () => {
    start({ [LOANS]: json(200, page([])) });
    await open("Empréstimos");

    expect(await screen.findByRole("heading", { name: "Nenhum empréstimo" })).toBeDefined();
  });

  it("na falha, permite tentar de novo", async () => {
    const { api } = start({ [LOANS]: refusal(500, "server_error", "Erro.") });
    await open("Empréstimos");

    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    api.on(LOANS, json(200, page([loan(1)])));
    await userEvent.click(retry);

    expect(await region("Crédito pessoal")).toBeDefined();
  });

  it("abrir as guias só lê o espelho (CA-24.22)", async () => {
    const { api } = start();
    await open("Investimentos");
    await region("CDB DI");
    await open("Empréstimos");
    await region("Financiamento");

    expect(api.calls.filter((call) => call.method !== "GET")).toEqual([]);
  });
});
