import { expect, test } from "@playwright/test";

import { expectAccessible } from "./axe";
import { fillSignup, uniqueEmail } from "./support";

// A página servida pelo Django, com o build de produção da SPA.
const django = process.env.E2E_DJANGO_URL ?? "http://127.0.0.1:8000";

// Sem transições, o axe não mede uma cor no meio da troca de tema.
test.use({ contextOptions: { reducedMotion: "reduce" } });

test("o HTML já chega com o tema escolhido e a CSP em report-only (CA-04.4)", async ({
  request,
}) => {
  const response = await request.get(`${django}/`, { headers: { Cookie: "sigp_theme=dark" } });
  const headers = response.headers();

  expect(response.status()).toBe(200);
  expect(await response.text()).toContain('<html data-theme="dark" lang="pt-BR">');
  expect(headers["content-security-policy-report-only"]).toContain("script-src 'self'");
  expect(headers["content-security-policy-report-only"]).not.toContain("unsafe");
  expect(headers["content-security-policy"]).toBeUndefined();
  expect(headers["x-frame-options"]).toBe("DENY");
});

test("o build não viola a CSP, nem no cadastro", async ({ page }) => {
  await page.addInitScript(() => {
    const violations: string[] = [];
    Object.assign(window, { violations });
    document.addEventListener("securitypolicyviolation", (event) => {
      violations.push(`${event.violatedDirective} ${event.blockedURI}`);
    });
  });
  await page.context().addCookies([{ name: "sigp_theme", value: "dark", url: django }]);

  await page.goto(`${django}/tarefas`);

  await expect(page).toHaveURL(/\/entrar\?next=%2Ftarefas$/);
  await expect(page.getByRole("heading", { level: 1, name: "Entrar" })).toBeVisible();
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(17, 14, 12)");
  await page.getByRole("button", { name: "Usar tema claro" }).click();
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(253, 247, 218)");
  await expectAccessible(page);
  await page.getByRole("link", { name: "Criar conta" }).click();
  await fillSignup(page, uniqueEmail());
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Criar conta" }).click();
  await page.getByRole("link", { name: "Continuar" }).click();
  await expect(page.getByRole("heading", { name: "Escolha suas seções" })).toBeVisible();
  await page.getByRole("button", { name: /^Compras / }).click();
  await page.getByRole("button", { name: "Concluir" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /^Olá, / })).toBeVisible();
  await page.goto(`${django}/nao-existe`);
  await expect(page.getByRole("heading", { name: "Página não encontrada" })).toBeVisible();

  expect(
    await page.evaluate(() => (window as unknown as { violations: string[] }).violations),
  ).toEqual([]);
});
