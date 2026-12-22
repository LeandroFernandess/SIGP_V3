import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  address,
  anonymous,
  fakeApi,
  heading,
  json,
  noContent,
  refusal,
  renderAt,
  signedIn,
} from "./fakeApi";

const LOGIN = "POST /api/v1/auth/login/";
const SIGNUP = "POST /api/v1/auth/signup/";
const RESET = "POST /api/v1/auth/password/reset/";
const CONFIRM = "POST /api/v1/auth/password/reset/confirm/";
const SESSION = "GET /api/v1/auth/session/";

const invalid = (fields: Record<string, string[]>) =>
  refusal(400, "validation_error", "Verifique os campos informados.", fields);

const field = (label: RegExp) => screen.getByLabelText<HTMLInputElement>(label);

/** Texto ligado ao campo por `aria-describedby`. */
function describedBy(input: HTMLElement): string {
  return (input.getAttribute("aria-describedby") ?? "")
    .split(" ")
    .map((id) => document.getElementById(id)?.textContent ?? "")
    .join(" ");
}

function expectFieldError(label: RegExp, message: string) {
  expect(field(label).getAttribute("aria-invalid")).toBe("true");
  expect(describedBy(field(label))).toContain(message);
}

const click = (name: string) => userEvent.click(screen.getByRole("button", { name }));

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

describe("/entrar", () => {
  async function submit(username = "sigp07", password = "  senha com espaços ") {
    await userEvent.type(await screen.findByLabelText(/^Usuário/), username);
    await userEvent.type(field(/^Senha/), password);
    await click("Entrar");
  }

  it("envia usuário e senha como digitados, com CSRF", async () => {
    const api = fakeApi({ [LOGIN]: json(200, signedIn) });
    renderAt("/entrar");

    await submit();

    await waitFor(() => {
      expect(address()).toBe("/");
    });
    const call = api.last("POST", "/api/v1/auth/login/");
    expect(call?.body).toEqual({ username: "sigp07", password: "  senha com espaços " });
    expect(call?.headers.get("X-CSRFToken")).toBe("abc123");
  });

  it.each([
    ["invalid_credentials", 400, "Usuário ou senha incorretos."],
    ["too_many_attempts", 429, "Muitas tentativas. Aguarde 15 minutos e tente novamente."],
    ["csrf_failed", 403, "Falha na verificação de segurança (CSRF)."],
  ])("mostra a mensagem geral da API (%s) num alerta", async (code, status, detail) => {
    fakeApi({ [LOGIN]: refusal(status, code, detail) });
    renderAt("/entrar");

    await submit();

    expect((await screen.findByText(detail)).closest("[role=alert]")).not.toBeNull();
    expect(address()).toBe("/entrar");
  });

  it("mostra em cada campo a mensagem vinda da API e leva o foco ao primeiro", async () => {
    fakeApi({
      [LOGIN]: invalid({
        username: ["Este campo não pode estar em branco."],
        password: ["Este campo não pode estar em branco."],
      }),
    });
    renderAt("/entrar");
    await screen.findByLabelText(/^Usuário/);

    await click("Entrar");

    await waitFor(() => {
      expectFieldError(/^Usuário/, "em branco");
    });
    expectFieldError(/^Senha/, "em branco");
    expect(document.activeElement).toBe(field(/^Usuário/));
  });

  it("leva às telas de cadastro, recuperação e privacidade, sem Google", async () => {
    fakeApi();
    renderAt("/entrar");

    const link = (name: string) => screen.getByRole("link", { name }).getAttribute("href");
    await screen.findByLabelText(/^Usuário/);

    expect(link("Criar conta")).toBe("/cadastro");
    expect(link("Esqueceu a senha?")).toBe("/recuperar-senha");
    expect(link("Política de privacidade")).toBe("/privacidade");
    expect(screen.queryByText(/Google/)).toBeNull();
  });
});

describe("/cadastro", () => {
  async function fill({ accept = true } = {}) {
    await userEvent.type(await screen.findByLabelText(/^Nome completo/), "Ana Souza");
    await userEvent.type(field(/^E-mail/), "ana@example.com");
    await userEvent.type(field(/^Senha/), "uma senha bem longa");
    await userEvent.type(field(/^Confirme a senha/), "uma senha bem longa");
    if (accept) await userEvent.click(screen.getByRole("checkbox"));
    await click("Criar conta");
  }

  it("cria a conta, mostra o código e leva ao onboarding (J1)", async () => {
    const api = fakeApi({ [SIGNUP]: json(201, signedIn) });
    renderAt("/cadastro");

    await fill();

    // O formulário sumiu: o foco vai para o título, senão o leitor de tela não avisa nada.
    const title = await heading("Conta criada");
    await waitFor(() => {
      expect(document.activeElement).toBe(title);
    });
    expect(screen.getByTestId("codigo").textContent).toBe("SIGP07");
    expect(api.last("POST", "/api/v1/auth/signup/")?.body).toEqual({
      full_name: "Ana Souza",
      email: "ana@example.com",
      password: "uma senha bem longa",
      password_confirm: "uma senha bem longa",
      accept_privacy: true,
    });
    await userEvent.click(screen.getByRole("link", { name: "Continuar" }));
    expect(await heading("Escolha suas seções")).toBeDefined();
    expect(address()).toBe("/boas-vindas/secoes");
  });

  it.each([
    [/^E-mail/, "email", "Já existe uma conta com este e-mail."],
    [/^Nome completo/, "full_name", "Este campo é obrigatório."],
    [/^Senha/, "password", "Esta senha é muito comum."],
    [/^Confirme a senha/, "password_confirm", "As senhas não conferem."],
  ])("mostra no campo %s o erro da API (CA-01.2)", async (label, name, message) => {
    fakeApi({ [SIGNUP]: invalid({ [name]: [message] }) });
    renderAt("/cadastro");

    await fill();

    await waitFor(() => {
      expectFieldError(label, message);
    });
    expect(document.activeElement).toBe(field(label));
  });

  it("sem o aceite, mostra o erro na caixa de marcação (CA-17.1)", async () => {
    const message = "Aceite a política de privacidade para criar a conta.";
    const api = fakeApi({ [SIGNUP]: invalid({ accept_privacy: [message] }) });
    renderAt("/cadastro");

    await fill({ accept: false });

    await waitFor(() => {
      expect(describedBy(screen.getByRole("checkbox"))).toContain(message);
    });
    expect(api.last("POST", "/api/v1/auth/signup/")?.body).toMatchObject({
      accept_privacy: false,
    });
  });

  it("abre a política em outra guia, sem perder o formulário", async () => {
    fakeApi();
    renderAt("/cadastro");

    const link = await screen.findByRole("link", { name: /Ler a Política de Privacidade/ });

    expect(link.getAttribute("href")).toBe("/privacidade");
    expect(link.getAttribute("target")).toBe("_blank");
  });
});

describe("/recuperar-senha", () => {
  const detail = "Se existir uma conta com esse código ou e-mail, enviamos um link.";

  it("envia o identificador e mostra a resposta neutra", async () => {
    const api = fakeApi({ [RESET]: json(200, { detail }) });
    renderAt("/recuperar-senha");

    await userEvent.type(await screen.findByLabelText(/^Código SIGP ou e-mail/), "sigp07");
    await click("Enviar link");

    expect((await screen.findByText(detail)).closest("[role=status]")).not.toBeNull();
    expect(api.last("POST", "/api/v1/auth/password/reset/")?.body).toEqual({
      identifier: "sigp07",
    });
  });

  it("explica o caso de quem criou a conta pelo Google", async () => {
    fakeApi();
    renderAt("/recuperar-senha");
    await screen.findByLabelText(/^Código SIGP ou e-mail/);

    expect(screen.getByText(/pelo Google/).textContent).toContain("Configurações");
  });

  it("mostra o bloqueio temporário", async () => {
    const message = "Muitas tentativas. Aguarde 15 minutos e tente novamente.";
    fakeApi({ [RESET]: refusal(429, "too_many_attempts", message) });
    renderAt("/recuperar-senha");

    await userEvent.type(await screen.findByLabelText(/^Código SIGP ou e-mail/), "sigp07");
    await click("Enviar link");

    expect((await screen.findByText(message)).closest("[role=alert]")).not.toBeNull();
  });
});

describe("/redefinir-senha/:uid/:token", () => {
  async function submit() {
    await userEvent.type(await screen.findByLabelText(/^Nova senha/), "outra senha longa");
    await userEvent.type(field(/^Confirme a nova senha/), "outra senha longa");
    await click("Salvar nova senha");
  }

  it("envia o link e a senha e convida a entrar", async () => {
    const api = fakeApi({ [CONFIRM]: noContent });
    renderAt("/redefinir-senha/MQ/abc-123/");

    await submit();

    const title = await heading("Senha redefinida");
    await waitFor(() => {
      expect(document.activeElement).toBe(title);
    });
    expect(screen.getByRole("link", { name: "Entrar" }).getAttribute("href")).toBe("/entrar");
    expect(api.last("POST", "/api/v1/auth/password/reset/confirm/")?.body).toEqual({
      uid: "MQ",
      token: "abc-123",
      new_password: "outra senha longa",
      new_password_confirm: "outra senha longa",
    });
  });

  it("link inválido: mostra o erro e oferece pedir outro", async () => {
    const message = "Este link é inválido ou expirou. Peça um novo.";
    fakeApi({ [CONFIRM]: invalid({ token: [message] }) });
    renderAt("/redefinir-senha/MQ/velho");

    await submit();

    expect((await screen.findByText(message)).closest("[role=alert]")).not.toBeNull();
    const again = screen.getByRole("link", { name: "Pedir um novo link" });
    expect(again.getAttribute("href")).toBe("/recuperar-senha");
  });

  it("regras de senha aparecem nos campos", async () => {
    fakeApi({ [CONFIRM]: invalid({ new_password: ["Esta senha é muito curta."] }) });
    renderAt("/redefinir-senha/MQ/abc");

    await submit();

    await waitFor(() => {
      expectFieldError(/^Nova senha/, "muito curta");
    });
  });

  it("logado, a página continua e a sessão é consultada de novo", async () => {
    const api = fakeApi({ [SESSION]: json(200, signedIn), [CONFIRM]: noContent });
    renderAt("/redefinir-senha/MQ/abc");
    api.on(SESSION, json(200, anonymous));

    await submit();

    expect(await heading("Senha redefinida")).toBeDefined();
    await waitFor(() => {
      expect(api.calls.filter((call) => call.path === "/api/v1/auth/session/")).toHaveLength(2);
    });
  });
});

describe("/privacidade", () => {
  it.each([
    /\[A VALIDAR jurídico\]/,
    /dados de saúde/i,
    /backup/i,
    /desativar uma seção/i,
    /sigp_theme/,
    /Contato/,
  ])("cita %s", async (text) => {
    fakeApi();
    const { container } = renderAt("/privacidade");

    await heading("Política de privacidade");

    expect(container.textContent).toMatch(text);
  });
});
