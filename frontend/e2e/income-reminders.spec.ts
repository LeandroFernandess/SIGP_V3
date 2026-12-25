/*
 * Renda mensal e Lembretes: CA-SEC.6 nas duas telas, CA-09.1 a CA-09.3,
 * CA-15.1 e CA-15.2, CA-15.3 no cartão do Início, a jornada J4 (parte de
 * Lembretes, com Tarefas ao lado) e o fechamento de guia com formulário sujo.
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
  selectTab,
  setAccountTheme,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const INCOME = "Renda mensal";
const REMINDERS = "Lembretes";

/** Hoje em São Paulo no formato aaaa-mm-dd (o fuso do projeto). */
const dayInSaoPaulo = (offsetDays = 0) =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(
    new Date(Date.now() + offsetDays * 86_400_000),
  );

/** Um dia aaaa-mm-dd como a tela o mostra: dd/mm/aaaa. */
const brDay = (day: string) => day.split("-").reverse().join("/");

const checkState = async (page: Page) => {
  await expectNoOverflow(page);
  await expectAccessible(page);
};

const button = (page: Page, name: string | RegExp) =>
  panel(page).getByRole("button", { name, exact: typeof name === "string" });

const field = (page: Page, form: RegExp, label: string | RegExp) =>
  panel(page).getByRole("form", { name: form }).getByLabel(label);

/** Texto à vista: a tabela e a lista de cartões trazem o mesmo conteúdo. */
const visibleText = (page: Page, text: string | RegExp) =>
  panel(page).getByText(text).filter({ visible: true });

/** O selo de situação; o cabeçalho da coluna e o rótulo do cartão também dizem "Próximo". */
const statusBadge = (page: Page, label: string) =>
  panel(page)
    .locator("span")
    .filter({ hasText: new RegExp(`^${label}$`) })
    .filter({ visible: true });

const SALARY_FORM = /salário$/;
const REMINDER_FORM = /lembrete$/;

test("Renda: salário em pt-BR, recusas, substitui e chega ao cartão do Início", async ({
  page,
}) => {
  await createAccount(page, { sections: ["income"] });
  await page.goto("/renda");
  await checkScreen(page, INCOME);
  await expect(
    panel(page).getByRole("heading", { name: "Nenhum salário cadastrado" }),
  ).toBeVisible();
  await expect(field(page, SALARY_FORM, /^Salário mensal/)).toBeFocused();

  // Sem valor: a mensagem fica no campo e nada é enviado (CA-SEC.2).
  await button(page, "Salvar").click();
  await expect(field(page, SALARY_FORM, /^Salário mensal/)).toHaveAttribute("aria-invalid", "true");
  await expect(panel(page).getByText("Informe o salário mensal.")).toBeVisible();

  // O que não é um valor não sai do navegador.
  await field(page, SALARY_FORM, /^Salário mensal/).fill("12.50");
  await button(page, "Salvar").click();
  await expect(panel(page).getByText("Informe um valor como 4.250,50.")).toBeVisible();

  // CA-09.2: o negativo chega à API e a recusa aparece no campo.
  await field(page, SALARY_FORM, /^Salário mensal/).fill("-10");
  await button(page, "Salvar").click();
  await expect(panel(page).getByText("Informe um valor maior que zero.")).toBeVisible();
  await expect(field(page, SALARY_FORM, /^Salário mensal/)).toHaveAttribute("aria-invalid", "true");
  await expect(field(page, SALARY_FORM, /^Salário mensal/)).toBeFocused();
  await checkState(page);

  // CA-09.1: 4.250,50 vira "4250.50" na API e R$ 4.250,50 na tela.
  await field(page, SALARY_FORM, /^Salário mensal/).fill("4.250,50");
  await button(page, "Salvar").click();
  await expect(page.getByText("Salário salvo.").last()).toBeVisible();
  await expect(visibleText(page, /^R\$\s?4\.250,50$/)).toBeVisible();
  await expect(visibleText(page, /^Atualizado em /)).toBeVisible();
  const first = (await (await page.request.get("/api/v1/income/salary/")).json()) as {
    amount: string;
  };
  expect(first.amount).toBe("4250.50");
  await checkState(page);

  // CA-09.3: alterar substitui o valor; continua existindo um só registro.
  await button(page, "Alterar salário").click();
  await expect(field(page, SALARY_FORM, /^Salário mensal/)).toHaveValue("4.250,50");
  await field(page, SALARY_FORM, /^Salário mensal/).fill("5.000,00");
  await button(page, "Salvar").click();
  await expect(page.getByText("Salário salvo.").last()).toBeVisible();
  await expect(visibleText(page, /^R\$\s?5\.000,00$/)).toBeVisible();
  const second = (await (await page.request.get("/api/v1/income/salary/")).json()) as {
    amount: string;
  };
  expect(second.amount).toBe("5000.00");
  await checkState(page);

  // O cartão do Início mostra o salário e leva à tela.
  await selectTab(page, "Início");
  const card = panel(page).getByRole("link", { name: /^Renda mensal/ });
  await expect(card).toContainText("salário mensal R$ 5.000,00");
  await checkState(page);
  await card.click();
  await checkScreen(page, INCOME);
});

test("Lembretes: criar com CA-15.1, Feito hoje, editar e excluir (CA-SEC.6, CA-15.2)", async ({
  page,
}) => {
  await createAccount(page, { sections: ["reminders"] });
  await page.goto("/lembretes");
  await checkScreen(page, REMINDERS);
  await expect(panel(page).getByRole("heading", { name: "Nenhum lembrete ainda" })).toBeVisible();

  await button(page, "Novo lembrete").click();
  await expect(field(page, REMINDER_FORM, /^Título/)).toBeFocused();
  // CA-SEC.2: título vazio é recusado pela API e a mensagem fica no campo.
  await button(page, "Salvar").click();
  await expect(field(page, REMINDER_FORM, /^Título/)).toHaveAttribute("aria-invalid", "true");
  await expect(panel(page).getByText("Este campo pode não estar em branco.")).toBeVisible();

  await field(page, REMINDER_FORM, /^Título/).fill("Trocar filtro");
  await field(page, REMINDER_FORM, "Categoria").selectOption("home");
  await field(page, REMINDER_FORM, /^Intervalo/).fill("1");
  await field(page, REMINDER_FORM, "Unidade").selectOption("months");
  await field(page, REMINDER_FORM, /^Última vez/).fill("2027-01-31");
  await field(page, REMINDER_FORM, /^Observações/).fill("Filtro de carvão");
  await button(page, "Salvar").click();
  await expect(page.getByText("Lembrete criado.")).toBeVisible();

  // CA-15.1: 31/01/2027 + 1 mês = 28/02/2027.
  await expect(visibleText(page, "28/02/2027")).toBeVisible();
  await expect(visibleText(page, "31/01/2027")).toBeVisible();
  await expect(visibleText(page, "Casa · a cada 1 mês")).toBeVisible();
  await expect(visibleText(page, "Filtro de carvão")).toBeVisible();
  await checkState(page);

  // CA-15.2: Feito hoje grava a data de hoje em São Paulo e a situação vira Em dia.
  await button(page, "Feito hoje: Trocar filtro").click();
  await expect(page.getByText("Lembrete marcado como feito hoje.")).toBeVisible();
  await expect(visibleText(page, brDay(dayInSaoPaulo()))).toBeVisible();
  await expect(statusBadge(page, "Em dia")).toBeVisible();
  await checkState(page);

  // Editar envia o que mudou.
  await button(page, "Editar Trocar filtro").click();
  await expect(field(page, REMINDER_FORM, /^Título/)).toHaveValue("Trocar filtro");
  await field(page, REMINDER_FORM, /^Título/).fill("Trocar filtro da caixa");
  await field(page, REMINDER_FORM, /^Observações/).fill("Filtro novo");
  await button(page, "Salvar").click();
  await expect(page.getByText("Lembrete salvo.")).toBeVisible();
  await expect(button(page, "Editar Trocar filtro da caixa")).toBeFocused();
  await checkState(page);

  await button(page, "Excluir Trocar filtro da caixa").click();
  const dialog = page.getByRole("dialog", { name: "Excluir lembrete?" });
  await expect(dialog).toBeVisible();
  await checkState(page);
  await dialog.getByRole("button", { name: "Excluir" }).click();
  await expect(page.getByText("Lembrete excluído.")).toBeVisible();
  await expect(panel(page).getByRole("heading", { name: "Nenhum lembrete ainda" })).toBeVisible();
  await expect(button(page, "Novo lembrete")).toBeFocused();
  await checkState(page);
});

test("Lembrete único: sem intervalo, Feito hoje conclui uma vez só e sai da contagem do Início", async ({
  page,
}) => {
  await createAccount(page, { sections: ["reminders"] });
  await page.goto("/lembretes");
  await checkScreen(page, REMINDERS);

  await button(page, "Novo lembrete").click();
  await field(page, REMINDER_FORM, /^Título/).fill("Teste ergométrico");
  await field(page, REMINDER_FORM, "Categoria").selectOption("health");
  // Marcar "Lembrete único" esconde o intervalo e o rótulo vira "Data".
  await panel(page).getByRole("checkbox", { name: "Lembrete único" }).check();
  await expect(field(page, REMINDER_FORM, /^Intervalo/)).toHaveCount(0);
  await expect(field(page, REMINDER_FORM, /^Unidade/)).toHaveCount(0);
  await field(page, REMINDER_FORM, /^Data/).fill(dayInSaoPaulo(-2));
  await button(page, "Salvar").click();
  await expect(page.getByText("Lembrete criado.")).toBeVisible();

  // Sem intervalo, vence no próprio dia: dois dias atrás é um lembrete vencido.
  await expect(visibleText(page, "Saúde · única vez")).toBeVisible();
  await expect(statusBadge(page, "Vencido")).toBeVisible();
  await expect(visibleText(page, "—")).toHaveCount(1);
  await expect(button(page, "Feito hoje: Teste ergométrico")).toBeVisible();
  await checkState(page);

  // O Início conta o único vencido.
  await selectTab(page, "Início");
  const card = panel(page).getByRole("link", { name: /^Lembretes/ });
  await expect(card).toContainText("1 vencido");
  await card.click();
  await checkScreen(page, REMINDERS);

  // Feito hoje conclui: o botão some, o selo vira Feito e a contagem volta a zero.
  await button(page, "Feito hoje: Teste ergométrico").click();
  await expect(page.getByText("Lembrete concluído.")).toBeVisible();
  await expect(statusBadge(page, "Feito")).toBeVisible();
  await expect(visibleText(page, /feito em \d{2}\/\d{2}\/\d{4}/)).toBeVisible();
  await expect(button(page, "Feito hoje: Teste ergométrico")).toHaveCount(0);
  await checkState(page);

  await page.goBack();
  await expect(page).toHaveURL(/\/$/);
  await expect(panel(page).getByRole("link", { name: /^Lembretes/ })).toContainText("0 vencidos");
  await checkState(page);
});

test("J4 e CA-15.3: o cartão dos Lembretes (vencido e próximo), Feito hoje e Tarefas", async ({
  page,
}) => {
  await createAccount(page, { sections: ["reminders", "todos"] });
  for (const body of [
    {
      title: "Vacinar o cachorro",
      category: "health",
      interval_value: 1,
      interval_unit: "months",
      last_done_on: dayInSaoPaulo(-60),
    },
    {
      title: "Trocar a lâmpada",
      category: "home",
      interval_value: 10,
      interval_unit: "days",
      last_done_on: dayInSaoPaulo(-5),
    },
  ]) {
    const response = await postApi(page, "/api/v1/reminders/", body);
    expect(response.status(), await response.text()).toBe(201);
  }
  await page.goto("/");

  const cards = panel(page).getByRole("list", { name: "Resumo das seções" }).getByRole("link");
  const reminders = cards.filter({ hasText: REMINDERS });
  const tasks = cards.filter({ hasText: "Lista de tarefas" });
  // CA-15.3: o que vence em 5 dias aparece como próximo.
  await expect(reminders).toContainText("1 vencido, 1 próximo");
  await expect(tasks).toContainText("0 pendentes");
  await checkState(page);

  await reminders.click();
  await expect(page).toHaveURL(/\/lembretes$/);
  await checkScreen(page, REMINDERS);
  await expect(statusBadge(page, "Vencido")).toBeVisible();
  await expect(statusBadge(page, "Próximo")).toBeVisible();
  await checkState(page);

  // Feito hoje no vencido: ele passa a Em dia e o cartão do Início se atualiza.
  await button(page, "Feito hoje: Vacinar o cachorro").click();
  await expect(page.getByText("Lembrete marcado como feito hoje.")).toBeVisible();
  await expect(statusBadge(page, "Em dia")).toBeVisible();
  await expect(visibleText(page, "Vencido")).toHaveCount(0);
  await page.goBack();
  await expect(page).toHaveURL(/\/$/);
  await expect(reminders).toContainText("0 vencidos, 1 próximo");
  await checkState(page);

  // J4: o cartão das Tarefas leva à lista, criar e marcar como concluída.
  await tasks.click();
  await expect(page).toHaveURL(/\/tarefas$/);
  await checkScreen(page, "Lista de tarefas");
  await button(page, "Nova tarefa").click();
  await field(page, /tarefa$/, /^Título/).fill("Pagar conta de luz");
  await button(page, "Salvar").click();
  await expect(page.getByText("Tarefa criada.")).toBeVisible();
  await panel(page).getByRole("checkbox", { name: "Pagar conta de luz" }).check();
  await expect(
    panel(page)
      .getByText(/^Concluída em /)
      .filter({ visible: true }),
  ).toBeVisible();
  await checkState(page);
});

test("tema escuro: Renda e Lembretes com dados, sem violações", async ({ page }) => {
  await createAccount(page, { sections: ["income", "reminders"] });
  await page.goto("/renda");
  await field(page, SALARY_FORM, /^Salário mensal/).fill("4.250,50");
  await button(page, "Salvar").click();
  await expect(page.getByText("Salário salvo.")).toBeVisible();
  await postApi(page, "/api/v1/reminders/", {
    title: "Trocar óleo",
    category: "vehicle",
    interval_value: 6,
    interval_unit: "months",
    last_done_on: "2026-01-31",
  });
  await setAccountTheme(page, "dark");

  for (const [path, title] of [
    ["/renda", INCOME],
    ["/lembretes", REMINDERS],
  ] as const) {
    await page.goto(path);
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await checkScreen(page, title);
    await checkState(page);
  }
});

for (const screen of [
  {
    section: "income",
    path: "/renda",
    title: INCOME,
    open: null,
    field: /^Salário mensal/,
    text: "4250",
    expected: "4.250,00",
  },
  {
    section: "reminders",
    path: "/lembretes",
    title: REMINDERS,
    open: "Novo lembrete",
    field: /^Título/,
    text: "Ainda não salvo",
    expected: "Ainda não salvo",
  },
]) {
  test(`${screen.title}: fechar a guia com o formulário alterado pede confirmação`, async ({
    page,
  }) => {
    await createAccount(page, { sections: [screen.section] });
    await page.goto(screen.path);
    if (screen.open) await button(page, screen.open).click();
    await field(page, screen.section === "income" ? SALARY_FORM : REMINDER_FORM, screen.field).fill(
      screen.text,
    );
    await expectTabs(page, ["Início", screen.title]);

    await closeActiveTab(page);

    const dialog = page.getByRole("dialog", { name: "Fechar a guia?" });
    await expect(dialog).toBeVisible();
    await checkState(page);
    await dialog.getByRole("button", { name: "Cancelar" }).click();
    await expect(
      field(page, screen.section === "income" ? SALARY_FORM : REMINDER_FORM, screen.field),
    ).toHaveValue(screen.expected);
  });
}
