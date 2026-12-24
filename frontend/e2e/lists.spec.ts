/*
 * Lista de tarefas, Compras e os cartões do Início: CA-SEC.6 nas duas telas,
 * jornada J4 (parte de Tarefas), J8 com dados, CA-03.4/03.5/03.8/03.9 e, com
 * listas de verdade, J5, CA-18.5 e CA-18.7.
 */
import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import {
  checkScreen,
  closeActiveTab,
  createAccount,
  expectActiveTab,
  expectMenu,
  expectTabs,
  goTo,
  openInNewTab,
  panel,
  postApi,
  selectTab,
  setAccountTheme,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const TASKS = "Lista de tarefas";
const SHOPPING = "Compras";

async function seed(page: Page, path: string, rows: object[]) {
  for (const row of rows) {
    const response = await postApi(page, path, row);
    expect(response.status(), await response.text()).toBe(201);
  }
}

const seedTasks = (page: Page, ...titles: string[]) =>
  seed(
    page,
    "/api/v1/todos/",
    titles.map((title) => ({ title })),
  );

const seedItems = (page: Page, ...names: string[]) =>
  seed(
    page,
    "/api/v1/shopping/",
    names.map((name) => ({ name })),
  );

const checkState = async (page: Page) => {
  await expectNoOverflow(page);
  await expectAccessible(page);
};

const button = (page: Page, name: string | RegExp) =>
  panel(page).getByRole("button", { name, exact: typeof name === "string" });

const box = (page: Page, name: string) => panel(page).getByRole("checkbox", { name, exact: true });

const field = (page: Page, form: RegExp, label: string | RegExp) =>
  panel(page).getByRole("form", { name: form }).getByLabel(label);

const TASK_FORM = /tarefa$/;
const ITEM_FORM = /item$/;

test("Tarefas: criar, editar, filtrar e excluir com confirmação (CA-SEC.6)", async ({ page }) => {
  await createAccount(page, { sections: ["todos"] });
  await page.goto("/tarefas");
  await checkScreen(page, TASKS);
  await expect(panel(page).getByRole("heading", { name: "Nenhuma tarefa ainda" })).toBeVisible();

  await button(page, "Nova tarefa").click();
  await expect(field(page, TASK_FORM, /^Título/)).toBeFocused();
  // Título vazio: a mensagem da API fica no campo.
  await button(page, "Salvar").click();
  await expect(field(page, TASK_FORM, /^Título/)).toHaveAttribute("aria-invalid", "true");
  await checkState(page);
  await field(page, TASK_FORM, /^Título/).fill("Renovar a CNH");
  await field(page, TASK_FORM, "Descrição").fill("Levar o documento antigo");
  await field(page, TASK_FORM, "Categoria").selectOption("personal");
  await field(page, TASK_FORM, "Prioridade").selectOption("high");
  await button(page, "Salvar").click();
  await expect(page.getByText("Tarefa criada.")).toBeVisible();
  await expect(box(page, "Renovar a CNH")).toBeVisible();
  // Um título longo, sem espaços, não cria rolagem horizontal em nenhuma largura.
  const long = "Relatorio".repeat(20);
  await seedTasks(page, long);
  await page.reload();
  await expect(box(page, long)).toBeVisible();
  await checkState(page);

  await button(page, "Editar Renovar a CNH").click();
  await expect(field(page, TASK_FORM, /^Título/)).toHaveValue("Renovar a CNH");
  await field(page, TASK_FORM, /^Título/).fill("Renovar a habilitação");
  await button(page, "Salvar").click();
  await expect(page.getByText("Tarefa salva.")).toBeVisible();
  await expect(box(page, "Renovar a habilitação")).toBeVisible();
  await expect(button(page, "Editar Renovar a habilitação")).toBeFocused();

  // CA-07.2: pendente e prioridade alta.
  await button(page, /^Pendentes/).click();
  await panel(page).getByLabel("Prioridade").selectOption("high");
  await expect(box(page, "Renovar a habilitação")).toBeVisible();
  await expect(box(page, long)).toHaveCount(0);
  await checkState(page);
  await button(page, /^Todas/).click();
  await panel(page).getByLabel("Prioridade").selectOption("");

  await button(page, "Excluir Renovar a habilitação").click();
  const dialog = page.getByRole("dialog", { name: "Excluir tarefa?" });
  await expect(dialog).toBeVisible();
  await checkState(page);
  await dialog.getByRole("button", { name: "Excluir" }).click();
  await expect(page.getByText("Tarefa excluída.")).toBeVisible();
  await expect(box(page, "Renovar a habilitação")).toHaveCount(0);
  await expect(button(page, "Nova tarefa")).toBeFocused();
  await checkState(page);
});

test("Compras: agrupar, comprar, limpar e excluir com confirmação (CA-SEC.6)", async ({ page }) => {
  await createAccount(page, { sections: ["shopping"] });
  await page.goto("/compras");
  await checkScreen(page, SHOPPING);
  await expect(panel(page).getByRole("heading", { name: "Nada para comprar" })).toBeVisible();

  await button(page, "Novo item").click();
  await field(page, ITEM_FORM, /^Item/).fill("Arroz");
  await field(page, ITEM_FORM, /^Quantidade/).fill("0");
  await button(page, "Salvar").click();
  await expect(field(page, ITEM_FORM, /^Quantidade/)).toHaveAttribute("aria-invalid", "true");
  await checkState(page);
  await field(page, ITEM_FORM, /^Quantidade/).fill("2");
  await field(page, ITEM_FORM, "Categoria").selectOption("food");
  await button(page, "Salvar").click();
  await expect(page.getByText("Item adicionado.")).toBeVisible();
  await seed(page, "/api/v1/shopping/", [
    { name: "Suco", category: "drinks" },
    { name: "Detergente".repeat(8), category: "cleaning" },
  ]);
  await page.reload();
  await expect(panel(page).getByRole("heading", { level: 2 })).toHaveText([
    "Alimentos",
    "Bebidas",
    "Limpeza",
  ]);
  await checkState(page);

  await button(page, "Editar Arroz").click();
  await field(page, ITEM_FORM, /^Quantidade/).fill("5");
  await button(page, "Salvar").click();
  await expect(page.getByText("Item salvo.")).toBeVisible();

  const counters = panel(page).getByRole("group", { name: "Contadores" });
  await box(page, "Arroz").check();
  await expect(box(page, "Arroz")).toBeChecked();
  await expect(counters).toContainText("Comprados1");
  await box(page, "Arroz").uncheck();
  await expect(counters).toContainText("Comprados0");
  await expect(button(page, "Limpar comprados")).toBeDisabled();
  await box(page, "Arroz").check();

  await button(page, "Limpar comprados").click();
  const clear = page.getByRole("dialog", { name: "Limpar comprados?" });
  await expect(clear).toContainText("1 item comprado será removido");
  await checkState(page);
  await clear.getByRole("button", { name: "Limpar comprados" }).click();
  await expect(page.getByText("1 item comprado removido.")).toBeVisible();
  await expect(box(page, "Arroz")).toHaveCount(0);

  await button(page, "Excluir Suco").click();
  const dialog = page.getByRole("dialog", { name: "Excluir item?" });
  await expect(dialog).toBeVisible();
  await checkState(page);
  await dialog.getByRole("button", { name: "Excluir" }).click();
  await expect(page.getByText("Item excluído.")).toBeVisible();
  await expect(box(page, "Suco")).toHaveCount(0);
  await checkState(page);
});

test("tema escuro: Início, Tarefas e Compras com registros, sem violações", async ({ page }) => {
  await createAccount(page, { sections: ["todos", "shopping"] });
  await seed(page, "/api/v1/todos/", [{ title: "Urgente", priority: "high", description: "Hoje" }]);
  await seedItems(page, "Pão");
  await setAccountTheme(page, "dark");

  for (const [path, heading] of [
    ["/", /^Olá, /],
    ["/tarefas", TASKS],
    ["/compras", SHOPPING],
  ] as const) {
    await page.goto(path);
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await checkScreen(page, heading);
  }
  await box(page, "Pão").check();
  await expect(button(page, "Limpar comprados")).toBeEnabled();
  await checkState(page);
});

test("J4 e CA-06.1: do cartão do Início à tarefa concluída", async ({ page }) => {
  await createAccount(page, { sections: ["todos", "shopping"] });
  await seedTasks(page, "Primeira", "Segunda", "Terceira");
  await seedItems(page, "Pão");
  await page.goto("/");

  const cards = panel(page).getByRole("list", { name: "Resumo das seções" }).getByRole("link");
  await expect(cards).toHaveCount(2);
  const tasks = cards.filter({ hasText: TASKS });
  await expect(tasks).toContainText("3 pendentes");
  await expect(cards.filter({ hasText: SHOPPING })).toContainText("1 item a comprar");
  await checkState(page);

  await tasks.click();
  await expect(page).toHaveURL(/\/tarefas$/);
  await checkScreen(page, TASKS);
  await button(page, "Nova tarefa").click();
  await field(page, TASK_FORM, /^Título/).fill("Comprar passagem");
  await button(page, "Salvar").click();
  await box(page, "Comprar passagem").check();
  await expect(button(page, "Concluídas 1")).toBeVisible();
  await expect(
    panel(page)
      .getByText(/^Concluída em /)
      .filter({ visible: true }),
  ).toBeVisible();
  await button(page, "Concluídas 1").click();
  await expect(panel(page).getByRole("checkbox")).toHaveCount(1);
  await checkState(page);

  // O histórico da guia leva de volta ao Início, já com o resumo certo.
  await page.goBack();
  await expect(page).toHaveURL(/\/$/);
  await expect(tasks).toContainText("3 pendentes");
});

test("J8 e CA-03.5: desativar com dados avisa, apaga só os seus e fecha a guia", async ({
  page,
  browser,
  baseURL,
}) => {
  const other = await browser.newContext({ baseURL: baseURL ?? "" });
  const otherPage = await other.newPage();
  await createAccount(otherPage, { sections: ["shopping"] });
  await seedItems(otherPage, "Café de outra pessoa");

  await createAccount(page, { sections: ["shopping", "todos"] });
  await seedItems(page, "Um", "Dois", "Três", "Quatro", "Cinco");
  await seedTasks(page, "Primeira", "Segunda");
  await page.goto("/");
  await openInNewTab(page, SHOPPING);
  await expect(box(page, "Cinco")).toBeVisible();
  await openInNewTab(page, "Configurações");
  await panel(page)
    .getByRole("link", { name: /^Seções/ })
    .click();
  await checkScreen(page, "Seções");

  const disable = async (label: string, lost: string) => {
    await panel(page).getByRole("switch", { name: label }).click();
    const dialog = page.getByRole("dialog", { name: `Desativar ${label}?` });
    await expect(dialog.getByRole("listitem")).toHaveText([lost]);
    const confirm = dialog.getByRole("button", { name: "Apagar e desativar" });
    await expect(confirm).toBeDisabled();
    const typed = dialog.getByLabel(`Digite "${label}" para confirmar`);
    await typed.fill(label.slice(0, -1));
    await expect(confirm).toBeDisabled();
    await typed.fill(label);
    await expect(confirm).toBeEnabled();
    await checkState(page);
    await confirm.click();
    await expect(page.getByText(`Seção ${label} desativada.`)).toBeVisible();
  };

  await disable(SHOPPING, "5 itens");
  await expectTabs(page, ["Início", "Seções"]);
  await disable(TASKS, "2 tarefas");
  await expectMenu(page, ["Início", "Configurações"]);

  // CA-03.4: a rota explica e a API recusa.
  await page.goto("/compras");
  await expect(page).toHaveURL(/\/configuracoes\/secoes\?desativada=shopping$/);
  await expect(
    page.getByRole("alert").filter({ hasText: "A seção Compras está desativada." }),
  ).toBeVisible();
  for (const [path, data] of [
    ["/api/v1/shopping/", { name: "Não entra" }],
    ["/api/v1/todos/", { title: "Não entra" }],
  ] as const) {
    const response = await postApi(page, path, data);
    expect(response.status()).toBe(403);
    expect(await response.json()).toMatchObject({ code: "section_inactive" });
  }

  await panel(page).getByRole("switch", { name: SHOPPING }).click();
  await expect(page.getByText("Seção Compras ativada.")).toBeVisible();
  await goTo(page, SHOPPING);
  await expect(panel(page).getByRole("heading", { name: "Nada para comprar" })).toBeVisible();

  // CA-03.8: nada da outra pessoa mudou.
  await otherPage.goto("/compras");
  await expect(box(otherPage, "Café de outra pessoa")).toBeVisible();
  await other.close();
});

test("J5 com listas de verdade: formulário alterado, histórico e duas guias (CA-18)", async ({
  page,
}) => {
  await createAccount(page, { sections: ["todos", "shopping"] });
  await page.goto("/");
  await panel(page)
    .getByRole("list", { name: "Resumo das seções" })
    .getByRole("link", { name: new RegExp(`^${TASKS}`) })
    .click();
  await checkScreen(page, TASKS);
  await openInNewTab(page, SHOPPING);
  await checkScreen(page, SHOPPING);
  await expectTabs(page, [TASKS, SHOPPING]);

  // CA-18.5: esta guia não tem histórico; voltar não mexe na outra.
  await page.goBack();
  await expectActiveTab(page, SHOPPING);
  await selectTab(page, TASKS);
  await page.goBack();
  await checkScreen(page, /^Olá, /);
  await page.goForward();
  await checkScreen(page, TASKS);

  // J5: o que foi digitado continua lá, e fechar pede confirmação.
  await button(page, "Nova tarefa").click();
  await field(page, TASK_FORM, /^Título/).fill("Ainda não salva");
  await selectTab(page, SHOPPING);
  await selectTab(page, TASKS);
  await expect(field(page, TASK_FORM, /^Título/)).toHaveValue("Ainda não salva");
  await closeActiveTab(page);
  const dialog = page.getByRole("dialog", { name: "Fechar a guia?" });
  await expect(dialog).toBeVisible();
  await checkState(page);
  await dialog.getByRole("button", { name: "Cancelar" }).click();
  await expect(field(page, TASK_FORM, /^Título/)).toHaveValue("Ainda não salva");

  await button(page, "Cancelar").click();

  // CA-18.7: a mesma lista em duas guias, sem recarregar. O menu não duplica uma
  // seção (RF18.2): a primeira guia volta ao Início, a segunda abre Tarefas e a
  // primeira avança.
  await page.goBack();
  await checkScreen(page, /^Olá, /);
  await openInNewTab(page, TASKS);
  await checkScreen(page, TASKS);
  await selectTab(page, "Início");
  await page.goForward();
  await checkScreen(page, TASKS);
  await expectActiveTab(page, TASKS);
  await page.evaluate(() => {
    Object.assign(window, { semRecarga: true });
  });
  await selectTab(page, TASKS, 1);
  await button(page, "Nova tarefa").click();
  await field(page, TASK_FORM, /^Título/).fill("Criada na segunda");
  await button(page, "Salvar").click();
  await expect(box(page, "Criada na segunda")).toBeVisible();
  await selectTab(page, TASKS, 0);
  await expect(box(page, "Criada na segunda")).toBeVisible();
  await box(page, "Criada na segunda").check();
  await expect(button(page, "Concluídas 1")).toBeVisible();
  await selectTab(page, TASKS, 1);
  await expect(box(page, "Criada na segunda")).toBeChecked();
  expect(await page.evaluate(() => "semRecarga" in window)).toBe(true);
  await checkState(page);
});
