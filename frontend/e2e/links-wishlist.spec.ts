/*
 * Links úteis e Lista de desejos: CA-SEC.6 nas duas telas, o link em nova aba
 * (RF12), a soma em reais (CA-14.1), os cartões do Início e o formulário
 * alterado ao fechar a guia (RF18.6).
 */
import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import {
  checkScreen,
  closeActiveTab,
  createAccount,
  expectTabs,
  panel,
  postApi,
  setAccountTheme,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const LINKS = "Links úteis";
const WISHES = "Lista de desejos";

async function seed(page: Page, path: string, rows: object[]) {
  for (const row of rows) {
    const response = await postApi(page, path, row);
    expect(response.status(), await response.text()).toBe(201);
  }
}

const checkState = async (page: Page) => {
  await expectNoOverflow(page);
  await expectAccessible(page);
};

const button = (page: Page, name: string | RegExp) =>
  panel(page).getByRole("button", { name, exact: typeof name === "string" });

const field = (page: Page, form: RegExp, label: string | RegExp) =>
  panel(page).getByRole("form", { name: form }).getByLabel(label);

/** Os títulos à vista, na ordem, pelo nome do botão de editar de cada linha. */
const expectOrder = (page: Page, titles: string[]) =>
  expect
    .poll(() =>
      panel(page)
        .getByRole("button", { name: /^Editar / })
        .evaluateAll((buttons) =>
          buttons.map((item) => item.getAttribute("aria-label")?.slice("Editar ".length)),
        ),
    )
    .toEqual(titles);

const LINK_FORM = /link$/;
const WISH_FORM = /desejo$/;

test("Links: criar, abrir em nova aba, filtrar, editar e excluir (CA-SEC.6)", async ({
  page,
  baseURL,
}) => {
  // Um endereço do próprio app: a nova aba abre sem sair para a rede.
  const target = `${baseURL}/privacidade`;
  await createAccount(page, { sections: ["bookmarks"] });
  await page.goto("/links");
  await checkScreen(page, LINKS);
  await expect(panel(page).getByRole("heading", { name: "Nenhum link ainda" })).toBeVisible();

  await button(page, "Novo link").click();
  await expect(field(page, LINK_FORM, /^Título/)).toBeFocused();
  await field(page, LINK_FORM, /^Título/).fill("Política do SIGP");
  // CA-12.1: a API recusa e a mensagem fica no campo.
  await field(page, LINK_FORM, /^Endereço/).fill("javascript:alert(1)");
  await button(page, "Salvar").click();
  await expect(field(page, LINK_FORM, /^Endereço/)).toHaveAttribute("aria-invalid", "true");
  await expect(panel(page).getByText(/começando com http:\/\/ ou https:\/\//)).toBeVisible();
  await expect(field(page, LINK_FORM, /^Endereço/)).toBeFocused();
  await checkState(page);
  await field(page, LINK_FORM, /^Endereço/).fill(target);
  await field(page, LINK_FORM, "Categoria").selectOption("studies");
  await field(page, LINK_FORM, "Descrição").fill("Como os dados são tratados");
  await button(page, "Salvar").click();
  await expect(page.getByText("Link criado.")).toBeVisible();

  const link = panel(page).getByRole("link", { name: /Política do SIGP/ });
  await expect(link).toHaveAttribute("href", target);
  await expect(link).toHaveAttribute("target", "_blank");
  await expect(link).toHaveAttribute("rel", "noopener noreferrer");
  const popupPromise = page.waitForEvent("popup");
  await link.click();
  const popup = await popupPromise;
  await popup.waitForLoadState();
  expect(popup.url()).toBe(target);
  // `noopener`: a página aberta não alcança a do SIGP.
  expect(await popup.evaluate(() => window.opener === null)).toBe(true);
  await popup.close();
  await expect(page).toHaveURL(/\/links$/);

  // Título e endereço longos, sem espaços, não criam rolagem horizontal.
  await seed(page, "/api/v1/bookmarks/", [
    {
      title: "Relatorio".repeat(20),
      url: `https://example.com/${"caminho".repeat(40)}`,
      category: "work",
    },
  ]);
  await page.reload();
  await expect(button(page, /^Editar Relatorio/)).toBeVisible();
  await checkState(page);

  await panel(page).getByLabel("Categoria").selectOption("studies");
  await expectOrder(page, ["Política do SIGP"]);
  await panel(page).getByLabel("Categoria").selectOption("videos");
  await expect(panel(page).getByText("Nenhum link nessa categoria.")).toBeVisible();
  await checkState(page);
  await panel(page).getByLabel("Categoria").selectOption("");

  await button(page, "Editar Política do SIGP").click();
  await expect(field(page, LINK_FORM, /^Endereço/)).toHaveValue(target);
  await field(page, LINK_FORM, /^Título/).fill("Privacidade");
  await button(page, "Salvar").click();
  await expect(page.getByText("Link salvo.")).toBeVisible();
  await expect(button(page, "Editar Privacidade")).toBeFocused();

  await button(page, "Excluir Privacidade").click();
  const dialog = page.getByRole("dialog", { name: "Excluir link?" });
  await expect(dialog).toBeVisible();
  await checkState(page);
  await dialog.getByRole("button", { name: "Excluir" }).click();
  await expect(page.getByText("Link excluído.")).toBeVisible();
  await expect(button(page, "Editar Privacidade")).toHaveCount(0);
  await expect(button(page, "Novo link")).toBeFocused();
  await checkState(page);
});

test("Desejos: preço em pt-BR, soma em reais, ordem, editar e excluir (CA-SEC.6, CA-14.1)", async ({
  page,
}) => {
  await createAccount(page, { sections: ["wishlist"] });
  await page.goto("/desejos");
  await checkScreen(page, WISHES);
  await expect(panel(page).getByRole("heading", { name: "Nenhum desejo ainda" })).toBeVisible();

  await button(page, "Novo desejo").click();
  await field(page, WISH_FORM, /^Título/).fill("Bicicleta");
  await field(page, WISH_FORM, /^Preço estimado/).fill("12.50");
  await button(page, "Salvar").click();
  await expect(panel(page).getByText("Informe um valor como 1.234,56.")).toBeVisible();
  await checkState(page);
  // CA-14.1: o negativo é recusado pela API, no campo.
  await field(page, WISH_FORM, /^Preço estimado/).fill("-10");
  await button(page, "Salvar").click();
  await expect(field(page, WISH_FORM, /^Preço estimado/)).toHaveAttribute("aria-invalid", "true");
  await expect(panel(page).getByText(/maior ou igual a 0/)).toBeVisible();
  await checkState(page);
  await field(page, WISH_FORM, /^Preço estimado/).fill("1.234,56");
  await field(page, WISH_FORM, "Prioridade").selectOption({ label: "Alta" });
  await field(page, WISH_FORM, "Link").fill("https://example.com/bicicleta");
  await button(page, "Salvar").click();
  await expect(page.getByText("Desejo criado.")).toBeVisible();

  const total = panel(page).getByRole("region", { name: "Soma dos preços" });
  await expect(total).toContainText("R$ 1.234,56");
  await expect(total).toContainText("1 de 1 item com preço");
  const link = panel(page).getByRole("link", { name: /Abrir link de Bicicleta/ });
  await expect(link).toHaveAttribute("target", "_blank");
  await expect(link).toHaveAttribute("rel", "noopener noreferrer");

  await seed(page, "/api/v1/wishlist/", [
    { title: "Abajur", estimated_price: "80.00", priority: 3 },
    { title: "Curso".repeat(30), priority: 2 },
  ]);
  await page.reload();
  await expect(total).toContainText("R$ 1.314,56");
  await expect(total).toContainText("2 de 3 itens com preço");
  await expectOrder(page, ["Bicicleta", "Curso".repeat(30), "Abajur"]);
  await checkState(page);
  await panel(page).getByLabel("Ordenar por").selectOption({ label: "Menor preço" });
  await expectOrder(page, ["Abajur", "Bicicleta", "Curso".repeat(30)]);
  await panel(page).getByLabel("Ordenar por").selectOption({ label: "Maior preço" });
  await expectOrder(page, ["Bicicleta", "Abajur", "Curso".repeat(30)]);

  await button(page, "Editar Abajur").click();
  await expect(field(page, WISH_FORM, /^Preço estimado/)).toHaveValue("80,00");
  await field(page, WISH_FORM, /^Preço estimado/).fill("1500");
  await button(page, "Salvar").click();
  await expect(page.getByText("Desejo salvo.")).toBeVisible();
  await expect(total).toContainText("R$ 2.734,56");
  await expectOrder(page, ["Abajur", "Bicicleta", "Curso".repeat(30)]);

  await button(page, "Excluir Abajur").click();
  const dialog = page.getByRole("dialog", { name: "Excluir desejo?" });
  await expect(dialog).toBeVisible();
  await checkState(page);
  await dialog.getByRole("button", { name: "Excluir" }).click();
  await expect(page.getByText("Desejo excluído.")).toBeVisible();
  await expect(total).toContainText("R$ 1.234,56");
  await expect(button(page, "Novo desejo")).toBeFocused();
  await checkState(page);
});

test("Início: os cartões novos levam às seções", async ({ page }) => {
  await createAccount(page, { sections: ["bookmarks", "wishlist"] });
  await seed(page, "/api/v1/bookmarks/", [{ title: "Um", url: "https://example.com" }]);
  await seed(page, "/api/v1/wishlist/", [{ title: "Um" }, { title: "Dois" }]);
  await page.goto("/");

  const cards = panel(page).getByRole("list", { name: "Resumo das seções" }).getByRole("link");
  await expect(cards).toHaveCount(2);
  const links = cards.filter({ hasText: LINKS });
  const wishes = cards.filter({ hasText: WISHES });
  await expect(links).toContainText("1 link");
  await expect(wishes).toContainText("2 itens");
  await checkState(page);

  await links.click();
  await expect(page).toHaveURL(/\/links$/);
  await checkScreen(page, LINKS);
  await page.goBack();
  await wishes.click();
  await expect(page).toHaveURL(/\/desejos$/);
  await checkScreen(page, WISHES);
});

for (const screen of [
  { section: "bookmarks", path: "/links", title: LINKS, open: "Novo link", form: LINK_FORM },
  { section: "wishlist", path: "/desejos", title: WISHES, open: "Novo desejo", form: WISH_FORM },
]) {
  test(`${screen.title}: fechar a guia com o formulário alterado pede confirmação`, async ({
    page,
  }) => {
    await createAccount(page, { sections: [screen.section] });
    await page.goto(screen.path);
    await button(page, screen.open).click();
    await field(page, screen.form, /^Título/).fill("Ainda não salvo");
    await expectTabs(page, ["Início", screen.title]);

    await closeActiveTab(page);

    const dialog = page.getByRole("dialog", { name: "Fechar a guia?" });
    await expect(dialog).toBeVisible();
    await checkState(page);
    await dialog.getByRole("button", { name: "Cancelar" }).click();
    await expect(field(page, screen.form, /^Título/)).toHaveValue("Ainda não salvo");
  });
}

test("tema escuro: Links e Desejos com registros, sem violações", async ({ page }) => {
  await createAccount(page, { sections: ["bookmarks", "wishlist"] });
  await seed(page, "/api/v1/bookmarks/", [
    { title: "Banco", url: "https://example.com", category: "work", description: "Extrato" },
  ]);
  await seed(page, "/api/v1/wishlist/", [
    { title: "Fone", estimated_price: "299.90", priority: 1, link: "https://example.com/fone" },
    { title: "Livro" },
  ]);
  await setAccountTheme(page, "dark");

  for (const [path, heading] of [
    ["/links", LINKS],
    ["/desejos", WISHES],
  ] as const) {
    await page.goto(path);
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await expect(
      panel(page)
        .getByRole("button", { name: /^Editar / })
        .first(),
    ).toBeVisible();
    await checkScreen(page, heading);
  }
});
