/*
 * Jornadas J3, J3b e J3c (PRD §18.2) com o Google simulado: o servidor precisa
 * rodar com GOOGLE_OAUTH_SIMULATED=true. Quem "é" a pessoa no Google vem de um
 * cookie que só o simulador lê.
 */
import { expect, test, type Page } from "@playwright/test";

import { expectAccessible } from "./axe";
import {
  checkScreen,
  createAccount,
  expectMenu,
  fillLogin,
  PASSWORD,
  signOut,
  uniqueEmail,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const SECURITY = "/configuracoes/seguranca";

/** Escolhe a conta que o Google simulado vai devolver. */
async function chooseGoogleAccount(page: Page, baseURL: string | undefined, email: string) {
  const identity = new URLSearchParams({
    email,
    name: "Pessoa do Google",
    given_name: "Pessoa",
    family_name: "do Google",
  });
  await page
    .context()
    .addCookies([{ name: "sigp_google_simulado", value: identity.toString(), url: baseURL ?? "" }]);
}

const continueWithGoogle = (page: Page) =>
  page.getByRole("button", { name: "Continuar com Google" }).click();

/** Confirma a senha atual no diálogo que antecede vincular ou desvincular (RF01.5b). */
async function confirmCurrentPassword(page: Page) {
  const dialog = page.getByRole("dialog", { name: "Confirme sua senha" });
  await expect(dialog).toBeVisible();
  await dialog.getByLabel(/^Senha atual/).fill(PASSWORD);
  await dialog.getByRole("button", { name: "Confirmar", exact: true }).click();
  await expect(dialog).toHaveCount(0);
}

/** Primeiro acesso pelo Google: aceite, código e onboarding sem seções. Termina no Início. */
async function createGoogleAccount(page: Page): Promise<string> {
  await page.goto("/entrar");
  await continueWithGoogle(page);
  await expect(page).toHaveURL(/\/aceite$/);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Continuar" }).click();
  await expect(page).toHaveURL(/\/seu-codigo$/);
  const code = await page.getByTestId("codigo").innerText();
  await page.getByRole("button", { name: "Continuar" }).click();
  await expect(page).toHaveURL(/\/boas-vindas\/secoes$/);
  await page.getByRole("button", { name: "Concluir" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /^Olá, / })).toBeVisible();
  return code;
}

test("J3: primeiro acesso pelo Google com aceite e código; o segundo entra direto", async ({
  page,
  baseURL,
}) => {
  await chooseGoogleAccount(page, baseURL, uniqueEmail());
  await page.goto("/entrar");
  await checkScreen(page, "Entrar");

  await continueWithGoogle(page);

  await expect(page).toHaveURL(/\/aceite$/);
  await checkScreen(page, "Política de privacidade");
  // Sem o aceite, o erro da API aparece na caixa de marcação (CA-17.1).
  await page.getByRole("button", { name: "Continuar" }).click();
  await expect(page.getByText("Aceite a política de privacidade para continuar.")).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Continuar" }).click();

  await expect(page).toHaveURL(/\/seu-codigo$/);
  await checkScreen(page, "Conta criada");
  const code = await page.getByTestId("codigo").innerText();
  expect(code).toMatch(/^SIGP\d{2,}$/);
  await page.getByRole("button", { name: "Continuar" }).click();
  await checkScreen(page, "Escolha suas seções");
  await page.getByRole("button", { name: /^Lista de tarefas / }).click();
  await page.getByRole("button", { name: "Concluir" }).click();
  await checkScreen(page, /^Olá, Pessoa do Google/);
  await expectMenu(page, ["Início", "Lista de tarefas", "Configurações"]);
  await signOut(page);
  await expect(page).toHaveURL(/\/entrar$/);

  await continueWithGoogle(page);

  // Sem aceite, código nem onboarding: direto ao Início da mesma conta.
  await expect(page.getByText(`Código ${code}`)).toBeVisible();
  await expect(page).toHaveURL(/\/$/);
});

test("J3b: conta Google define a senha depois de confirmar no Google", async ({
  page,
  baseURL,
}) => {
  const email = uniqueEmail();
  await chooseGoogleAccount(page, baseURL, email);
  const code = await createGoogleAccount(page);
  await page.goto("/configuracoes");
  await page.getByRole("link", { name: /Segurança/ }).click();
  await checkScreen(page, "Segurança");
  await expect(page.getByText(email)).toBeVisible();

  // Sem senha, o servidor recusa desvincular (CA-01.16).
  await page.getByRole("button", { name: "Desvincular Google" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Desvincular", exact: true }).click();
  await expect(page.getByText("Defina uma senha antes de desvincular o Google.")).toBeVisible();

  // Outra conta Google não confirma a identidade nem troca de usuário (CA-01.14).
  await chooseGoogleAccount(page, baseURL, uniqueEmail());
  await page.getByRole("button", { name: "Confirmar com o Google" }).click();
  await expect(page.getByText("Essa não é a conta Google vinculada")).toBeVisible();
  await expect(page).toHaveURL(new RegExp(`${SECURITY}$`));
  await expect(page.getByLabel(/^Nova senha/)).toHaveCount(0);

  await chooseGoogleAccount(page, baseURL, email);
  await page.getByRole("button", { name: "Confirmar com o Google" }).click();
  await expect(page.getByText("Identidade confirmada.")).toBeVisible();
  await checkScreen(page, "Segurança");
  await page.getByLabel(/^Nova senha/).fill(PASSWORD);
  await page.getByLabel(/^Confirme a nova senha/).fill(PASSWORD);
  await page.getByRole("button", { name: "Definir senha" }).click();
  await expect(page.getByText("Senha definida.")).toBeVisible();
  await expectAccessible(page);

  await signOut(page);
  await expect(page).toHaveURL(/\/entrar$/);
  await fillLogin(page, code);

  await checkScreen(page, /^Olá, /);
  await expect(page.getByText(`Código ${code}`)).toBeVisible();
});

test("J3c: conta local vincula o Google e depois entra por ele na mesma conta", async ({
  page,
  baseURL,
}) => {
  const { code } = await createAccount(page);
  // O e-mail do Google pode ser outro: o vínculo é pela conta, não pelo e-mail.
  const googleEmail = uniqueEmail();
  await chooseGoogleAccount(page, baseURL, googleEmail);
  await page.goto(SECURITY);
  await checkScreen(page, "Segurança");
  await expect(page.getByRole("heading", { level: 2, name: "Trocar senha" })).toBeVisible();

  // RF01.5b: a senha atual é pedida antes de vincular; só depois aparece o formulário do Google.
  await page.getByRole("button", { name: "Vincular Google" }).click();
  await confirmCurrentPassword(page);
  const linkForm = page.locator('form[action="/_allauth/browser/v1/auth/provider/redirect"]');
  await expect(linkForm).toBeVisible();
  await linkForm.getByRole("button", { name: "Vincular Google" }).click();

  await expect(page.getByText("Google vinculado.")).toBeVisible();
  await expect(page.getByText(googleEmail)).toBeVisible();
  await expect(page).toHaveURL(new RegExp(`${SECURITY}$`));
  await checkScreen(page, "Segurança");
  await signOut(page);
  await expect(page).toHaveURL(/\/entrar$/);

  await continueWithGoogle(page);

  await expect(page.getByText(`Código ${code}`)).toBeVisible();

  // Com senha definida, dá para desvincular — também depois de confirmar a senha.
  await page.goto(SECURITY);
  await page.getByRole("button", { name: "Desvincular Google" }).click();
  await confirmCurrentPassword(page);
  await page.getByRole("button", { name: "Desvincular", exact: true }).click();
  await expect(page.getByText("Google desvinculado.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Vincular Google" })).toBeVisible();
});

test("e-mail de uma conta local não entra pelo Google (CA-01.8)", async ({ page, baseURL }) => {
  const { email } = await createAccount(page);
  await page.context().clearCookies();
  await chooseGoogleAccount(page, baseURL, email);
  await page.goto("/entrar");

  await continueWithGoogle(page);

  await expect(page).toHaveURL(/\/retorno-google\?.*erro=email_em_uso/);
  await checkScreen(page, "Entrar com Google");
  await expect(
    page.getByText(
      "Já existe uma conta com este e-mail. Entre com seu usuário e senha e vincule o Google em Configurações → Segurança.",
    ),
  ).toBeVisible();
  await page.goto("/configuracoes");
  await expect(page).toHaveURL(/\/entrar\?next=%2Fconfiguracoes$/);
});
