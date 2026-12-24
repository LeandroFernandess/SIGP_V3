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
