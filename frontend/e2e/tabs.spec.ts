/*
 * Guias internas (RF18): CA-18.1 a CA-18.8 e a jornada J5.
 *
 * O formulário da J5 aqui é o do Perfil, e a "mesma lista" da CA-18.7 é a das
 * seções; as versões com Tarefas e Compras estão em `lists.spec.ts`. Exames e
 * Senhas ainda são telas provisórias (Sprints 9B e 10).
 */
import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import {
  appTabs,
  closeActiveTab,
  createAccount,
  expectActiveTab,
  expectTabs,
  fillLogin,
  goTo,
  isMobile,
  openInNewTab,
  panel,
  selectTab,
  sidebar,
  tabSelect,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const TASKS = "Lista de tarefas";
const EXAMS = "Exames médicos e controles";

async function open(page: Page) {
  const account = await createAccount(page, { sections: ["health", "todos", "vault"] });
  await page.goto("/");
  await expect(panel(page).getByRole("heading", { level: 1, name: /^Olá, / })).toBeVisible();
  // O catálogo já chegou: a sidebar tem as seções.
  await expect(sidebar(page).locator("a[href='/senhas']")).toHaveCount(1);
  return account;
}

const heading = (page: Page, name: string | RegExp) =>
  expect(panel(page).getByRole("heading", { level: 1, name })).toBeVisible();

const nameField = (page: Page) => panel(page).getByLabel(/^Nome completo/);

/** Abre Configurações numa guia nova e entra numa das páginas dela. */
async function openSettings(page: Page, title: "Perfil" | "Seções") {
  await openInNewTab(page, "Configurações");
  await panel(page)
    .getByRole("link", { name: new RegExp(`^${title}`) })
    .click();
  await heading(page, title);
}

const checkState = async (page: Page) => {
  await expectNoOverflow(page);
  await expectAccessible(page);
};

test("J5: guias, texto preservado e confirmação ao fechar (CA-18.1 a CA-18.3)", async ({
  page,
}) => {
  const { code, email } = await open(page);

  await openInNewTab(page, TASKS);
  await heading(page, TASKS);
  await openInNewTab(page, EXAMS, "middle");
  await heading(page, EXAMS);
  await openSettings(page, "Perfil");
  await expectTabs(page, ["Início", TASKS, EXAMS, "Perfil"]);
  // O clique do meio e o Ctrl+clique abrem guias do app, não abas do navegador.
  expect(page.context().pages()).toHaveLength(1);

  // Cada guia mostra a conta logada, sem pedir login.
  await expect(panel(page).getByText(`Código ${code}`)).toBeVisible();
  await expect(panel(page).getByLabel(/^E-mail/)).toHaveValue(email);
  await nameField(page).fill("Texto ainda não salvo");

  for (const name of [TASKS, EXAMS, "Início"]) {
    await selectTab(page, name);
    await expect(page).not.toHaveURL(/\/entrar/);
  }
  await expect(panel(page).getByText(`Código ${code}`)).toBeVisible();
  await selectTab(page, "Perfil");
  await expect(nameField(page)).toHaveValue("Texto ainda não salvo");
  await expect(page).toHaveURL(/\/configuracoes\/perfil$/);
  await expect(page).toHaveTitle("Perfil — SIGP");

  await closeActiveTab(page);
  const dialog = page.getByRole("dialog", { name: "Fechar a guia?" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("button", { name: "Cancelar" })).toBeFocused();
  await checkState(page);
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  await expect(nameField(page)).toHaveValue("Texto ainda não salvo");

  await closeActiveTab(page);
  await dialog.getByRole("button", { name: "Fechar mesmo assim" }).click();
  await expectTabs(page, ["Início", TASKS, EXAMS]);
  await expectActiveTab(page, EXAMS);
  await expect(page).toHaveURL(/\/exames$/);
  await checkState(page);
});

test("a rolagem de cada guia continua lá (CA-18.2)", async ({ page }) => {
  // Janela baixa, para a tela de Seções ter o que rolar em qualquer largura.
  await page.setViewportSize({ width: page.viewportSize()?.width ?? 1280, height: 420 });
  await open(page);
  await openSettings(page, "Seções");
  await expect(panel(page).getByRole("switch", { name: "Lembretes" })).toBeAttached();
  await page.evaluate(() => {
    window.scrollTo(0, 240);
  });
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBe(240);

  await selectTab(page, "Início");
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBe(0);
  await selectTab(page, "Seções");

  await expect.poll(() => page.evaluate(() => window.scrollY)).toBe(240);
});

test("voltar e avançar valem só para a guia ativa (CA-18.5)", async ({ page }) => {
  await open(page);
  await goTo(page, "Configurações");
  await panel(page)
    .getByRole("link", { name: /^Perfil/ })
    .click();
  await heading(page, "Perfil");
  await nameField(page).fill("Digitado na primeira");
  await openSettings(page, "Seções");
  await expectTabs(page, ["Perfil", "Seções"]);

  await page.goBack();

  await heading(page, "Configurações");
  await expectTabs(page, ["Perfil", "Configurações"]);
  await expect(page).toHaveURL(/\/configuracoes$/);
  await page.goForward();
  await heading(page, "Seções");
  await expect(page).toHaveURL(/\/configuracoes\/secoes$/);

  // Trocar de guia não cria entrada: a outra continua onde estava, com o texto.
  await selectTab(page, "Perfil");
  await expect(nameField(page)).toHaveValue("Digitado na primeira");
});

test("voltar numa guia sem histórico não consome o de outra (CA-18.5)", async ({ page }) => {
  await open(page);
  await openInNewTab(page, "Senhas");
  await heading(page, "Senhas");
  await goTo(page, "Configurações");
  await heading(page, "Configurações");
  await selectTab(page, "Início");
  const entry = () =>
    page.evaluate(() => ({ path: location.pathname, state: history.state as unknown }));
  const before = await entry();

  await page.goBack();

  // O navegador volta para onde estava: nada é consumido nem sobrescrito.
  await expect.poll(entry).toEqual(before);
  await expectActiveTab(page, "Início");
  await selectTab(page, "Configurações");
  await page.goBack();
  await heading(page, "Senhas");
  await expect(page).toHaveURL(/\/senhas$/);
  await page.goForward();
  await heading(page, "Configurações");
  await expect(page).toHaveURL(/\/configuracoes$/);

  // Depois de recarregar, as guias voltam sem histórico próprio.
  await page.reload();
  await heading(page, "Configurações");
  await selectTab(page, "Início");
  const reloaded = await entry();
  await page.evaluate(() => {
    history.back();
  });
  await expect.poll(entry).toEqual(reloaded);
  await expectActiveTab(page, "Início");
  await expectTabs(page, ["Início", "Configurações"]);
});

test("sessão expirada: login e as guias de volta (CA-18.6)", async ({ page }) => {
  const { code } = await open(page);
  await openInNewTab(page, TASKS);
  await openSettings(page, "Seções");
  await page.context().clearCookies({ name: "sessionid" });

  // A próxima ação numa guia: a consulta antes de desativar responde 401.
  await panel(page).getByRole("switch", { name: "Senhas" }).click();

  await expect(page).toHaveURL(/\/entrar\?next=%2Fconfiguracoes%2Fsecoes$/);
  await fillLogin(page, code);
  await heading(page, "Seções");
  await expectTabs(page, ["Início", TASKS, "Seções"]);
  await expectActiveTab(page, "Seções");
  await checkState(page);
});

test("o que muda numa guia aparece nas outras, sem recarregar (CA-18.7)", async ({ page }) => {
  await open(page);
  await openSettings(page, "Seções");
  await openSettings(page, "Seções");
  await page.evaluate(() => {
    Object.assign(window, { semRecarga: true });
  });
  const ai = () => panel(page).getByRole("switch", { name: "IA" });

  await ai().click();
  await expect(ai()).toHaveAttribute("aria-checked", "true");
  await selectTab(page, "Seções", 0);
  await expect(ai()).toHaveAttribute("aria-checked", "true");

  await openSettings(page, "Perfil");
  await nameField(page).fill("Nome Novo");
  await panel(page).getByRole("button", { name: "Salvar" }).click();
  await expect(panel(page).getByText("Perfil atualizado.")).toBeVisible();
  await selectTab(page, "Início");
  await heading(page, "Olá, Nome Novo!");
  expect(await page.evaluate(() => "semRecarga" in window)).toBe(true);
});

test("teclado: setas, Enter, Alt+T, Alt+1 e Alt+W; 8 guias no máximo (CA-18.4, CA-18.8)", async ({
  page,
}) => {
  await open(page);
  await openInNewTab(page, TASKS);
  await openInNewTab(page, EXAMS);

  if (!isMobile(page)) {
    await page.getByRole("tab", { name: EXAMS }).focus();
    await page.keyboard.press("ArrowLeft");
    await expectActiveTab(page, TASKS);
    await expect(page.getByRole("tab", { name: TASKS })).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/\/tarefas$/);
    await page.keyboard.press("Alt+KeyW");
    await expectTabs(page, ["Início", EXAMS]);
    await expect(page.getByRole("tab", { name: EXAMS })).toBeFocused();
  } else {
    await selectTab(page, TASKS);
    await page.keyboard.press("Alt+KeyW");
    await expectTabs(page, ["Início", EXAMS]);
  }
  await page.keyboard.press("Alt+Digit1");
  await expectActiveTab(page, "Início");

  for (let count = 2; count < 8; count++) await page.keyboard.press("Alt+KeyT");
  const full = ["Início", EXAMS, ...Array<string>(6).fill("Início")];
  await expectTabs(page, full);
  await page.getByRole("button", { name: "Nova guia" }).click();
  await expect(page.getByText("Limite de 8 guias. Feche uma para abrir outra.")).toBeVisible();
  await expectTabs(page, full);
  await checkState(page);
  if (!isMobile(page)) {
    // Alvos de toque e a guia ativa à vista na barra que rola.
    const active = appTabs(page).and(page.locator("[aria-selected=true]"));
    await expect(active).toBeInViewport();
    expect((await active.boundingBox())?.height).toBeGreaterThanOrEqual(44);
  }
});

test("os atalhos levam o foco à guia ativada (CA-18.8)", async ({ page }) => {
  await open(page);
  await openSettings(page, "Perfil");
  await openInNewTab(page, TASKS);
  await heading(page, TASKS);
  // No celular a barra está oculta: o foco vai para a lista suspensa.
  const expectFocusOnActive = async (name: string) => {
    await expectActiveTab(page, name);
    if (isMobile(page)) {
      await expect(tabSelect(page)).toBeFocused();
      return;
    }
    const tab = appTabs(page).and(page.locator("[aria-selected=true]"));
    await expect(tab).toBeFocused();
    await expect(tab).toHaveAttribute("tabindex", "0");
  };

  // Com o foco na barra (ou na lista), o Enter seguinte não volta à guia anterior.
  const bar = isMobile(page) ? tabSelect(page) : page.getByRole("tab", { name: TASKS });
  await bar.focus();
  await page.keyboard.press("Alt+Digit1");
  await expectFocusOnActive("Início");
  await page.keyboard.press("Enter");
  await expectActiveTab(page, "Início");
  await heading(page, /^Olá, /);

  // Com o foco num campo da guia que se esconde, ele não cai no body.
  await selectTab(page, "Perfil");
  await nameField(page).click();
  await page.keyboard.press("Alt+Digit1");
  await expectFocusOnActive("Início");
  await page.keyboard.press("Alt+Digit2");
  await expectFocusOnActive("Perfil");
  await nameField(page).click();
  await page.keyboard.press("Alt+KeyT");
  await expectTabs(page, ["Início", "Perfil", TASKS, "Início"]);
  await expectFocusOnActive("Início");
  await checkState(page);
});

test("uma rota adulterada no sessionStorage não tira ninguém do app (RF18.8)", async ({ page }) => {
  await open(page);
  await openInNewTab(page, TASKS);
  await heading(page, TASKS);
  await page.evaluate(() => {
    const saved = JSON.parse(sessionStorage.getItem("sigp_tabs_v1") ?? "") as {
      tabs: { id: string; path: string }[];
    };
    saved.tabs.push(
      { id: "t7", path: "/configuracoes/../../entrar" },
      { id: "t8", path: "/configuracoes/%2e%2e/%2e%2e/entrar" },
      { id: "t9", path: String.raw`/configuracoes/\..\..\entrar` },
    );
    sessionStorage.setItem("sigp_tabs_v1", JSON.stringify(saved));
  });

  await page.reload();
  await heading(page, TASKS);

  await expectTabs(page, ["Início", TASKS]);
  for (const name of ["Início", TASKS]) {
    await selectTab(page, name);
    await expect(page).not.toHaveURL(/\/entrar/);
  }
  await expectTabs(page, ["Início", TASKS]);
});

test("a raiz com query ou âncora abre uma guia só (RF18.1)", async ({ page, context }) => {
  await createAccount(page);
  // Cada aba do navegador começa sem guias salvas.
  for (const [tab, url] of [
    [page, "/?x=1"],
    [await context.newPage(), "/#abc"],
  ] as const) {
    await tab.goto(url);
    await heading(tab, /^Olá, /);

    await expectTabs(tab, ["Início"]);
    // O endereço pedido fica, na única guia; ela não tem o que fechar.
    expect(new URL(tab.url()).href.endsWith(url)).toBe(true);
    await expect(tab.locator("[data-testid^=close-]")).toHaveCount(0);
  }
});

test("celular: a lista suspensa troca, abre e fecha (RF18.11)", async ({ page }) => {
  test.skip(!isMobile(page), "abaixo de 768 px");
  await open(page);
  await expect(page.getByRole("tablist")).toBeHidden();
  await openInNewTab(page, TASKS);
  await expectActiveTab(page, TASKS);
  await selectTab(page, "Início");
  await heading(page, /^Olá, /);
  await page.getByRole("button", { name: "Nova guia" }).click();
  await expectTabs(page, ["Início", TASKS, "Início"]);
  await selectTab(page, TASKS);
  await checkState(page);

  await page.getByRole("button", { name: `Fechar guia ${TASKS}` }).focus();
  await page.keyboard.press("Enter");

  await expectTabs(page, ["Início", "Início"]);
  // O botão sumiu com a guia ou passou à vizinha: o foco não se perde.
  await expect
    .poll(() => page.evaluate(() => document.activeElement === document.body))
    .toBe(false);
  for (const control of [tabSelect(page), page.getByRole("button", { name: "Nova guia" })]) {
    expect((await control.boundingBox())?.height).toBeGreaterThanOrEqual(44);
  }
  await checkState(page);
});

test("desativar uma seção fecha a guia dela (RF18.12)", async ({ page }) => {
  await open(page);
  await openInNewTab(page, TASKS);
  await openSettings(page, "Seções");

  await panel(page).getByRole("switch", { name: TASKS }).click();

  await expect(
    page.getByText(`A seção ${TASKS} foi desativada; a guia dela foi fechada.`),
  ).toBeVisible();
  await expectTabs(page, ["Início", "Seções"]);
  await expectActiveTab(page, "Seções");
  await checkState(page);
});

test("recarregar restaura as guias; o link copiado abre a mesma tela (RF18.8)", async ({
  page,
  context,
}) => {
  await open(page);
  await openInNewTab(page, TASKS);
  await openInNewTab(page, EXAMS);
  await selectTab(page, TASKS);

  await page.reload();

  await heading(page, TASKS);
  await expectTabs(page, ["Início", TASKS, EXAMS]);
  await expectActiveTab(page, TASKS);

  // Outra aba do navegador: a sessão vale, e as guias dela começam do Início.
  const copy = await context.newPage();
  await copy.goto(page.url());
  await heading(copy, TASKS);
  await expectTabs(copy, ["Início", TASKS]);
  // Uma tela pública digitada no endereço fica fora das guias.
  await copy.goto("/privacidade");
  await expect(copy.getByRole("heading", { level: 1 })).toHaveText("Política de privacidade");
  await expect(copy.getByRole("button", { name: "Nova guia" })).toHaveCount(0);
});
