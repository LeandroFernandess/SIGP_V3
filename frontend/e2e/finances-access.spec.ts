/* CA-24.1: para uma conta comum, a seção Finanças não existe. */
import { expect, test } from "@playwright/test";

import { checkScreen, createAccount, expectMenu } from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

test("conta comum não vê Finanças nem chega à API (CA-24.1)", async ({ page }) => {
  await createAccount(page, { onboard: false });
  await page.goto("/boas-vindas/secoes");
  const cards = page.getByRole("list", { name: "Seções disponíveis" }).getByRole("button");
  await expect(cards).toHaveCount(11);
  await expect(page.getByRole("button", { name: /^Finanças/ })).toHaveCount(0);
  await page.getByRole("button", { name: "Concluir" }).click();

  await expectMenu(page, ["Início", "Configurações"]);
  await page.goto("/financas");
  await checkScreen(page, "Página não encontrada");
  const paths = ["summary/", "accounts/", "transactions/", "bills/", "installments/"];
  for (const path of [...paths, "investments/", "loans/"]) {
    const response = await page.request.get(`/api/v1/finances/${path}`);
    expect(response.status(), path).toBe(404);
  }
});
