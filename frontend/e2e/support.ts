import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { expect, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";

/** Senha das contas descartáveis dos testes. */
export const PASSWORD = "Senha-forte-de-E2E-2026"; // gitleaks:allow - senha fictícia de teste

/** Onde o Django de desenvolvimento grava os e-mails (backend em arquivo). */
export const MAIL_DIR =
  process.env.E2E_MAIL_DIR ?? fileURLToPath(new URL("../../.mail", import.meta.url));

/** E-mail único e curto (um cabeçalho longo seria quebrado em duas linhas). */
export function uniqueEmail(): string {
  return `e2e-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}@example.com`;
}

export interface Account {
  code: string;
  email: string;
}

/** Cabeçalho de CSRF para escrever pela API com os cookies do navegador. */
async function csrfHeaders(page: Page): Promise<Record<string, string>> {
  const cookies = await page.context().cookies();
  return { "X-CSRFToken": cookies.find((item) => item.name === "csrftoken")?.value ?? "" };
}

/** Conclui o onboarding (ou troca a escolha) pela API, com as seções informadas. */
export async function completeOnboarding(page: Page, sections: string[] = []): Promise<void> {
  const response = await page.request.put("/api/v1/sections/", {
    headers: await csrfHeaders(page),
    data: { enabled: sections },
  });
  expect(response.status(), await response.text()).toBe(200);
}

/** POST na API com a sessão do navegador (dados de partida e recusas). */
export async function postApi(page: Page, path: string, data: object) {
  return page.request.post(path, { headers: await csrfHeaders(page), data });
}

/**
 * Grava o tema na conta pela API; com sessão, é ele que vale (CA-04.4). Também
 * grava o cookie que o app grava ao trocar o tema (`lib/theme.ts`): em produção a
 * `spa_shell` já entrega o `data-theme` da conta, mas no Vite a primeira pintura lê
 * o cookie; sem ele, a tela nasce clara e troca depois da sessão, no meio da
 * transição de cor das telas, o que o axe pode pegar (foi uma falha intermitente
 * do tema escuro em lists.spec.ts).
 */
export async function setAccountTheme(page: Page, theme: "light" | "dark"): Promise<void> {
  const response = await page.request.patch("/api/v1/me/", {
    headers: await csrfHeaders(page),
    data: { theme },
  });
  expect(response.status(), await response.text()).toBe(200);
  await page.context().addCookies([
    {
      name: "sigp_theme",
      value: theme,
      url: process.env.E2E_BASE_URL ?? "http://127.0.0.1:5173",
    },
  ]);
}

/**
 * Cria uma conta pela API; o contexto do navegador fica logado nela. Por padrão o
 * onboarding já sai concluído com `sections`; `onboard: false` o deixa pendente.
 */
export async function createAccount(
  page: Page,
  { onboard = true, sections = [] }: { onboard?: boolean; sections?: string[] } = {},
): Promise<Account> {
  await page.request.get("/api/v1/auth/session/");
  const email = uniqueEmail();
  const response = await page.request.post("/api/v1/auth/signup/", {
    headers: await csrfHeaders(page),
    data: {
      full_name: "Pessoa de Teste",
      email,
      password: PASSWORD,
      password_confirm: PASSWORD,
      accept_privacy: true,
    },
  });
  expect(response.status(), await response.text()).toBe(201);
  const body = (await response.json()) as { user: { code: string } };
  if (onboard) await completeOnboarding(page, sections);
  return { code: body.user.code, email };
}

export const isDesktop = (page: Page) => (page.viewportSize()?.width ?? 0) >= 1024;

export const sidebar = (page: Page) => page.locator("#menu-lateral");

const openMenu = (page: Page) => page.getByRole("button", { name: "Abrir menu" }).click();

/** Vai a um destino pela sidebar, abrindo a gaveta quando ela existe. */
export async function goTo(page: Page, name: string): Promise<void> {
  if (!isDesktop(page)) await openMenu(page);
  await sidebar(page).getByRole("link", { name, exact: true }).click();
}

/** Os destinos da sidebar, na ordem; fecha a gaveta se a abriu. */
export async function expectMenu(page: Page, names: string[]): Promise<void> {
  if (!isDesktop(page)) await openMenu(page);
  await expect(
    sidebar(page).getByRole("navigation", { name: "Principal" }).getByRole("link"),
  ).toHaveText(names);
  if (!isDesktop(page)) await page.keyboard.press("Escape");
}

/** Título da tela, sem violações graves e sem rolagem horizontal. */
export async function checkScreen(page: Page, heading: string | RegExp): Promise<void> {
  await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
  await expectNoOverflow(page);
  await expectAccessible(page);
}

export async function signOut(page: Page): Promise<void> {
  if ((page.viewportSize()?.width ?? 0) < 1024) {
    await page.getByRole("button", { name: "Abrir menu" }).click();
  }
  await page.getByRole("button", { name: "Sair" }).click();
}

export async function fillLogin(page: Page, code: string, password = PASSWORD): Promise<void> {
  await page.getByLabel(/^Usuário/).fill(code);
  await page.getByLabel(/^Senha/).fill(password);
  await page.getByRole("button", { name: "Entrar" }).click();
}

export async function fillSignup(page: Page, email: string): Promise<void> {
  await page.getByLabel(/^Nome completo/).fill("Pessoa de Teste");
  await page.getByLabel(/^E-mail/).fill(email);
  await page.getByLabel(/^Senha/).fill(PASSWORD);
  await page.getByLabel(/^Confirme a senha/).fill(PASSWORD);
}

function decodeQuotedPrintable(text: string): string {
  return text
    .replace(/=\r?\n/g, "")
    .replace(/=([0-9A-F]{2})/g, (_, hex: string) => String.fromCharCode(parseInt(hex, 16)));
}

function findResetLink(email: string): string | undefined {
  const files = readdirSync(MAIL_DIR).filter((name) => name.endsWith(".log"));
  for (const file of files) {
    for (const message of readFileSync(`${MAIL_DIR}/${file}`, "utf8").split(/^-{79}$/m)) {
      if (!message.includes(`To: ${email}\n`)) continue;
      return /https?:\/\/\S+\/redefinir-senha\/\S+/.exec(decodeQuotedPrintable(message))?.[0];
    }
  }
  return undefined;
}

/** Espera o e-mail de recuperação e devolve o link dele. */
export async function resetLinkFor(email: string): Promise<URL> {
  await expect.poll(() => findResetLink(email), { message: `e-mail para ${email}` }).toBeTruthy();
  return new URL(findResetLink(email) ?? "");
}

/** O painel da guia à vista; os ocultos ficam fora. */
export const panel = (page: Page) => page.getByRole("tabpanel");

/** Abaixo de 768 px a barra vira uma lista suspensa (RF18.11). */
export const isMobile = (page: Page) => (page.viewportSize()?.width ?? 0) < 768;

export const tabSelect = (page: Page) => page.getByRole("combobox", { name: "Guia atual" });

/**
 * As guias do app, na barra. Telas como Exames e Finanças têm guias próprias
 * (`role="tab"`), que não entram nestas contagens.
 */
export const appTabs = (page: Page) =>
  page.getByRole("tablist", { name: "Guias abertas" }).getByRole("tab");

/** Os rótulos das guias abertas, na ordem. */
export async function expectTabs(page: Page, names: string[]): Promise<void> {
  const items = isMobile(page) ? tabSelect(page).locator("option") : appTabs(page);
  await expect(items).toHaveText(names);
}

/** A guia ativa, pelo rótulo. */
export async function expectActiveTab(page: Page, name: string): Promise<void> {
  if (isMobile(page)) {
    await expect(tabSelect(page).locator("option:checked")).toHaveText(name);
    return;
  }
  await expect(appTabs(page).and(page.locator("[aria-selected=true]"))).toHaveText(name);
}

/** Troca de guia pela barra ou pela lista suspensa; `index` separa rótulos iguais. */
export async function selectTab(page: Page, name: string, index = 0): Promise<void> {
  if (isMobile(page)) {
    const values = await tabSelect(page)
      .locator("option", { hasText: new RegExp(`^${name}$`) })
      .evaluateAll((options) => options.map((option) => (option as HTMLOptionElement).value));
    await tabSelect(page).selectOption(values[index] ?? "");
  } else {
    await page
      .getByRole("tablist", { name: "Guias abertas" })
      .getByRole("tab", { name, exact: true })
      .nth(index)
      .click();
  }
  await expectActiveTab(page, name);
}

/** Fecha a guia ativa pelo botão que a largura oferece. */
export async function closeActiveTab(page: Page): Promise<void> {
  if (isMobile(page)) {
    await page.getByRole("button", { name: /^Fechar guia / }).click();
  } else {
    await appTabs(page)
      .and(page.locator("[aria-selected=true]"))
      .locator("[data-testid^=close-]")
      .click();
  }
}

/** Ctrl+clique (ou clique do meio) num item da sidebar: guia interna nova. */
export async function openInNewTab(
  page: Page,
  name: string,
  gesture: "ctrl" | "middle" = "ctrl",
): Promise<void> {
  if (!isDesktop(page)) await page.getByRole("button", { name: "Abrir menu" }).click();
  const link = sidebar(page).getByRole("link", { name, exact: true });
  if (gesture === "ctrl") await link.click({ modifiers: ["Control"] });
  else await link.click({ button: "middle" });
}
