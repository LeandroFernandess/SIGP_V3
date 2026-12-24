import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import { createAccount, expectMenu, goTo, isDesktop, setAccountTheme, sidebar } from "./support";

// Layout interno com uma conta de verdade (PRD §12.5).
test.use({ contextOptions: { reducedMotion: "reduce" } });

const menuButton = (page: Page) => page.getByRole("button", { name: "Abrir menu" });

async function openLayout(page: Page, path = "/") {
  await createAccount(page, { sections: ["health", "todos"] });
  await page.goto(path);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
}

test("a sidebar mostra só as seções ativas, na ordem do catálogo (RF03.6)", async ({ page }) => {
  await openLayout(page);

  await expectMenu(page, [
    "Início",
    "Lista de tarefas",
    "Exames médicos e controles",
    "Configurações",
  ]);
});

test("sidebar fixa no desktop e gaveta nas telas menores (CA-04.5)", async ({ page }) => {
  await openLayout(page);

  if (isDesktop(page)) {
    await expect(sidebar(page)).toBeVisible();
    await expect(menuButton(page)).toBeHidden();
    await page.getByRole("button", { name: "Recolher menu" }).click();
    await expect(page.getByRole("button", { name: "Expandir menu" })).toBeVisible();
    await expect(sidebar(page).getByRole("link", { name: "Configurações" })).toBeVisible();
    await expectAccessible(page);
    return;
  }

  await expect(sidebar(page)).toBeHidden();
  await menuButton(page).click();
  await expect(sidebar(page)).toBeVisible();
  await expect(sidebar(page).getByRole("link", { name: "Configurações" })).toBeInViewport();
  await expectAccessible(page);

  // O foco fica preso na gaveta, nos dois sentidos.
  for (const key of ["Shift+Tab", "Tab", "Tab"]) {
    await page.keyboard.press(key);
    expect(
      await page.evaluate(() => Boolean(document.activeElement?.closest("#menu-lateral"))),
    ).toBe(true);
  }
  await page.keyboard.press("Escape");
  await expect(sidebar(page)).toBeHidden();
  await expect(menuButton(page)).toBeFocused();

  await goTo(page, "Configurações");
  await expect(page.getByRole("heading", { level: 1, name: "Configurações" })).toBeVisible();
  await expect(sidebar(page)).toBeHidden();
});

for (const theme of ["light", "dark"] as const) {
  test(`telas acessíveis e sem rolagem horizontal no tema ${theme}`, async ({ page, baseURL }) => {
    await page.context().addCookies([{ name: "sigp_theme", value: theme, url: baseURL ?? "" }]);
    const check = async () => {
      await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await expectNoOverflow(page);
      await expectAccessible(page);
    };

    await page.goto("/entrar");
    await check();
    await openLayout(page);
    // Com sessão, o tema é o da conta, não o do cookie.
    await setAccountTheme(page, theme);
    await page.reload();
    await check();
    await goTo(page, "Configurações");
    await check();
    for (const path of [
      "/tarefas",
      "/exames",
      "/configuracoes/perfil",
      "/configuracoes/foto-e-tema",
      "/configuracoes/seguranca",
      "/configuracoes/secoes",
      // Seção desativada: a tela de Seções com a mensagem.
      "/compras",
    ]) {
      await page.goto(path);
      await check();
    }
    await page.goto("/nao-existe");
    await expect(page.getByRole("heading", { name: "Página não encontrada" })).toBeVisible();
    await check();
  });
}

test("o tema troca na hora e continua depois de recarregar", async ({ page }) => {
  await page.goto("/entrar");
  const body = page.locator("body");
  await expect(body).toHaveCSS("background-color", "rgb(253, 247, 218)");

  await page.getByRole("button", { name: "Usar tema escuro" }).click();

  await expect(body).toHaveCSS("background-color", "rgb(17, 14, 12)");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});
