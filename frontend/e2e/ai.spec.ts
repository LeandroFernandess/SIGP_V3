/*
 * Leitura de laudos por IA (RF10.3, CA-10.11, 10.12, 10.13 e 10.15), com o Hermes
 * simulado: enviar o laudo, recusar e aceitar o consentimento, ler, corrigir a linha
 * marcada, confirmar e revogar em Privacidade, nas três larguras.
 */
import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import { checkScreen, createAccount, panel, setAccountTheme } from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

/** Um PDF de uma página com texto de verdade: o servidor o abre para ler. */
function reportPdf(): Buffer {
  const lines = [
    "Laboratorio Exemplo - laudo ficticio de E2E",
    "Glicose em jejum 92 mg/dL, referencia de 70 a 99",
    "TSH inferior a 0,01 mUI/L, referencia de 0,4 a 4,5",
  ];
  const text = lines.map((line, index) => `1 0 0 1 40 ${780 - index * 16} Tm (${line}) Tj`);
  const stream = `BT /F1 12 Tf ${text.join(" ")} ET`;
  const objects = [
    "<</Type/Catalog/Pages 2 0 R>>",
    "<</Type/Pages/Kids[3 0 R]/Count 1>>",
    "<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R" +
      "/Resources<</Font<</F1 5 0 R>>>>>>",
    `<</Length ${stream.length}>>stream\n${stream}\nendstream`,
    "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
  ];
  let body = "%PDF-1.7\n";
  const offsets = objects.map((object, index) => {
    const offset = body.length;
    body += `${index + 1} 0 obj${object}endobj\n`;
    return offset;
  });
  const table = offsets.map((offset) => `${String(offset).padStart(10, "0")} 00000 n \n`);
  const xref = body.length;
  body +=
    `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n${table.join("")}` +
    `trailer<</Size ${objects.length + 1}/Root 1 0 R>>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(body, "latin1");
}

const button = (page: Page, name: string) => panel(page).getByRole("button", { name, exact: true });
const form = (page: Page) => panel(page).getByRole("form", { name: /^(Novo|Editar) exame$/ });
const result = (page: Page, number: number) =>
  form(page).getByRole("group", { name: `Resultado ${number}`, exact: true });
const consent = (page: Page) => page.getByRole("dialog", { name: "Ler o laudo com IA?" });

const checkState = async (page: Page) => {
  await expectNoOverflow(page);
  await expectAccessible(page);
};

/** Registra o exame com o laudo, pela tela, e o reabre para edição. */
async function newExam(page: Page) {
  await page.goto("/exames");
  await button(page, "Novo exame").first().click();
  // CA-10.11: a leitura é de um laudo já guardado.
  await expect(form(page).getByText("Salve o exame para ler o laudo com IA.")).toBeVisible();
  await form(page)
    .getByLabel(/^Data da coleta/)
    .fill("2026-03-10");
  await form(page)
    .getByLabel(/^Nome do exame/)
    .fill("Perfil anual");
  await form(page)
    .getByLabel("Escolher arquivo")
    .setInputFiles({ name: "laudo.pdf", mimeType: "application/pdf", buffer: reportPdf() });
  await button(page, "Salvar").click();
  await expect(page.getByText("Exame registrado.")).toBeVisible();
  await button(page, "Editar Perfil anual").click();
}

test("RF10.3: consentir, ler o laudo, corrigir a linha marcada e confirmar", async ({ page }) => {
  await createAccount(page, { sections: ["health"] });
  await newExam(page);

  // Recusar não envia nada e deixa digitar à mão.
  await button(page, "Ler valores com IA").click();
  await expect(consent(page)).toContainText("OpenCode Go");
  await checkState(page);
  await consent(page).getByRole("button", { name: "Agora não" }).click();
  await expect(consent(page)).toHaveCount(0);
  await expect(form(page).getByText("Nenhum resultado digitado.")).toBeVisible();

  await button(page, "Ler valores com IA").click();
  await consent(page).getByRole("button", { name: "Aceitar e ler" }).click();
  await expect(form(page).getByText(/5 resultados sugeridos pela IA/)).toBeVisible();
  await expect(result(page, 1).getByLabel(/^Marcador/)).toHaveValue("Glicose em jejum");
  await expect(result(page, 2).getByLabel(/^Valor/)).toHaveValue("210,5");
  const flagged = result(page, 5);
  await expect(flagged.getByText("Conferir")).toBeVisible();
  await expect(flagged.getByText("Valor não numérico")).toBeVisible();
  await checkState(page);

  // Ler de novo pergunta antes de substituir, e confirmar não grava o exame.
  await button(page, "Ler valores com IA").click();
  const replace = page.getByRole("dialog", { name: "Substituir os resultados?" });
  await checkState(page);
  await replace.getByRole("button", { name: "Substituir" }).click();
  await expect(replace).toHaveCount(0);
  await expect(form(page)).toBeVisible();

  // CA-10.12: a linha marcada não é confirmada sem correção.
  await button(page, "Salvar").click();
  await expect(flagged.getByText(/Digite um número/)).toBeVisible();
  await expect(flagged.getByLabel(/^Valor/)).toBeFocused();
  await flagged.getByLabel(/^Valor/).fill("0,01");
  await expect(flagged.getByText("Conferir")).toHaveCount(0);
  await button(page, "Salvar").click();
  await expect(page.getByText("Exame salvo.")).toBeVisible();
  await expect(panel(page).getByText("5 resultados").filter({ visible: true })).toBeVisible();

  // Revogar em Privacidade vale na hora.
  await page.goto("/configuracoes/privacidade");
  await checkScreen(page, "Privacidade");
  const health = panel(page).getByRole("switch", { name: "Ler laudos com IA" });
  await expect(health).toBeChecked();
  await health.click();
  await expect(health).not.toBeChecked();
  await page.goto("/exames");
  await button(page, "Editar Perfil anual").click();
  await button(page, "Ler valores com IA").click();
  await expect(consent(page)).toBeVisible();
});

test("CA-10.15: com a leitura desligada no servidor, o botão não aparece", async ({ page }) => {
  await createAccount(page, { sections: ["health"] });
  // A stack do E2E sobe com a leitura ligada; aqui o status responde como desligada.
  await page.route("**/api/v1/ai/status/", (route) =>
    route.fulfill({
      json: {
        ai_enabled: true,
        health_ai_enabled: false,
        ai_consented: false,
        health_ai_consented: false,
        reasoning_effort: "medium",
        reasoning_efforts: [
          { value: "medium", label: "Média" },
          { value: "high", label: "Alta" },
        ],
      },
    }),
  );
  await page.goto("/exames");
  await button(page, "Novo exame").first().click();
  await expect(form(page)).toBeVisible();
  await expect(button(page, "Ler valores com IA")).toHaveCount(0);
  await expect(form(page).getByText(/laudo com IA/)).toHaveCount(0);
});

test("tema escuro: sugestões marcadas e Privacidade", async ({ page }) => {
  await createAccount(page, { sections: ["health"] });
  await setAccountTheme(page, "dark");
  await newExam(page);
  await button(page, "Ler valores com IA").click();
  await consent(page).getByRole("button", { name: "Aceitar e ler" }).click();
  await expect(result(page, 5).getByText("Conferir")).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await checkState(page);
  await page.goto("/configuracoes/privacidade");
  await checkScreen(page, "Privacidade");
});
