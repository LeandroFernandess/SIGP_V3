/*
 * J17 e J18: o dono das Finanças, com a Pluggy simulada (CA-24.2, 24.8 a 24.12,
 * 24.14 e 24.18 a 24.23), conferindo cada tela em 375, 768 e 1280 px.
 *
 * A conta é a da fixture e o espelho começa vazio: rode num banco novo (testserver
 * ou a stack recém-criada do CI). A J18 usa o que a J17 sincronizou: o botão
 * Atualizar tem 5 minutos de carência, por isso as duas rodam em série.
 */
import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import { checkScreen, expectMenu, fillLogin, panel } from "./support";

// Uma nova tentativa esbarraria na carência de 5 minutos do botão Atualizar.
test.describe.configure({ retries: 0, mode: "serial" });
test.use({ contextOptions: { reducedMotion: "reduce" } });

const OWNER = "SIGP9999";
const WIDTHS = [375, 768, 1280] as const;

/** Sem violações graves nem rolagem horizontal nas três larguras; termina em 1280. */
async function checkWidths(page: Page): Promise<void> {
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 900 });
    // A sidebar vira gaveta pelo React, um instante depois de a janela mudar: medir
    // antes disso pegaria o layout da largura anterior.
    await expect(page.getByRole("button", { name: "Abrir menu" })).toBeVisible({
      visible: width < 1024,
    });
    await expectNoOverflow(page);
    await expectAccessible(page);
  }
}

const view = (page: Page, name: string) =>
  panel(page).getByRole("tab", { name, exact: true }).click();

const region = (page: Page, name: string | RegExp) =>
  panel(page).getByRole("region", { name, exact: typeof name === "string" });

test("J17: atualizar, extrato, cartões, fatura e parcelamentos", async ({ page }) => {
  await page.goto("/entrar");
  await fillLogin(page, OWNER);

  await expect(page).toHaveURL(/\/boas-vindas\/secoes$/);
  await page.getByRole("button", { name: /^Finanças / }).click();
  await page.getByRole("button", { name: "Concluir" }).click();
  await checkScreen(page, /^Olá, Dono das Finanças/);
  await expectMenu(page, ["Início", "Finanças", "Configurações"]);

  await page.goto("/financas");
  await checkScreen(page, "Finanças");
  await expect(panel(page).getByRole("heading", { name: "Nenhum dado ainda" })).toBeVisible();
  await checkWidths(page);

  const refresh = panel(page).getByRole("button", { name: "Atualizar" }).first();
  await refresh.click();
  await expect(page.getByText("Finanças atualizadas.")).toBeVisible();

  // Visão geral.
  await expect(region(page, "Última atualização")).toContainText("Concluída");
  await expect(region(page, "Saldo nas contas")).toContainText("R$ 4.656,78");
  const main = region(page, "Cartão principal");
  await expect(main).toContainText("R$ 2.815,40");
  await expect(main).toContainText("Fatura aberta (estimada)");
  await expect(main).toContainText("app do banco é a fonte oficial");
  await expect(region(page, "Cartão reserva")).toContainText("Inativo");
  await expect(region(page, "Próximos vencimentos")).toContainText("Cartão principal");
  await checkWidths(page);

  // Extrato: paginação e filtros pela API.
  await view(page, "Extrato");
  const statement = panel(page).getByRole("tabpanel", { name: "Extrato" });
  const next = statement.getByRole("button", { name: "Próxima página" });
  await next.click();
  await expect(statement.getByText(/Página 2 de/)).toHaveCount(1);
  const filters = statement.getByRole("form", { name: "Filtros do extrato" });
  await filters.getByLabel("Final do cartão").selectOption("2222");
  await filters.getByLabel("Texto").fill("eletr");
  await filters.getByLabel("Situação").selectOption("PENDING");
  await filters.getByRole("button", { name: "Filtrar" }).click();
  // Sete parcelas por vir das dez.
  await expect(statement.getByText(/Parcela \d+ de 10/).filter({ visible: true })).toHaveCount(7);
  await expect(statement.getByText("Mercado do Bairro")).toHaveCount(0);
  await expect(next).toHaveCount(0);
  await checkWidths(page);

  // Cartões: a fatura pelo total do banco e os lançamentos dela.
  await view(page, "Cartões");
  const cards = panel(page).getByRole("tabpanel", { name: "Cartões" });
  const toggles = cards
    .getByRole("button", { name: /^Ver lançamentos da fatura de / })
    .filter({ visible: true });
  await expect(toggles).toHaveCount(3);
  await toggles.first().click();
  const invoice = cards.getByRole("region", { name: /^Fatura com vencimento em / });
  await expect(invoice).toContainText("Total da fatura");
  await expect(invoice).toContainText("R$ 1.248,73");
  await expect(invoice.getByText("Mercado do Bairro").filter({ visible: true })).toBeVisible();
  await checkWidths(page);

  // Parcelamentos: agrupamento provável, com as previstas marcadas.
  await view(page, "Parcelamentos");
  const group = region(page, "Loja de Eletrônicos");
  await expect(group).toContainText("Agrupamento provável");
  await expect(group).toContainText("3 de 10");
  await group.getByText("Ver parcelas encontradas (10)").click();
  await expect(group.getByRole("listitem")).toHaveCount(10);
  await expect(group.getByText("Prevista")).toHaveCount(6);
  await checkWidths(page);

  // Outro clique antes de 5 minutos: a API diz quanto falta (CA-24.14).
  await panel(page).getByRole("button", { name: "Atualizar" }).first().click();
  await expect(page.getByRole("alert")).toContainText(/Aguarde .+ para atualizar de novo/);
});

const figure = (scope: ReturnType<typeof region>, label: string) =>
  scope.locator("dt", { hasText: new RegExp(`^${label}$`) }).locator("+ dd");

test("J18: patrimônio, investimentos e empréstimos", async ({ page }) => {
  await page.goto("/entrar");
  await fillLogin(page, OWNER);
  await checkScreen(page, /^Olá, Dono das Finanças/);
  await page.goto("/financas");
  await checkScreen(page, "Finanças");

  // Visão geral: contas + investimentos − cartões − empréstimos (CA-24.21).
  const worth = region(page, "Patrimônio líquido estimado");
  await expect(worth.getByTestId("patrimonio")).toHaveText("R$ 188,65");
  await expect(figure(worth, "Saldo nas contas")).toHaveText("R$ 4.656,78");
  await expect(figure(worth, "Investimentos \\(líquido\\)")).toHaveText("R$ 2.597,67");
  await expect(figure(worth, "Dívida nos cartões")).toHaveText("R$ 2.815,40");
  await expect(figure(worth, "Dívida em empréstimos")).toHaveText("R$ 4.250,40");
  await expect(worth).toContainText("app do banco é a fonte oficial");

  const investments = region(page, "Investimentos");
  await expect(figure(investments, "Aplicado")).toHaveText("R$ 2.500,00");
  await expect(figure(investments, "Bruto")).toHaveText("R$ 2.622,80");
  await expect(figure(investments, "Rendimento bruto")).toHaveText("R$ 122,80 (4,91%)");
  await expect(figure(investments, "Rendimento líquido")).toHaveText("R$ 97,67");
  await expect(figure(investments, "Rentabilidade líquida")).toHaveText("3,91%");
  await expect(figure(investments, "Imposto estimado")).toHaveText("R$ 25,13");
  await expect(figure(investments, "Posições ativas")).toHaveText("2");
  await expect(figure(investments, "Resgatadas")).toHaveText("1");
  const byType = investments.getByRole("list", { name: "Alocação por tipo" });
  await expect(byType.getByRole("listitem")).toHaveText([
    "Renda fixaR$ 2.079,67 · 80,06%",
    "Fundo de investimentoR$ 518,00 · 19,94%",
  ]);
  const byIndexer = investments.getByRole("list", { name: "Alocação por indexador" });
  await expect(byIndexer.getByRole("listitem")).toHaveText([
    "CDIR$ 2.079,67 · 80,06%",
    "IPCAR$ 518,00 · 19,94%",
  ]);
  const due = investments.getByRole("list", { name: "Vencimentos de investimentos" });
  await expect(due.getByRole("listitem")).toHaveCount(1);
  await expect(due).toContainText("CDB DI");

  const loans = region(page, "Empréstimos");
  await expect(figure(loans, "Contratado")).toHaveText("R$ 10.000,00");
  await expect(figure(loans, "Saldo devedor")).toHaveText("R$ 4.250,40");
  await expect(figure(loans, "Contratos")).toHaveText("2");
  await checkWidths(page);

  // Investimentos: ativas com taxa e rendimento, resgatada à parte (CA-24.18 e 24.22).
  await view(page, "Investimentos");
  const cdb = region(page, "CDB DI");
  await expect(cdb).toContainText("Renda fixa · CDB · Banco Simulado");
  await expect(cdb).toContainText("Ativa");
  await expect(figure(cdb, "Líquido")).toHaveText("R$ 2.079,67");
  await expect(figure(cdb, "Rendimento bruto")).toHaveText("R$ 102,80 (5,14%)");
  await expect(figure(cdb, "Rendimento líquido")).toHaveText("R$ 79,67 (3,98%)");
  await expect(figure(cdb, "Taxa")).toHaveText("103% do CDI");
  await expect(figure(cdb, "Vencimento")).toHaveText(/^\d{2}\/\d{2}\/\d{4}$/);
  await cdb.getByText("Mais detalhes").click();
  await expect(figure(cdb, "Imposto de renda")).toHaveText("R$ 23,13");
  await expect(panel(page).getByRole("heading", { name: "Resgatadas e pendentes" })).toBeVisible();
  await expect(region(page, "CDB resgatado")).toContainText("Resgatada");
  await checkWidths(page);

  // Empréstimos: saldo, parcelas e taxa (CA-24.20).
  await view(page, "Empréstimos");
  const overdraft = region(page, "Cheque especial");
  await expect(figure(overdraft, "Contratado")).toHaveText("R$ 4.000,00");
  await expect(figure(overdraft, "Saldo devedor")).toHaveText("R$ 0,00");
  await expect(figure(overdraft, "Taxa de juros")).toHaveText("151,82% ao ano · pré-fixada");
  const personal = region(page, "Crédito pessoal");
  await expect(figure(personal, "Saldo devedor")).toHaveText("R$ 4.250,40");
  await expect(figure(personal, "Parcelas pagas")).toHaveText("8 de 24");
  await expect(figure(personal, "Parcelas restantes")).toHaveText("16");
  await expect(figure(personal, "CET")).toHaveText("28,40%");
  await checkWidths(page);

  // Nada de identificador do provedor chega ao navegador (CA-24.23).
  for (const path of ["summary/", "investments/", "loans/"]) {
    const response = await page.request.get(`/api/v1/finances/${path}`);
    expect(response.status(), path).toBe(200);
    expect(await response.text(), path).not.toMatch(/SIM-|SECRETO|000\.000\.000-00|Titular/);
  }
});
