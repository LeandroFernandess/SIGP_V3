/*
 * Jornadas J2 (onboarding) e J8 (desativar uma seção) e o perfil (PRD §13.2).
 *
 * As apps de seção ainda não existem, então nenhuma seção tem dados: o J8 com o
 * modal de exclusão fica para quando houver (Vitest e testes de API cobrem hoje).
 */
import { expect, test } from "@playwright/test";

import { expectAccessible } from "./axe";
import {
  checkScreen,
  createAccount,
  expectMenu,
  goTo,
  panel,
  PASSWORD,
  uniqueEmail,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const disabledMessage = (label: string) =>
  `A seção ${label} está desativada. Ative-a para acessar.`;

test("J2: escolher Compras e Lembretes no onboarding (CA-03.1, CA-03.3)", async ({ page }) => {
  const { code } = await createAccount(page, { onboard: false });
  for (const path of ["/compras", "/configuracoes", "/"]) {
    await page.goto(path);
    await expect(page).toHaveURL(/\/boas-vindas\/secoes$/);
  }
  await checkScreen(page, "Escolha suas seções");
  const cards = page.getByRole("list", { name: "Seções disponíveis" }).getByRole("button");
  await expect(cards).toHaveCount(11);
  await expect(page.getByRole("button", { name: "Configurações" })).toHaveCount(0);

  // Pelo teclado e pelo ponteiro.
  const shopping = page.getByRole("button", { name: /^Compras / });
  await shopping.focus();
  await page.keyboard.press("Space");
  await expect(shopping).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: /^Lembretes / }).click();
  await expect(page.getByText("2 seções selecionadas")).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Concluir" }).click();

  await checkScreen(page, /^Olá, Pessoa de Teste/);
  await expect(page.getByText(`Código ${code}`)).toBeVisible();
  await expectMenu(page, ["Início", "Compras", "Lembretes", "Configurações"]);
  await goTo(page, "Compras");
  await checkScreen(page, "Compras");
  await page.goto("/boas-vindas/secoes");
  await expect(page).toHaveURL(/\/$/);
});

test("J8: desativar uma seção sem dados, e a rota dela explica (CA-03.4)", async ({ page }) => {
  await createAccount(page, { sections: ["shopping", "reminders"] });
  await page.goto("/");
  await goTo(page, "Configurações");
  await page.getByRole("link", { name: /^Seções/ }).click();
  await checkScreen(page, "Seções");
  const shopping = page.getByRole("switch", { name: "Compras" });
  await expect(shopping).toHaveAttribute("aria-checked", "true");

  await shopping.focus();
  await page.keyboard.press("Space");

  await expect(page.getByText("Seção Compras desativada.")).toBeVisible();
  await expect(page.getByRole("dialog", { name: /Desativar/ })).toHaveCount(0);
  await expect(shopping).toHaveAttribute("aria-checked", "false");
  // Quem usa o teclado continua na chave que acionou.
  await expect(shopping).toBeFocused();
  await expectMenu(page, ["Início", "Lembretes", "Configurações"]);
  await page.reload();
  await expect(shopping).toHaveAttribute("aria-checked", "false");
  await expectMenu(page, ["Início", "Lembretes", "Configurações"]);

  await page.goto("/compras");
  await expect(page).toHaveURL(/\/configuracoes\/secoes\?desativada=shopping$/);
  const notice = page.getByRole("alert").filter({ hasText: disabledMessage("Compras") });
  await expect(notice).toBeVisible();
  await checkScreen(page, "Seções");
  await page.reload();
  await expect(notice).toBeVisible();

  await page.goto("/senhas");
  await expect(page.getByText(disabledMessage("Senhas"))).toBeVisible();
  await page.getByRole("switch", { name: "Senhas" }).click();
  await expect(page.getByText(disabledMessage("Senhas"))).toHaveCount(0);
  await goTo(page, "Senhas");
  await checkScreen(page, "Senhas");
});

test("perfil: nome e e-mail mudam com a senha atual; o código não (CA-05.2)", async ({ page }) => {
  const { code } = await createAccount(page);
  await page.goto("/configuracoes/perfil");
  await checkScreen(page, "Perfil");
  await expect(panel(page).getByText(`Código ${code}`)).toBeVisible();

  await page.getByLabel(/^Nome completo/).fill("Outra Pessoa");
  await page.getByLabel(/^E-mail/).fill(uniqueEmail());
  // Senha vazia: a recusa não conta no limite de tentativas, comum a todos os testes.
  await page.getByRole("button", { name: "Salvar" }).click();
  await expect(page.getByText("Senha atual incorreta.")).toBeVisible();
  await expect(page.getByLabel(/^Senha atual/)).toBeFocused();
  await expectAccessible(page);
  await page.getByLabel(/^Senha atual/).fill(PASSWORD);
  await page.getByRole("button", { name: "Salvar" }).click();

  await expect(page.getByText("Perfil atualizado.")).toBeVisible();
  await expectAccessible(page);
  await goTo(page, "Início");
  await checkScreen(page, "Olá, Outra Pessoa!");
});
