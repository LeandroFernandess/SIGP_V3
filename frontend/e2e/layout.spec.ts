import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";

// Layout interno com a sessão fictícia de desenvolvimento (PRD §12.5).
test.use({ contextOptions: { reducedMotion: "reduce" } });

const isDesktop = (page: Page) => (page.viewportSize()?.width ?? 0) >= 1024;
const menuButton = (page: Page) => page.getByRole("button", { name: "Abrir menu" });
const sidebar = (page: Page) => page.locator("#menu-lateral");

async function openLayout(page: Page, path = "/") {
  await page.goto(path);
  await page.getByRole("button", { name: "Explorar o layout com dados fictícios" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
}

/** Vai a uma seção pela sidebar, abrindo a gaveta quando ela existe. */
async function goTo(page: Page, name: string) {
  if (!isDesktop(page)) await menuButton(page).click();
  await sidebar(page).getByRole("link", { name, exact: true }).click();
}

test("rota privada sem sessão leva a /entrar?next= e volta depois de entrar", async ({ page }) => {
  await page.goto("/tarefas");

  await expect(page).toHaveURL(/\/entrar\?next=%2Ftarefas$/);
  await openLayout(page, "/tarefas");
  await expect(page).toHaveURL(/\/tarefas$/);
  await expect(page.getByRole("heading", { level: 1, name: "Lista de tarefas" })).toBeVisible();
});

test("sidebar fixa no desktop e gaveta nas telas menores (CA-04.5)", async ({ page }) => {
  await openLayout(page);

  if (isDesktop(page)) {
    await expect(sidebar(page)).toBeVisible();
    await expect(menuButton(page)).toBeHidden();
    await page.getByRole("button", { name: "Recolher menu" }).click();
    await expect(page.getByRole("button", { name: "Expandir menu" })).toBeVisible();
    await expect(sidebar(page).getByRole("link", { name: "Tarefas" })).toBeVisible();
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

  await goTo(page, "Compras");
  await expect(page.getByRole("heading", { level: 1, name: "Compras" })).toBeVisible();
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
    await check();
    for (const section of ["Tarefas", "Exames", "Configurações"]) {
      await goTo(page, section);
      await check();
    }
    await page.goto("/nao-existe");
    await expect(page.getByRole("heading", { name: "Página não encontrada" })).toBeVisible();
    await check();
  });
}

test("o tema troca na hora e continua depois de recarregar", async ({ page }) => {
  await openLayout(page);
  const body = page.locator("body");
  await expect(body).toHaveCSS("background-color", "rgb(253, 247, 218)");

  await page.getByRole("button", { name: "Usar tema escuro" }).click();

  await expect(body).toHaveCSS("background-color", "rgb(17, 14, 12)");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("o modal de exclusão prende o foco e fecha com Esc e clicando fora", async ({ page }) => {
  await openLayout(page, "/tarefas");
  const trigger = page.getByRole("button", { name: "Excluir Renovar CNH" });
  const dialog = page.getByRole("dialog", { name: "Excluir tarefa" });

  await trigger.click();
  await expect(dialog.getByRole("button", { name: "Cancelar" })).toBeFocused();
  await expectAccessible(page);
  for (const key of ["Tab", "Tab", "Tab", "Shift+Tab"]) {
    await page.keyboard.press(key);
    expect(await dialog.evaluate((node) => node.contains(document.activeElement))).toBe(true);
  }
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(trigger).toBeFocused();

  // Fora da caixa, inclusive ao lado dela.
  await trigger.click();
  const box = await dialog.boundingBox();
  if (!box) throw new Error("diálogo sem caixa");
  await page.mouse.click(box.x / 2, box.y + box.height / 2);
  await expect(dialog).toBeHidden();
});

test("lista vira cartões no celular e o aviso aparece ao concluir", async ({ page }) => {
  await openLayout(page, "/tarefas");
  const table = page.getByRole("table", { name: "Tarefas" });
  const mobile = (page.viewportSize()?.width ?? 0) < 768;

  await expect(table).toBeVisible({ visible: !mobile });
  await page.getByRole("button", { name: "Concluir Renovar CNH" }).click();

  await expect(page.getByRole("status")).toContainText('"Renovar CNH" concluída.');
  await expectAccessible(page);
});
