/*
 * Exames médicos e controles (RF10): registrar o exame com o laudo e os resultados,
 * o histórico em gráfico, as duas comparações, abrir e baixar o laudo e excluir
 * (CA-SEC.6), nas três larguras e no tema escuro.
 */
import { readFileSync } from "node:fs";

import { expect, test, type Locator, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import { checkScreen, createAccount, panel, setAccountTheme } from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const TITLE = "Exames médicos e controles";

const PDF = Buffer.from("%PDF-1.7\n1 0 obj<<>>endobj\n%%EOF\n");
// PNG de 2 × 2 px: passa na conferência do conteúdo (assinatura e Pillow).
const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGM8oaHBwMDAxMDAwMDAAAAN6gEcJJUQNAAAAABJRU5ErkJggg==",
  "base64",
);

const button = (page: Page, name: string | RegExp) =>
  panel(page).getByRole("button", { name, exact: typeof name === "string" });
const form = (page: Page) => panel(page).getByRole("form", { name: /^(Novo|Editar) exame$/ });
const field = (page: Page, label: string | RegExp) => form(page).getByLabel(label);
const result = (page: Page, number: number) =>
  form(page).getByRole("group", { name: `Resultado ${number}`, exact: true });
/** Uma das visões da tela (guias de dentro, não as do app). */
const view = async (page: Page, name: string) => {
  const tab = page.getByRole("tab", { name, exact: true });
  await tab.click();
  await expect(tab).toHaveAttribute("aria-selected", "true");
};

/** A linha (tabela) ou o cartão (celular) do exame, pelo botão de editar. */
const entry = (page: Page, name: string) =>
  panel(page)
    .locator("tr, li")
    .filter({ has: page.getByRole("button", { name: `Editar ${name}`, exact: true }) });

/** A linha ou o cartão de uma tabela de comparação ou de histórico que tem o texto. */
const line = (scope: Locator, text: string | RegExp) =>
  scope.locator("tbody tr:visible, ul[aria-label] > li:visible").filter({ hasText: text });

const checkState = async (page: Page) => {
  await expectNoOverflow(page);
  await expectAccessible(page);
};

interface Typed {
  marker: string;
  value: string;
  unit: string;
  min?: string;
  max?: string;
}

async function addResult(page: Page, number: number, typed: Typed) {
  await button(page, "Adicionar resultado").click();
  const row = result(page, number);
  await expect(row.getByLabel(/^Marcador/)).toBeFocused();
  await row.getByLabel(/^Marcador/).fill(typed.marker);
  await row.getByLabel(/^Valor/).fill(typed.value);
  await row.getByLabel(/^Unidade/).fill(typed.unit);
  await row.getByLabel(/^Referência mínima/).fill(typed.min ?? "");
  await row.getByLabel(/^Referência máxima/).fill(typed.max ?? "");
}

/** Registro direto pela API, como dado de partida. */
async function seed(
  page: Page,
  exam: { name: string; collected_on: string; specialty?: string; lab?: string },
  results: object[],
): Promise<number> {
  const cookies = await page.context().cookies();
  const response = await page.request.post("/api/v1/health/exams/", {
    headers: { "X-CSRFToken": cookies.find((item) => item.name === "csrftoken")?.value ?? "" },
    multipart: {
      ...exam,
      results: JSON.stringify(results),
      report_file: { name: "laudo.pdf", mimeType: "application/pdf", buffer: PDF },
    },
  });
  expect(response.status(), await response.text()).toBe(201);
  return ((await response.json()) as { id: number }).id;
}

const glucose = (value: string) => ({
  marker: "Glicose",
  value,
  unit: "mg/dL",
  reference_min: "70",
  reference_max: "99",
});

test("RF10: registrar, ver o histórico, comparar, editar e excluir um exame", async ({ page }) => {
  await createAccount(page, { sections: ["health"] });
  await page.goto("/exames");
  await checkScreen(page, TITLE);
  await expect(panel(page).getByRole("heading", { name: "Nenhum exame ainda" })).toBeVisible();

  // O primeiro exame, pela tela.
  await button(page, "Novo exame").first().click();
  await expect(field(page, /^Data da coleta/)).toBeFocused();
  await field(page, /^Data da coleta/).fill("2025-03-10");
  await field(page, /^Nome do exame/).fill("Check-up 2025");
  await field(page, /^Especialidade/).fill("Cardiologia");
  await field(page, /^Laboratório/).fill("Laboratório Central");
  const original = "Laudo de março – João.pdf";
  await field(page, "Escolher arquivo").setInputFiles({
    name: original,
    mimeType: "application/pdf",
    buffer: PDF,
  });
  await addResult(page, 1, {
    marker: "Glicose",
    value: "92",
    unit: "mg/dL",
    min: "70",
    max: "99",
  });
  await addResult(page, 2, { marker: "Colesterol", value: "210,5", unit: "mg/dL", max: "190" });
  await checkState(page);

  // A conferência local aponta o campo e não envia.
  await result(page, 1)
    .getByLabel(/^Valor/)
    .fill("noventa");
  await button(page, "Salvar").click();
  await expect(result(page, 1).getByText(/Digite um número/)).toBeVisible();
  await expect(result(page, 1).getByLabel(/^Valor/)).toBeFocused();
  await checkState(page);
  await result(page, 1)
    .getByLabel(/^Valor/)
    .fill("92");
  await button(page, "Salvar").click();
  await expect(page.getByText("Exame registrado.")).toBeVisible();

  const first = entry(page, "Check-up 2025");
  await expect(first.getByText("10/03/2025")).toBeVisible();
  await expect(first.getByText("Cardiologia · Laboratório Central")).toBeVisible();
  await expect(first.getByText("2 resultados")).toBeVisible();
  await expect(first.getByText("1 fora da faixa")).toBeVisible();
  // A data inteira cabe no filtro, e editar e excluir ficam lado a lado.
  const from = panel(page).getByRole("group", { name: "Período", exact: true }).getByLabel("De");
  expect((await from.boundingBox())?.width).toBeGreaterThanOrEqual(130);
  const edit = await button(page, "Editar Check-up 2025").boundingBox();
  const erase = await button(page, "Excluir Check-up 2025").boundingBox();
  expect(erase?.y).toBe(edit?.y);
  const open = panel(page).getByRole("link", { name: "Abrir laudo de Check-up 2025" });
  expect((await open.boundingBox())?.height).toBeLessThanOrEqual(46);
  await first.getByText("Ver resultados de Check-up 2025").click();
  const high = first.locator("li").filter({ hasText: "Colesterol" });
  await expect(high).toContainText("210,5 mg/dL");
  await expect(high).toContainText("Referência: até 190");
  await expect(high.getByText("Acima")).toBeVisible();
  await expect(high.getByText("Acima").locator("svg")).toBeVisible();
  await checkState(page);

  // O segundo, com o marcador sugerido pelo que já existe.
  await button(page, "Novo exame").click();
  await field(page, /^Data da coleta/).fill("2026-03-10");
  await field(page, /^Nome do exame/).fill("Check-up 2026");
  await field(page, "Escolher arquivo").setInputFiles({
    name: "foto do laudo.png",
    mimeType: "image/png",
    buffer: PNG,
  });
  await button(page, "Adicionar resultado").click();
  const marker = result(page, 1).getByLabel(/^Marcador/);
  await marker.pressSequentially("gli");
  const listId = await marker.getAttribute("list");
  const suggestions = page.locator(`datalist[id="${listId}"] option`);
  await expect(suggestions).toHaveCount(1);
  await expect(suggestions).toHaveAttribute("value", "Glicose");
  await marker.fill("Glicose");
  await result(page, 1)
    .getByLabel(/^Valor/)
    .fill("110");
  await result(page, 1)
    .getByLabel(/^Unidade/)
    .fill("mg/dL");
  await result(page, 1)
    .getByLabel(/^Referência mínima/)
    .fill("70");
  await result(page, 1)
    .getByLabel(/^Referência máxima/)
    .fill("99");
  await button(page, "Salvar").click();
  await expect(page.getByText("Exame registrado.").last()).toBeVisible();
  await expect(entry(page, "Check-up 2026").getByText("1 fora da faixa")).toBeVisible();

  await seed(page, { name: "Retorno", collected_on: "2026-06-10" }, [glucose("100")]);
  await page.reload();

  // Abrir (inline, em guia nova) e baixar o laudo.
  const popup = page.context().waitForEvent("page");
  await panel(page).getByRole("link", { name: "Abrir laudo de Check-up 2026" }).click();
  const opened = await popup;
  await expect(opened.locator("img")).toBeVisible();
  expect(opened.url()).toMatch(/\/api\/v1\/health\/exams\/\d+\/report\/\?inline=1$/);
  await opened.close();

  const pending = page.waitForEvent("download");
  await panel(page).getByRole("link", { name: "Baixar Check-up 2025" }).click();
  const received = await pending;
  expect(received.suggestedFilename()).toBe(original);
  expect(readFileSync(await received.path()).equals(PDF)).toBe(true);
  await expect(page).toHaveURL(/\/exames$/);

  // Histórico do marcador, pelo nome na lista.
  const second = entry(page, "Check-up 2026");
  await second.getByText("Ver resultados de Check-up 2026").click();
  await second.getByRole("link", { name: "Glicose" }).click();
  await expect(page).toHaveURL(/\/exames\?ver=historico&marcador=\d+$/);
  await expect(panel(page).getByRole("heading", { level: 2, name: "Glicose" })).toBeVisible();
  const chart = panel(page).getByRole("img", { name: /^Gráfico de Glicose em mg\/dL: 3 medições/ });
  await expect(chart).toBeVisible();
  await expect(chart.locator("[data-part=faixa]")).toBeAttached();
  await expect(chart.locator("[data-shape=diamond]")).toHaveCount(2);
  const values = panel(page).getByRole("region", { name: "Em mg/dL" });
  await expect(line(values, "10/03/2025")).toContainText("92 mg/dL");
  await expect(line(values, "10/03/2026")).toContainText("Acima");
  await checkState(page);

  const period = panel(page).getByRole("group", { name: "Período", exact: true });
  await period.getByLabel("De").fill("2026-01-01");
  await expect(
    panel(page).getByRole("img", { name: /^Gráfico de Glicose em mg\/dL: 2 medições/ }),
  ).toBeVisible();
  await period.getByRole("button", { name: "Tudo" }).click();
  await expect(chart).toBeVisible();

  // O voltar do navegador retorna à lista; o ponto do gráfico abre o exame.
  await page.goBack();
  await expect(page).toHaveURL(/\/exames$/);
  await expect(button(page, "Novo exame")).toBeVisible();
  await page.goForward();
  await chart.locator("[data-shape=diamond]").first().click({ force: true });
  await expect(field(page, /^Nome do exame/)).toHaveValue("Check-up 2026");
  await button(page, "Cancelar").click();

  // Comparar dois exames (CA-10.6).
  await view(page, "Comparar exames");
  await panel(page).getByLabel("Exame A").selectOption({ label: "10/03/2025 · Check-up 2025" });
  await panel(page).getByLabel("Exame B").selectOption({ label: "10/03/2026 · Check-up 2026" });
  const compared = line(panel(page), "Glicose");
  await expect(compared).toContainText("+18 mg/dL");
  await expect(compared).toContainText("+19,6%");
  await expect(line(panel(page), "Colesterol")).toContainText("—");
  await checkState(page);
  await panel(page).getByLabel("Exame B").selectOption({ label: "10/03/2025 · Check-up 2025" });
  await expect(panel(page).getByText("Escolha dois exames diferentes.")).toBeVisible();

  // Comparar dois períodos.
  await view(page, "Comparar períodos");
  for (const [name, year] of [
    ["Período 1", "2025"],
    ["Período 2", "2026"],
  ] as const) {
    const group = panel(page).getByRole("group", { name });
    await group.getByLabel("De").fill(`${year}-01-01`);
    await group.getByLabel("Até").fill(`${year}-12-31`);
  }
  const summary = line(panel(page), "Glicose");
  await expect(summary).toContainText("Média92");
  await expect(summary).toContainText("Média105");
  await expect(summary).toContainText("Mínimo100");
  await expect(summary).toContainText("Máximo110");
  await checkState(page);
  await panel(page).getByRole("checkbox", { name: "Glicose" }).uncheck();
  await expect(line(panel(page), "Glicose")).toHaveCount(0);

  // Editar um resultado.
  await view(page, "Exames");
  await button(page, "Editar Check-up 2026").click();
  await expect(form(page).getByText("Arquivo atual: foto do laudo.png (1 KB)")).toBeVisible();
  await expect(result(page, 1).getByLabel(/^Valor/)).toHaveValue("110");
  await result(page, 1)
    .getByLabel(/^Valor/)
    .fill("95");
  await checkState(page);
  await button(page, "Salvar").click();
  await expect(page.getByText("Exame salvo.")).toBeVisible();
  await expect(entry(page, "Check-up 2026").getByText("1 fora da faixa")).toHaveCount(0);

  // Excluir, com confirmação.
  await button(page, "Excluir Check-up 2025").click();
  const dialog = page.getByRole("dialog", { name: "Excluir exame?" });
  await expect(dialog).toContainText("o laudo serão apagados");
  await checkState(page);
  await dialog.getByRole("button", { name: "Excluir" }).click();
  await expect(page.getByText("Exame excluído.")).toBeVisible();
  await expect(entry(page, "Check-up 2025")).toHaveCount(0);
  await expect(button(page, "Novo exame")).toBeFocused();
  await checkState(page);

  // O Início resume o último exame.
  await page.goto("/");
  const card = panel(page)
    .getByRole("list", { name: "Resumo das seções" })
    .getByRole("link", { name: new RegExp(`^${TITLE}`) });
  await expect(card).toContainText("1 resultado fora da faixa no último exame");
});

test("Exames: textos longos, juntar marcadores, filtros e acesso ao laudo", async ({
  page,
  browser,
  baseURL,
}) => {
  await createAccount(page, { sections: ["health"] });
  const long = "Hemograma".repeat(20);
  const marker = "Hemoglobina".repeat(10);
  const id = await seed(
    page,
    { name: long, collected_on: "2026-01-10", specialty: "Hematologia", lab: "L".repeat(120) },
    [
      {
        marker,
        value: "9999999999.9999",
        unit: "u".repeat(40),
        reference_min: "1000000000",
        notes: "n".repeat(200),
      },
      glucose("92"),
      { ...glucose("5.2"), marker: "Glicemia", unit: "mmol/L" },
    ],
  );
  await seed(page, { name: "Outro", collected_on: "2026-02-10" }, [{ ...glucose("101"), marker }]);
  await page.goto("/exames");
  await entry(page, long).getByText(`Ver resultados de ${long}`).click();
  await checkState(page);

  await panel(page).getByLabel("Especialidade").selectOption("Hematologia");
  await expect(entry(page, "Outro")).toHaveCount(0);
  await panel(page).getByLabel("Especialidade").selectOption("");
  await expect(entry(page, "Outro")).toBeVisible();

  // Juntar "Glicemia" em "Glicose": uma série por unidade, com o aviso (CA-10.8).
  await view(page, "Histórico");
  await panel(page).getByRole("link", { name: "Glicemia", exact: true }).click();
  const merge = panel(page).getByRole("form", { name: "Juntar marcadores" });
  await merge.getByLabel(/^Juntar este marcador a/).fill("Glicose");
  await merge.getByRole("button", { name: "Juntar" }).click();
  const dialog = page.getByRole("dialog", { name: "Juntar marcadores?" });
  await checkState(page);
  await dialog.getByRole("button", { name: "Juntar" }).click();
  await expect(page.getByText("Marcadores juntados.")).toBeVisible();
  await expect(panel(page).getByRole("heading", { level: 2, name: "Glicose" })).toBeVisible();
  await expect(panel(page).getByRole("img", { name: /^Gráfico de Glicose/ })).toHaveCount(2);
  await expect(panel(page).getByText(/sem conversão/)).toBeVisible();
  await checkState(page);

  const rename = panel(page).getByRole("form", { name: "Renomear marcador" });
  await rename.getByLabel(/^Nome do marcador/).fill(marker);
  await rename.getByRole("button", { name: "Renomear" }).click();
  await expect(rename.getByText(/já/i)).toBeVisible();
  await rename.getByLabel(/^Nome do marcador/).fill("Glicose em jejum");
  await rename.getByRole("button", { name: "Renomear" }).click();
  await expect(page.getByText("Marcador renomeado.")).toBeVisible();

  // O marcador de nome longo, com valores enormes.
  await panel(page).getByRole("link", { name: "Todos os marcadores" }).click();
  await panel(page).getByRole("link", { name: marker, exact: true }).click();
  await expect(panel(page).getByRole("img", { name: /^Gráfico de Hemoglobina/ })).toHaveCount(2);
  await checkState(page);

  await view(page, "Comparar exames");
  await panel(page)
    .getByLabel("Exame A")
    .selectOption({ label: `10/01/2026 · ${long}` });
  await panel(page).getByLabel("Exame B").selectOption({ label: "10/02/2026 · Outro" });
  await expect(line(panel(page), marker)).toContainText("Unidades diferentes");
  await checkState(page);

  await view(page, "Comparar períodos");
  const group = panel(page).getByRole("group", { name: "Período 2" });
  await group.getByLabel("De").fill("2026-01-01");
  await group.getByLabel("Até").fill("2026-12-31");
  await expect(line(panel(page), "Glicose em jejum").first()).toBeVisible();
  await checkState(page);

  // Sem sessão, o endereço do laudo não entrega nada; outra pessoa não o vê.
  const path = `/api/v1/health/exams/${id}/report/`;
  const anonymous = await browser.newContext({ baseURL });
  const refused = await anonymous.request.get(path);
  expect(refused.status()).toBe(401);
  expect((await refused.body()).includes(PDF)).toBe(false);
  await anonymous.close();

  const stranger = await browser.newContext({ baseURL });
  const other = await stranger.newPage();
  await createAccount(other, { sections: ["health"] });
  expect((await other.request.get(path)).status()).toBe(404);
  await stranger.close();

  const own = await page.request.get(path);
  expect(own.headers()["content-disposition"]).toContain("attachment");
  expect(own.headers()["x-content-type-options"]).toBe("nosniff");
  expect(own.headers()["cache-control"]).toBe("private, no-store");
  const inline = await page.request.get(`${path}?inline=1`);
  expect(inline.headers()["content-disposition"]).toContain("inline");
  expect(inline.headers()["content-security-policy"]).toBe("sandbox");
});

test("tema escuro: Exames com lista, formulário, gráfico e comparações", async ({ page }) => {
  await createAccount(page, { sections: ["health"] });
  await seed(page, { name: "Janeiro", collected_on: "2026-01-10" }, [glucose("92")]);
  await seed(page, { name: "Março", collected_on: "2026-03-10" }, [glucose("120")]);
  await setAccountTheme(page, "dark");

  await page.goto("/exames");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await entry(page, "Março").getByText("Ver resultados de Março").click();
  await checkScreen(page, TITLE);
  await button(page, "Editar Março").click();
  await expect(result(page, 1)).toBeVisible();
  await checkState(page);
  await button(page, "Cancelar").click();

  await entry(page, "Março").getByRole("link", { name: "Glicose" }).click();
  await expect(panel(page).getByRole("img", { name: /^Gráfico de Glicose/ })).toBeVisible();
  await checkState(page);
  await view(page, "Comparar exames");
  await panel(page).getByLabel("Exame A").selectOption({ label: "10/01/2026 · Janeiro" });
  await panel(page).getByLabel("Exame B").selectOption({ label: "10/03/2026 · Março" });
  await expect(line(panel(page), "Glicose")).toContainText("+28 mg/dL");
  await checkState(page);
  await view(page, "Comparar períodos");
  await checkState(page);
});
