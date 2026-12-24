/* Configurações → Segurança: definir senha e vincular o Google (RF01.5a, RF01.5b). */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { address, fakeApi, heading, json, noContent, refusal, renderAt, signedIn } from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SET = "POST /api/v1/auth/password/set/";
const REAUTH = "POST /api/v1/auth/reauth/";
const LIST = "GET /_allauth/browser/v1/account/providers";
const UNLINK = "DELETE /_allauth/browser/v1/account/providers";
const PATH = "/configuracoes/seguranca";
const REDIRECT_FORM = 'form[action="/_allauth/browser/v1/auth/provider/redirect"]';

const googleOnly = { ...signedIn, has_password: false };
const confirmed = { ...googleOnly, reauth_recent: true };
/** Conta com senha que acabou de confirmar a senha atual. */
const confirmedPassword = { ...signedIn, reauth_recent: true };

const account = {
  uid: "108",
  display: "ana@gmail.com",
  provider: { id: "google", name: "Google" },
};
const linked = (...accounts: unknown[]) => json(200, { status: 200, data: accounts });
const refused = (code: string) =>
  json(400, { status: 400, errors: [{ code, message: "Technical text." }] });

const button = (name: string) => screen.findByRole("button", { name });

async function fields(name: string) {
  const form = (await button(name)).closest("form");
  if (!form) throw new Error("botão fora de um formulário");
  return { action: form.getAttribute("action"), values: Object.fromEntries(new FormData(form)) };
}

async function submitPassword(password = "uma senha nova e longa", confirm = password) {
  await userEvent.type(await screen.findByLabelText(/^Nova senha/), password);
  await userEvent.type(screen.getByLabelText(/^Confirme a nova senha/), confirm);
  await userEvent.click(await button("Definir senha"));
}

async function confirmCurrentPassword(password = "a senha atual bem longa") {
  await userEvent.type(await screen.findByLabelText(/^Senha atual/), password);
  await userEvent.click(await button("Confirmar"));
}

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

describe(PATH, () => {
  it("chega pelas Configurações e mostra o código", async () => {
    fakeApi({ [SESSION]: json(200, signedIn), [LIST]: linked() });
    renderAt("/configuracoes");

    await userEvent.click(await screen.findByRole("link", { name: /Segurança/ }));

    await heading("Segurança");
    expect(address()).toBe(PATH);
    expect(within(screen.getByRole("tabpanel")).getByText("Código SIGP07")).toBeDefined();
  });

  describe("senha", () => {
    it("conta com senha não vê o formulário de definir", async () => {
      fakeApi({ [SESSION]: json(200, signedIn), [LIST]: linked() });
      renderAt(PATH);

      await heading("Segurança");

      expect(screen.getByText(/já tem uma senha/)).toBeDefined();
      expect(screen.queryByLabelText(/^Nova senha/)).toBeNull();
      expect(screen.queryByRole("button", { name: /Confirmar com o Google/ })).toBeNull();
    });

    it("sem confirmação recente, pede a confirmação no Google (CA-01.13)", async () => {
      fakeApi({ [SESSION]: json(200, googleOnly), [LIST]: linked(account) });
      renderAt(PATH);

      const form = await fields("Confirmar com o Google");

      expect(form.action).toBe("/_allauth/browser/v1/auth/provider/redirect");
      expect(form.values).toEqual({
        csrfmiddlewaretoken: "abc123",
        provider: "google",
        process: "login",
        callback_url: PATH,
      });
      expect(screen.queryByLabelText(/^Nova senha/)).toBeNull();
    });

    it("confirmada, envia a senha e mostra o sucesso", async () => {
      const api = fakeApi({
        [SESSION]: json(200, confirmed),
        [LIST]: linked(account),
        [SET]: noContent,
      });
      renderAt(`${PATH}?reauth=ok`);
      expect(await screen.findByText("Identidade confirmada.")).toBeDefined();
      // O marcador sai do endereço, para não reaparecer ao recarregar.
      await waitFor(() => {
        expect(address()).toBe(PATH);
      });

      api.on(SESSION, json(200, { ...confirmed, has_password: true }));
      await submitPassword();

      expect(await screen.findByText(/Senha definida\./)).toBeDefined();
      expect(api.last("POST", "/api/v1/auth/password/set/")?.body).toEqual({
        new_password: "uma senha nova e longa",
        new_password_confirm: "uma senha nova e longa",
      });
      expect(screen.queryByLabelText(/^Nova senha/)).toBeNull();
    });

    it("mostra os erros em cada campo", async () => {
      fakeApi({
        [SESSION]: json(200, confirmed),
        [LIST]: linked(account),
        [SET]: refusal(400, "validation_error", "Verifique os campos informados.", {
          new_password: ["Esta senha é muito curta."],
          new_password_confirm: ["As senhas não conferem."],
        }),
      });
      renderAt(PATH);

      await submitPassword("123", "124");

      expect(await screen.findByText("Esta senha é muito curta.")).toBeDefined();
      expect(screen.getByText("As senhas não conferem.")).toBeDefined();
      expect(document.activeElement).toBe(screen.getByLabelText(/^Nova senha/));
    });

    it("confirmação vencida: volta a pedir a do Google", async () => {
      const api = fakeApi({
        [SESSION]: json(200, confirmed),
        [LIST]: linked(account),
        [SET]: refusal(403, "reauth_required", "Confirme a sua identidade para continuar."),
      });
      renderAt(PATH);
      await screen.findByLabelText(/^Nova senha/);

      api.on(SESSION, json(200, googleOnly));
      await submitPassword();

      expect(await button("Confirmar com o Google")).toBeDefined();
      expect(screen.getByText("Confirme a sua identidade para continuar.")).toBeDefined();
    });
  });

  describe("Google", () => {
    it("sem vínculo e com a senha confirmada, oferece vincular por formulário comum", async () => {
      fakeApi({ [SESSION]: json(200, confirmedPassword), [LIST]: linked() });
      renderAt(PATH);

      const form = await fields("Vincular Google");

      expect(form.action).toBe("/_allauth/browser/v1/auth/provider/redirect");
      expect(form.values).toEqual({
        csrfmiddlewaretoken: "abc123",
        provider: "google",
        process: "connect",
        callback_url: PATH,
      });
    });

    it("sem confirmação recente, pede a senha antes de vincular (CA-01.18)", async () => {
      const api = fakeApi({
        [SESSION]: json(200, signedIn),
        [LIST]: linked(),
        [REAUTH]: noContent,
      });
      renderAt(PATH);

      await userEvent.click(await button("Vincular Google"));

      const dialog = screen.getByRole("dialog");
      expect(
        within(dialog).getByText(/Para vincular o Google, confirme a sua senha atual/),
      ).toBeDefined();
      expect(document.querySelector(REDIRECT_FORM)).toBeNull();

      api.on(SESSION, json(200, confirmedPassword));
      await confirmCurrentPassword();

      expect(api.last("POST", "/api/v1/auth/reauth/")?.body).toEqual({
        password: "a senha atual bem longa",
      });
      const form = await fields("Vincular Google");
      expect(form.values.process).toBe("connect");
      await waitFor(() => {
        expect(screen.queryByRole("dialog")).toBeNull();
      });
    });

    it("senha errada mostra o erro no campo e mantém o diálogo", async () => {
      fakeApi({
        [SESSION]: json(200, signedIn),
        [LIST]: linked(),
        [REAUTH]: refusal(400, "validation_error", "Verifique os campos informados.", {
          password: ["Senha incorreta."],
        }),
      });
      renderAt(PATH);

      await userEvent.click(await button("Vincular Google"));
      await confirmCurrentPassword("errada");

      expect(await screen.findByText("Senha incorreta.")).toBeDefined();
      expect(screen.getByRole("dialog")).toBeDefined();
      expect(document.activeElement).toBe(screen.getByLabelText(/^Senha atual/));
    });

    it("cancelar o pedido de senha não mostra o formulário do Google", async () => {
      fakeApi({ [SESSION]: json(200, signedIn), [LIST]: linked() });
      renderAt(PATH);

      await userEvent.click(await button("Vincular Google"));
      await userEvent.click(await button("Cancelar"));

      expect(screen.queryByRole("dialog")).toBeNull();
      expect(document.querySelector(REDIRECT_FORM)).toBeNull();
    });

    it("fechar o pedido de senha também não vincula", async () => {
      fakeApi({ [SESSION]: json(200, signedIn), [LIST]: linked() });
      renderAt(PATH);

      await userEvent.click(await button("Vincular Google"));
      await userEvent.click(await button("Fechar"));

      expect(screen.queryByRole("dialog")).toBeNull();
      expect(document.querySelector(REDIRECT_FORM)).toBeNull();
    });

    it("com vínculo e a senha confirmada, desvincula depois de confirmar", async () => {
      const api = fakeApi({ [SESSION]: json(200, confirmedPassword), [LIST]: linked(account) });
      renderAt(PATH);
      api.on(UNLINK, linked());

      await userEvent.click(await button("Desvincular Google"));
      expect(screen.getByText("ana@gmail.com")).toBeDefined();
      api.on(LIST, linked());
      await userEvent.click(await button("Desvincular"));

      expect(await screen.findByText("Google desvinculado.")).toBeDefined();
      expect(await button("Vincular Google")).toBeDefined();
      const call = api.last("DELETE", "/_allauth/browser/v1/account/providers");
      expect(call?.body).toEqual({ provider: "google", account: "108" });
      expect(call?.headers.get("X-CSRFToken")).toBe("abc123");
    });

    it("sem confirmação recente, desvincular pede a senha antes (CA-01.19)", async () => {
      const api = fakeApi({
        [SESSION]: json(200, signedIn),
        [LIST]: linked(account),
        [REAUTH]: noContent,
      });
      renderAt(PATH);

      await userEvent.click(await button("Desvincular Google"));

      const dialog = screen.getByRole("dialog");
      expect(
        within(dialog).getByText(/Para desvincular o Google, confirme a sua senha atual/),
      ).toBeDefined();
      expect(api.last("DELETE", "/_allauth/browser/v1/account/providers")).toBeUndefined();

      api.on(SESSION, json(200, confirmedPassword));
      await confirmCurrentPassword();

      // A senha confirmada, segue a confirmação final do desvínculo.
      expect(await screen.findByText("Desvincular Google?")).toBeDefined();
      api.on(UNLINK, linked());
      api.on(LIST, linked());
      await userEvent.click(await button("Desvincular"));

      expect(await screen.findByText("Google desvinculado.")).toBeDefined();
      expect(api.last("DELETE", "/_allauth/browser/v1/account/providers")?.body).toEqual({
        provider: "google",
        account: "108",
      });
    });

    it("cancelar a confirmação não desvincula", async () => {
      const api = fakeApi({ [SESSION]: json(200, confirmedPassword), [LIST]: linked(account) });
      renderAt(PATH);

      await userEvent.click(await button("Desvincular Google"));
      await userEvent.click(await button("Cancelar"));

      expect(screen.queryByRole("dialog")).toBeNull();
      expect(api.last("DELETE", "/_allauth/browser/v1/account/providers")).toBeUndefined();
    });

    it.each([
      ["no_password", "Defina uma senha antes de desvincular o Google."],
      ["disconnect_last", "Defina uma senha antes de desvincular o Google."],
      ["account_not_found", "Este vínculo não existe mais."],
      ["reauth_required", "A confirmação venceu."],
      ["qualquer_outro", "Não foi possível desvincular o Google."],
    ])("recusa %s aparece em português (CA-01.16)", async (code, message) => {
      fakeApi({
        [SESSION]: json(200, googleOnly),
        [LIST]: linked(account),
        [UNLINK]: refused(code),
      });
      renderAt(PATH);

      await userEvent.click(await button("Desvincular Google"));
      await userEvent.click(await button("Desvincular"));

      expect(await screen.findByText(new RegExp(message))).toBeDefined();
      expect(screen.queryByText("Technical text.")).toBeNull();
      expect(screen.getByText("ana@gmail.com")).toBeDefined();
    });

    it("se a lista falhar, avisa e tenta de novo", async () => {
      const api = fakeApi({
        [SESSION]: json(200, signedIn),
        [LIST]: () => new Response("<html>", { status: 500 }),
      });
      renderAt(PATH);
      expect(await screen.findByText(/Não foi possível consultar o vínculo/)).toBeDefined();

      api.on(LIST, linked(account));
      await userEvent.click(await button("Tentar de novo"));

      expect(await screen.findByText("ana@gmail.com")).toBeDefined();
    });

    it("sessão encerrada ao consultar leva ao login", async () => {
      fakeApi({ [SESSION]: json(200, signedIn), [LIST]: json(401, { status: 401 }) });
      renderAt(PATH);

      await waitFor(() => {
        expect(address()).toBe("/entrar?next=%2Fconfiguracoes%2Fseguranca");
      });
    });

    it.each([
      ["google=vinculado", "Google vinculado."],
      ["error=cancelled&error_process=connect", "O acesso pelo Google foi cancelado."],
      ["error=connected_other&error_process=connect", "já está vinculada a outro usuário"],
      ["google=vinculado&erro=google_ja_vinculado", "Desvincule-a antes de vincular outra."],
      ["erro=outra_conta", "Essa não é a conta Google vinculada a este usuário."],
      ["erro=confirmacao_antiga", "autenticação antiga"],
      ["erro=confirmacao_necessaria", "Confirme a sua senha atual e vincule o Google de novo."],
    ])("o retorno %s vira uma mensagem", async (search, message) => {
      fakeApi({ [SESSION]: json(200, signedIn), [LIST]: linked(account) });
      renderAt(`${PATH}?${search}`);

      expect(await screen.findByText(new RegExp(message))).toBeDefined();
      await waitFor(() => {
        expect(address()).toBe(PATH);
      });
    });
  });
});
