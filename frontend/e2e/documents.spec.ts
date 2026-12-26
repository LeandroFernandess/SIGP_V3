/*
 * Documentos (RF11): a jornada J7 (enviar, ver, baixar pelo endpoint protegido),
 * CA-SEC.6, o filtro e a busca, a substituição do arquivo e o cartão do Início.
 */
import { readFileSync } from "node:fs";

import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import {
  checkScreen,
  closeActiveTab,
  createAccount,
  expectTabs,
  panel,
  setAccountTheme,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const TITLE = "Documentos";
const FORM = /documento$/i;
const MEGABYTE = 1024 * 1024;

const PDF = Buffer.from("%PDF-1.7\n1 0 obj<<>>endobj\n%%EOF\n");
// PNG de 2 × 2 px: passa na conferência do conteúdo (assinatura e Pillow).
const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGM8oaHBwMDAxMDAwMDAAAAN6gEcJJUQNAAAAABJRU5ErkJggg==",
  "base64",
);

const file = (name: string, mimeType: string, buffer: Buffer) => ({ name, mimeType, buffer });

const button = (page: Page, name: string | RegExp) =>
  panel(page).getByRole("button", { name, exact: typeof name === "string" });
const form = (page: Page) => panel(page).getByRole("form", { name: FORM });
const field = (page: Page, label: string | RegExp) => form(page).getByLabel(label);
const chooseFile = (page: Page, chosen: ReturnType<typeof file>) =>
  field(page, "Escolher arquivo").setInputFiles(chosen);
const download = (page: Page, name: string) =>
  panel(page).getByRole("link", { name: `Baixar ${name}`, exact: true });

/** A linha (tabela) ou o cartão (celular) do documento, pelo botão de editar. */
const entry = (page: Page, name: string) =>
  panel(page)
    .locator("tr, li")
    .filter({ has: page.getByRole("button", { name: `Editar ${name}`, exact: true }) });

const checkState = async (page: Page) => {
  await expectNoOverflow(page);
  await expectAccessible(page);
};

const expectOrder = (page: Page, names: string[]) =>
  expect
    .poll(() =>
      panel(page)
        .getByRole("button", { name: /^Editar / })
        .evaluateAll((buttons) =>
          buttons.map((item) => item.getAttribute("aria-label")?.slice("Editar ".length)),
        ),
    )
    .toEqual(names);

/** Envio direto pela API, como dado de partida. */
async function seed(
  page: Page,
  name: string,
  category: string,
  chosen: ReturnType<typeof file>,
): Promise<number> {
  const cookies = await page.context().cookies();
  const response = await page.request.post("/api/v1/documents/", {
    headers: { "X-CSRFToken": cookies.find((item) => item.name === "csrftoken")?.value ?? "" },
    multipart: { name, category, file: chosen },
  });
  expect(response.status(), await response.text()).toBe(201);
  return ((await response.json()) as { id: number }).id;
}

/** Clica em "Baixar" e devolve o nome sugerido e os bytes recebidos. */
async function saveDownload(page: Page, name: string) {
  const pending = page.waitForEvent("download");
  await download(page, name).click();
  const received = await pending;
  return { filename: received.suggestedFilename(), bytes: readFileSync(await received.path()) };
}

test("J7: enviar um documento, ver na lista e baixar pelo endpoint protegido (CA-SEC.6)", async ({
  page,
}) => {
  await createAccount(page, { sections: ["documents"] });
  await page.goto("/documentos");
  await checkScreen(page, TITLE);
  await expect(panel(page).getByRole("heading", { name: "Nenhum documento ainda" })).toBeVisible();

  const posts: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "POST" && request.url().includes("/api/v1/documents/")) {
      posts.push(request.url());
    }
  });
  await button(page, "Novo documento").click();
  await expect(field(page, /^Nome/)).toBeFocused();
  await field(page, /^Nome/).fill("Contrato de aluguel");
  await field(page, "Categoria").selectOption("property");
  await field(page, "Descrição").fill("Assinado em cartório");

  // Tipo e tamanho avisados antes do envio (CA-11.1).
  await chooseFile(page, file("logo.svg", "image/svg+xml", Buffer.from("<svg/>")));
  await expect(form(page).getByText(/Tipo de arquivo não aceito/)).toBeVisible();
  await checkState(page);
  await chooseFile(
    page,
    file("grande.pdf", "application/pdf", Buffer.concat([PDF, Buffer.alloc(11 * MEGABYTE)])),
  );
  await expect(form(page).getByText("O arquivo deve ter no máximo 10 MB.")).toBeVisible();
  await button(page, "Salvar").click();
  await expect(field(page, "Escolher arquivo")).toBeFocused();
  expect(posts).toEqual([]);
  await checkState(page);

  const original = "Contrato assinado – João.pdf";
  await chooseFile(page, file(original, "application/pdf", PDF));
  await expect(form(page).getByText(`${original} (1 KB)`)).toBeVisible();
  await button(page, "Salvar").click();
  await expect(page.getByText("Documento enviado.")).toBeVisible();

  const row = entry(page, "Contrato de aluguel");
  await expect(row.getByRole("img", { name: "PDF" })).toBeVisible();
  await expect(row.getByText("Imóvel")).toBeVisible();
  await expect(row.getByText(original)).toBeVisible();
  await expect(row.getByText("1 KB")).toBeVisible();
  await expect(button(page, "Novo documento")).toBeFocused();
  await checkState(page);

  const received = await saveDownload(page, "Contrato de aluguel");
  expect(received.filename).toBe(original);
  expect(received.bytes.equals(PDF)).toBe(true);
  // O download não tira a pessoa da tela.
  await expect(page).toHaveURL(/\/documentos$/);

  // Editar os dados e substituir o arquivo.
  await button(page, "Editar Contrato de aluguel").click();
  await expect(form(page).getByText(`Arquivo atual: ${original} (1 KB)`)).toBeVisible();
  await field(page, /^Nome/).fill("Contrato renovado");
  await chooseFile(page, file("foto do contrato.png", "image/png", PNG));
  await checkState(page);
  await button(page, "Salvar").click();
  await expect(page.getByText("Documento salvo.")).toBeVisible();
  const renewed = entry(page, "Contrato renovado");
  await expect(renewed.getByRole("img", { name: "Imagem" })).toBeVisible();
  await expect(renewed.getByText("foto do contrato.png")).toBeVisible();
  const replaced = await saveDownload(page, "Contrato renovado");
  expect(replaced.filename).toBe("foto do contrato.png");
  expect(replaced.bytes.equals(PNG)).toBe(true);

  await button(page, "Excluir Contrato renovado").click();
  const dialog = page.getByRole("dialog", { name: "Excluir documento?" });
  await expect(dialog).toContainText("o arquivo serão apagados");
  await checkState(page);
  await dialog.getByRole("button", { name: "Excluir" }).click();
  await expect(page.getByText("Documento excluído.")).toBeVisible();
  await expect(panel(page).getByRole("heading", { name: "Nenhum documento ainda" })).toBeVisible();
  await expect(button(page, "Novo documento")).toBeFocused();
  await checkState(page);
});

test("Documentos: filtro por categoria, busca por nome, cartão do Início e acesso", async ({
  page,
  browser,
  baseURL,
}) => {
  await createAccount(page, { sections: ["documents"] });
  const rent = await seed(page, "Contrato de aluguel", "property", file("a.pdf", "a/b", PDF));
  await seed(page, "IPVA do carro", "vehicle", file("ipva.csv", "text/csv", Buffer.from("a;b\n")));
  // Nome e arquivo longos, sem espaços, não criam rolagem horizontal.
  await seed(page, "Escritura".repeat(20), "other", file(`${"x".repeat(150)}.pdf`, "a/b", PDF));
  await page.goto("/documentos");
  await expectOrder(page, ["Escritura".repeat(20), "IPVA do carro", "Contrato de aluguel"]);
  await expect(entry(page, "IPVA do carro").getByRole("img", { name: "Planilha" })).toBeVisible();
  await checkState(page);

  const category = panel(page).getByLabel("Categoria");
  await expect(category.locator("option")).toHaveText([
    "Todas",
    "Pessoal",
    "Profissional",
    "Governo",
    "Imóvel",
    "Veículo",
    "Financeiro",
    "Saúde",
    "Educação",
    "Outros",
  ]);
  await category.selectOption({ label: "Imóvel" });
  await expectOrder(page, ["Contrato de aluguel"]);
  await category.selectOption("");

  const search = panel(page).getByRole("searchbox", { name: "Buscar por nome" });
  await search.fill("ipVA");
  await search.press("Enter");
  await expectOrder(page, ["IPVA do carro"]);
  await category.selectOption({ label: "Imóvel" });
  await expect(panel(page).getByText("Nenhum documento encontrado.")).toBeVisible();
  await checkState(page);
  await category.selectOption("");
  await search.fill("");
  await expectOrder(page, ["Escritura".repeat(20), "IPVA do carro", "Contrato de aluguel"]);

  await page.goto("/");
  const card = panel(page)
    .getByRole("list", { name: "Resumo das seções" })
    .getByRole("link", { name: /^Documentos/ });
  await expect(card).toContainText("3 documentos");
  await checkState(page);
  await card.click();
  await expect(page).toHaveURL(/\/documentos$/);
  await checkScreen(page, TITLE);

  // Sem sessão, o endereço do arquivo não entrega nada; outra pessoa não o vê.
  const path = `/api/v1/documents/${rent}/download/`;
  const anonymous = await browser.newContext({ baseURL });
  const refused = await anonymous.request.get(path);
  expect(refused.status()).toBe(401);
  expect((await refused.body()).includes(PDF)).toBe(false);
  await anonymous.close();

  const stranger = await browser.newContext({ baseURL });
  const other = await stranger.newPage();
  await createAccount(other, { sections: ["documents"] });
  expect((await other.request.get(path)).status()).toBe(404);
  await stranger.close();

  const own = await page.request.get(path);
  expect(own.status()).toBe(200);
  expect(own.headers()["x-content-type-options"]).toBe("nosniff");
  expect(own.headers()["cache-control"]).toBe("private, no-store");
  expect(own.headers()["content-disposition"]).toContain("attachment");
});

test("Documentos: fechar a guia com o formulário alterado pede confirmação", async ({ page }) => {
  await createAccount(page, { sections: ["documents"] });
  await page.goto("/documentos");
  await button(page, "Novo documento").click();
  await chooseFile(page, file("ainda-nao-salvo.pdf", "application/pdf", PDF));
  await expectTabs(page, ["Início", TITLE]);

  await closeActiveTab(page);

  const dialog = page.getByRole("dialog", { name: "Fechar a guia?" });
  await expect(dialog).toBeVisible();
  await checkState(page);
  await dialog.getByRole("button", { name: "Cancelar" }).click();
  await expect(form(page).getByText("ainda-nao-salvo.pdf (1 KB)")).toBeVisible();
});

test("tema escuro: Documentos com registros e formulário, sem violações", async ({ page }) => {
  await createAccount(page, { sections: ["documents"] });
  await seed(page, "Carteira", "personal", file("carteira.png", "image/png", PNG));
  await seed(page, "Currículo", "professional", file("cv.pdf", "application/pdf", PDF));
  await setAccountTheme(page, "dark");

  await page.goto("/documentos");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(button(page, "Editar Carteira")).toBeVisible();
  await checkScreen(page, TITLE);
  await button(page, "Editar Carteira").click();
  await chooseFile(page, file("errado.svg", "image/svg+xml", Buffer.from("<svg/>")));
  await checkState(page);
});
