import { expect, test, type Page } from "@playwright/test";

import { expectAccessible, expectNoOverflow } from "./axe";
import {
  createAccount,
  fillLogin,
  fillSignup,
  PASSWORD,
  resetLinkFor,
  uniqueEmail,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

/** Título da tela, sem violações graves e sem rolagem horizontal. */
async function checkScreen(page: Page, heading: string | RegExp) {
  await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
  await expectNoOverflow(page);
  await expectAccessible(page);
}

async function signOut(page: Page) {
  if ((page.viewportSize()?.width ?? 0) < 1024) {
    await page.getByRole("button", { name: "Abrir menu" }).click();
  }
  await page.getByRole("button", { name: "Sair" }).click();
}

test("J1: cadastro, tela do código e onboarding", async ({ page }) => {
  await page.goto("/entrar");
  await checkScreen(page, "Entrar");
  await page.getByRole("link", { name: "Criar conta" }).click();
  await checkScreen(page, "Criar conta");

  // Sem o aceite, o erro da API aparece na caixa de marcação.
  await fillSignup(page, uniqueEmail());
  await page.getByRole("button", { name: "Criar conta" }).click();
  await expect(page.getByText("Aceite a política de privacidade")).toBeVisible();
  await expect(page.getByRole("checkbox")).toBeFocused();
  await expectAccessible(page);

  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Criar conta" }).click();

  await checkScreen(page, "Conta criada");
  const code = await page.getByTestId("codigo").innerText();
  expect(code).toMatch(/^SIGP\d{2,}$/);
  await page.getByRole("link", { name: "Continuar" }).click();

  await expect(page).toHaveURL(/\/boas-vindas\/secoes$/);
  await checkScreen(page, "Escolha suas seções");
  await page.getByRole("link", { name: "Ir para o Início" }).click();
  await checkScreen(page, /^Olá, Pessoa de Teste/);
  await expect(page.getByText(`Código ${code}`)).toBeVisible();
});

test("login com o código em minúsculas volta à rota pedida (CA-01.4, CA-01.11)", async ({
  page,
}) => {
  const { code } = await createAccount(page);
  await page.context().clearCookies();

  await page.goto("/tarefas");
  await expect(page).toHaveURL(/\/entrar\?next=%2Ftarefas$/);
  // Campos vazios: erros por campo, sem contar no limite de tentativas.
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page.getByLabel(/^Usuário/)).toHaveAttribute("aria-invalid", "true");
  await expectAccessible(page);

  await fillLogin(page, code.toLowerCase());

  await expect(page).toHaveURL(/\/tarefas$/);
  await checkScreen(page, "Tarefas");
});

test("J9: recuperar a senha pelo e-mail e entrar com a nova", async ({ page }) => {
  const { code, email } = await createAccount(page);
  await page.context().clearCookies();
  const newPassword = `${PASSWORD}-nova`;

  await page.goto("/entrar");
  await page.getByRole("link", { name: "Esqueceu a senha?" }).click();
  await checkScreen(page, "Recuperar senha");
  await page.getByLabel(/^Código SIGP ou e-mail/).fill(code);
  await page.getByRole("button", { name: "Enviar link" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Se existir uma conta" })).toBeVisible();
  await expectAccessible(page);

  const link = await resetLinkFor(email);
  // O host do link é o FRONTEND_BASE_URL; o teste segue o caminho na própria origem.
  expect(link.pathname).toMatch(/^\/redefinir-senha\/[\w-]+\/[\w-]+\/$/);
  await page.goto(link.pathname);
  await checkScreen(page, "Redefinir senha");
  await page.getByLabel(/^Nova senha/).fill(newPassword);
  await page.getByLabel(/^Confirme a nova senha/).fill(newPassword);
  await page.getByRole("button", { name: "Salvar nova senha" }).click();

  await checkScreen(page, "Senha redefinida");
  await page.getByRole("link", { name: "Entrar" }).click();
  await fillLogin(page, code, newPassword);
  await checkScreen(page, /^Olá, /);
});

test("logout exige CSRF; com ele encerra a sessão em todas as guias (CA-01.10)", async ({
  page,
  context,
}) => {
  await createAccount(page);
  await page.goto("/configuracoes");
  await expect(page.getByRole("heading", { level: 1, name: "Configurações" })).toBeVisible();
  const otherTab = await context.newPage();
  await otherTab.goto("/");
  await expect(otherTab.getByRole("heading", { level: 1, name: /^Olá, / })).toBeVisible();

  const refused = await page.request.post("/api/v1/auth/logout/");
  expect(refused.status()).toBe(403);
  expect(await refused.json()).toMatchObject({ code: "csrf_failed" });

  await signOut(page);

  await expect(page).toHaveURL(/\/entrar$/);
  await checkScreen(page, "Entrar");
  expect((await page.request.post("/api/v1/auth/logout/")).status()).toBe(401);
  await otherTab.reload();
  await expect(otherTab).toHaveURL(/\/entrar$/);
});

test("duas abas e várias telas sem pedir login de novo (CA-01.17)", async ({ page, context }) => {
  // As guias internas são da Sprint 4B: aqui são telas e abas do navegador.
  await createAccount(page);
  const otherTab = await context.newPage();

  for (const [tab, path, heading] of [
    [page, "/", /^Olá, /],
    [otherTab, "/tarefas", "Tarefas"],
    [page, "/configuracoes", "Configurações"],
    [otherTab, "/senhas", "Senhas"],
  ] as const) {
    await tab.goto(path);
    await expect(tab.getByRole("heading", { level: 1, name: heading })).toBeVisible();
    await expect(tab).toHaveURL(new RegExp(`${path}$`));
  }
  await page.goto("/entrar");
  await expect(page).toHaveURL(/\/$/);
});

test("a política de privacidade é pública e acessível", async ({ page }) => {
  await page.goto("/privacidade");

  await checkScreen(page, "Política de privacidade");
  await expect(page.getByText("sigp_theme")).toBeVisible();
});
