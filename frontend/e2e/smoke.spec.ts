import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("a SPA abre e mostra /entrar", async ({ page }) => {
  await page.goto("/");

  await expect(page).toHaveURL(/\/entrar$/);
  await expect(page.getByRole("heading", { level: 1, name: "Entrar" })).toBeVisible();
});

test("/entrar não tem violações graves de acessibilidade", async ({ page }) => {
  await page.goto("/entrar");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();

  const { violations } = await new AxeBuilder({ page }).analyze();

  expect(violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);
});

test("o Django responde na mesma origem da SPA", async ({ request }) => {
  const health = await request.get("/health/");

  expect(health.status()).toBe(200);
  expect(await health.json()).toEqual({ status: "ok" });
});
