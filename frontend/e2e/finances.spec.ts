/*
 * J17: o dono das Finanças, com a Pluggy simulada (CA-24.2, 24.8 a 24.12 e 24.14),
 * conferindo cada tela em 375, 768 e 1280 px.
 *
 * A conta é a da fixture e o espelho começa vazio: rode num banco novo (testserver
 * ou a stack recém-criada do CI).
 */
import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import { checkScreen, expectMenu, fillLogin, panel } from "./support";

// Uma nova tentativa esbarraria na carência de 5 minutos do botão Atualizar.
test.describe.configure({ retries: 0 });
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
