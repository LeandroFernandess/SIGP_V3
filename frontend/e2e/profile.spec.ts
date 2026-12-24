/*
 * Perfil completo (Sprint 5): foto (CA-04.1 a CA-04.3), tema (CA-04.4) e troca de
 * senha (CA-05.1). As imagens são geradas no próprio teste; nada sai para a rede.
 */
import { crc32, deflateSync } from "node:zlib";

import { expect, test, type Page } from "@playwright/test";

import { expectAccessible } from "./axe";
import {
  checkScreen,
  createAccount,
  expectTabs,
  fillLogin,
  goTo,
  isDesktop,
  openInNewTab,
  panel,
  PASSWORD,
  selectTab,
  sidebar,
  signOut,
} from "./support";

test.use({ contextOptions: { reducedMotion: "reduce" } });

const AVATAR = "/api/v1/me/avatar/";
const LIGHT = "rgb(253, 247, 218)";
const DARK = "rgb(17, 14, 12)";

function chunk(type: string, data: Buffer): Buffer {
  const body = Buffer.concat([Buffer.from(type, "ascii"), data]);
  const result = Buffer.alloc(body.length + 8);
  result.writeUInt32BE(data.length, 0);
  body.copy(result, 4);
  result.writeUInt32BE(crc32(body), body.length + 4);
  return result;
}

/** Um PNG RGB de uma cor só. */
function png(width: number, height: number, color = [30, 120, 90]): Buffer {
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  header.set([8, 2, 0, 0, 0], 8);
  const row = Buffer.concat([Buffer.from([0]), Buffer.from(Array(width).fill(color).flat())]);
  const pixels = deflateSync(Buffer.concat(Array<Buffer>(height).fill(row)));
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk("IHDR", header),
    chunk("IDAT", pixels),
    chunk("IEND", Buffer.alloc(0)),
  ]);
}

const file = (name: string, buffer: Buffer) => ({ name, mimeType: "image/png", buffer });

/** A foto (ou as iniciais) no rodapé da sidebar, abrindo a gaveta se preciso. */
async function checkSidebarAvatar(page: Page, tag: "IMG" | "svg"): Promise<void> {
  if (!isDesktop(page)) await page.getByRole("button", { name: "Abrir menu" }).click();
  const avatar = sidebar(page).locator(".rounded-full");
  await expect(avatar).toBeVisible();
  expect(await avatar.evaluate((element) => element.tagName)).toBe(tag);
  if (!isDesktop(page)) await page.keyboard.press("Escape");
}

async function accountTheme(page: Page): Promise<string> {
  const response = await page.request.get("/api/v1/me/");
  return ((await response.json()) as { theme: string }).theme;
}

test("foto: avisar, recusar, enviar, trocar e remover (CA-04.1 a CA-04.3)", async ({
  page,
  browser,
  baseURL,
}) => {
  await createAccount(page);
  const uploads: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "POST" && request.url().endsWith(AVATAR)) uploads.push(request.url());
  });
  await page.goto("/");
  await goTo(page, "Configurações");
  await page.getByRole("link", { name: /^Foto e tema/ }).click();
  await checkScreen(page, "Foto e tema");
  await checkSidebarAvatar(page, "svg");

  // Avisos antes do envio: nenhum destes chega à API.
  const chooser = page.getByLabel("Escolher foto");
  await chooser.setInputFiles(file("nota.txt", Buffer.from("texto")));
  await expect(
    page.getByText("Tipo de arquivo não aceito. Envie JPEG, PNG ou WebP."),
  ).toBeVisible();
  await chooser.setInputFiles(file("grande.png", Buffer.alloc(2 * 1024 * 1024 + 1)));
  await expect(page.getByText("A foto deve ter no máximo 2 MB.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Salvar foto" })).toHaveCount(0);
  await expectAccessible(page);
  expect(uploads).toEqual([]);

  // O nome diz PNG, o conteúdo não: quem recusa é o servidor (CA-04.2).
  await chooser.setInputFiles(file("falsa.png", Buffer.from("isto não é uma imagem")));
  await page.getByRole("button", { name: "Salvar foto" }).click();
  await expect(page.getByText("O conteúdo do arquivo não é um PNG válido.")).toBeVisible();
  await expect(chooser).toBeFocused();
  await expectAccessible(page);

  await chooser.setInputFiles(file("foto.png", png(800, 600)));
  const preview = page.getByRole("img", { name: "Prévia da foto escolhida" });
  await expect(preview).toHaveJSProperty("naturalWidth", 800);
  await checkScreen(page, "Foto e tema");
  await page.getByRole("button", { name: "Salvar foto" }).click();

  await expect(page.getByText("Foto atualizada.")).toBeVisible();
  await expect(page.getByLabel("Trocar foto")).toBeFocused();
  const photo = panel(page).getByRole("img", { name: "Pessoa de Teste" });
  // Regravada pelo servidor: no máximo 512 px, na proporção original.
  await expect(photo).toHaveJSProperty("naturalWidth", 512);
  await expect(photo).toHaveJSProperty("naturalHeight", 384);
  await checkSidebarAvatar(page, "IMG");
  await checkScreen(page, "Foto e tema");

  const first = (await photo.getAttribute("src")) ?? "";
  const served = await page.request.get(first);
  expect(served.status()).toBe(200);
  expect(served.headers()["content-type"]).toBe("image/webp");
  expect(served.headers()["cache-control"]).toBe("private, no-store");
  expect(served.headers()["x-content-type-options"]).toBe("nosniff");

  // Sem sessão, e com outra conta, o mesmo endereço não entrega a foto.
  const stranger = await browser.newContext({ baseURL: baseURL ?? "" });
  expect((await stranger.request.get(first)).status()).toBe(401);
  const other = await stranger.newPage();
  await createAccount(other);
  expect((await other.request.get(first)).status()).toBe(404);
  await stranger.close();

  await page.getByLabel("Trocar foto").setInputFiles(file("outra.png", png(64, 64, [200, 80, 40])));
  await page.getByRole("button", { name: "Salvar foto" }).click();
  await expect(photo).toHaveJSProperty("naturalWidth", 64);
  expect(await photo.getAttribute("src")).not.toBe(first);

  await page.goto("/configuracoes/perfil");
  await checkScreen(page, "Perfil");
  await expect(panel(page).getByRole("img", { name: "Pessoa de Teste" })).toHaveJSProperty(
    "naturalWidth",
    64,
  );
  await panel(page).getByRole("link", { name: "Trocar a foto" }).click();

  await page.getByRole("button", { name: "Remover foto" }).click();
  const dialog = page.getByRole("dialog", { name: "Remover a foto?" });
  await expectAccessible(page);
  await dialog.getByRole("button", { name: "Remover" }).click();

  await expect(page.getByText("Foto removida.")).toBeVisible();
  await expect(page.getByLabel("Escolher foto")).toBeFocused();
  await expect(page.getByRole("button", { name: "Remover foto" })).toHaveCount(0);
  await checkSidebarAvatar(page, "svg");
  await checkScreen(page, "Foto e tema");
  expect((await page.request.get(AVATAR)).status()).toBe(404);
});

test("tema: vale nas guias, fica na conta e volta se a gravação falhar (CA-04.4)", async ({
  page,
  browser,
  baseURL,
}) => {
  const { code } = await createAccount(page, { sections: ["shopping"] });
  await page.goto("/");
  await openInNewTab(page, "Configurações");
  await page.getByRole("link", { name: /^Foto e tema/ }).click();
  await checkScreen(page, "Foto e tema");
  const toggle = page.getByRole("switch", { name: "Tema escuro" });
  const html = page.locator("html");
  const body = page.locator("body");
  const saved = () =>
    page.waitForResponse(
      (response) =>
        response.request().method() === "PATCH" && response.url().endsWith("/api/v1/me/"),
    );

  let response = saved();
  await toggle.click();
  await expect(body).toHaveCSS("background-color", DARK);
  expect((await response).status()).toBe(200);
  await checkScreen(page, "Foto e tema");
  await selectTab(page, "Início");
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expect(body).toHaveCSS("background-color", DARK);

  // Sem o cookie, só a conta lembra.
  await page.context().clearCookies({ name: "sigp_theme" });
  await page.reload();
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expectTabs(page, ["Início", "Foto e tema"]);
  expect(await accountTheme(page)).toBe("dark");

  // Em outro navegador, o login aplica o tema da conta.
  const elsewhere = await browser.newContext({ baseURL: baseURL ?? "" });
  const second = await elsewhere.newPage();
  await second.goto("/entrar");
  await expect(second.locator("body")).toHaveCSS("background-color", LIGHT);
  await fillLogin(second, code);
  await expect(second.locator("body")).toHaveCSS("background-color", DARK);
  await elsewhere.close();

  response = saved();
  await page.getByRole("button", { name: "Usar tema claro" }).click();
  await expect(body).toHaveCSS("background-color", LIGHT);
  expect((await response).status()).toBe(200);
  await page.reload();
  await expect(html).toHaveAttribute("data-theme", "light");
  expect(await accountTheme(page)).toBe("light");

  await page.route("**/api/v1/me/", (route) =>
    route.request().method() === "PATCH"
      ? route.fulfill({
          status: 500,
          json: { code: "server_error", detail: "Erro interno.", fields: {} },
        })
      : route.continue(),
  );
  await page.getByRole("button", { name: "Usar tema escuro" }).click();
  await expect(page.getByText(/Não foi possível salvar o tema/)).toBeVisible();
  await expect(body).toHaveCSS("background-color", LIGHT);
  await expectAccessible(page);
  await page.unroute("**/api/v1/me/");

  await signOut(page);
  await expect(page.getByRole("heading", { level: 1, name: "Entrar" })).toBeVisible();
});

test("trocar a senha mantém esta sessão e encerra as outras (CA-05.1)", async ({
  page,
  browser,
  baseURL,
}) => {
  const { code } = await createAccount(page);
  const elsewhere = await browser.newContext({ baseURL: baseURL ?? "" });
  const second = await elsewhere.newPage();
  await second.goto("/entrar");
  await fillLogin(second, code);
  await expect(second.getByRole("heading", { level: 1, name: /^Olá, / })).toBeVisible();

  await page.goto("/configuracoes/seguranca");
  await checkScreen(page, "Segurança");
  await expect(page.getByRole("heading", { level: 2, name: "Trocar senha" })).toBeVisible();
  const newPassword = "Outra-senha-forte-de-E2E-2027"; // gitleaks:allow - senha fictícia de teste
  const current = page.getByLabel(/^Senha atual/);
  const next = page.getByLabel(/^Nova senha/);
  const confirm = page.getByLabel(/^Confirme a nova senha/);
  const submit = page.getByRole("button", { name: "Trocar senha" });

  // A senha nova precisa ser diferente da atual (CA-05.3).
  await current.fill(PASSWORD);
  await next.fill(PASSWORD);
  await confirm.fill(PASSWORD);
  await submit.click();
  await expect(page.getByText("A nova senha deve ser diferente da senha atual.")).toBeVisible();
  await expect(next).toHaveAttribute("aria-invalid", "true");
  await expect(next).toBeFocused();
  await expectAccessible(page);

  // Confirmação diferente: a senha atual certa não conta no limite de tentativas.
  await current.fill(PASSWORD);
  await next.fill(newPassword);
  await confirm.fill(`${newPassword}!`);
  await submit.click();
  await expect(confirm).toHaveAttribute("aria-invalid", "true");
  await expect(confirm).toBeFocused();
  await expectAccessible(page);

  await confirm.fill(newPassword);
  await submit.click();
  await expect(page.getByText(/^Senha trocada\./)).toBeVisible();
  await expect(current).toHaveValue("");
  await checkScreen(page, "Segurança");

  const signedIn = async (target: Page) => {
    const response = await target.request.get("/api/v1/auth/session/");
    return ((await response.json()) as { user: unknown }).user !== null;
  };
  expect(await signedIn(page)).toBe(true);
  expect(await signedIn(second)).toBe(false);
  await elsewhere.close();

  await signOut(page);
  await fillLogin(page, code, newPassword);
  await expect(page.getByRole("heading", { level: 1, name: /^Olá, / })).toBeVisible();
});
