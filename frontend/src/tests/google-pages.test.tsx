/* Entrar com o Google: botão, retorno, aceite e código (RF01.5, RF01.6, RF17.1). */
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
  pending,
  refusal,
  renderAt,
  sectionList,
  signedIn,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const CONSENT = "POST /api/v1/auth/consent/";
const SEEN = "POST /api/v1/auth/code/seen/";
const LOGOUT = "POST /api/v1/auth/logout/";

/** Conta recém-criada pelo Google, antes do aceite. */
const newAccount = { ...pending, has_password: false, consent_required: true, show_code: true };

const EMAIL_IN_USE =
  "Já existe uma conta com este e-mail. Entre com seu usuário e senha e vincule o Google em Configurações → Segurança.";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

/** Campos do formulário comum que envia a pessoa ao Google. */
async function googleForm(button: string) {
  const form = (await screen.findByRole("button", { name: button })).closest("form");
  if (!form) throw new Error("botão fora de um formulário");
  return {
    form,
    method: form.getAttribute("method"),
    action: form.getAttribute("action"),
    fields: Object.fromEntries(new FormData(form)),
  };
}

describe("Continuar com Google", () => {
  it.each(["/entrar", "/cadastro"])("em %s é um formulário comum, com CSRF", async (path) => {
    fakeApi();
    renderAt(path);

    const { method, action, fields } = await googleForm("Continuar com Google");

    expect(method).toBe("post");
    expect(action).toBe("/_allauth/browser/v1/auth/provider/redirect");
    expect(fields).toEqual({
      csrfmiddlewaretoken: "abc123",
      provider: "google",
      process: "login",
      callback_url: "/retorno-google",
    });
  });

  it("lê o token CSRF na hora do envio", async () => {
    fakeApi();
    renderAt("/entrar");
    const { form } = await googleForm("Continuar com Google");
    // O jsdom não navega: o envio nativo é cancelado depois do manipulador da tela.
    form.addEventListener("submit", (event) => {
      event.preventDefault();
    });
    document.cookie = "csrftoken=novo456";

    await userEvent.click(screen.getByRole("button", { name: "Continuar com Google" }));

    expect(new FormData(form).get("csrfmiddlewaretoken")).toBe("novo456");
  });

  it("guarda a rota pedida para depois do Google (RF01.9)", async () => {
    fakeApi();
    renderAt("/entrar?next=%2Ftarefas");

    const { fields } = await googleForm("Continuar com Google");

    expect(fields["callback_url"]).toBe("/retorno-google?next=%2Ftarefas");
  });
});

describe("/retorno-google", () => {
  it.each([
    ["erro=email_em_uso", EMAIL_IN_USE],
    ["erro=email_nao_verificado", /O Google não confirmou o e-mail desta conta\./],
    ["error=cancelled&error_process=login", "O acesso pelo Google foi cancelado."],
    ["error=unknown&error_process=login", /Não foi possível concluir com o Google\./],
    ["erro=%3Cscript%3E", /Não foi possível concluir com o Google\./],
  ])("com %s mostra a mensagem e leva ao login", async (search, message) => {
    fakeApi();
    renderAt(`/retorno-google?${search}`);

    const text = await screen.findByText(message);

    expect(text.closest('[role="alert"]')).not.toBeNull();
    const link = screen.getByRole("link", { name: "Ir para Entrar" });
    expect(link.getAttribute("href")).toBe("/entrar");
    expect(address()).toBe(`/retorno-google?${search}`);
    const title = await heading("Entrar com Google");
    expect(document.activeElement).toBe(title);
  });

  it("sem sessão e sem erro, explica e leva ao login", async () => {
    fakeApi();
    renderAt("/retorno-google");

    expect(await screen.findByText(/Não foi possível concluir com o Google\./)).toBeDefined();
  });

  it.each([
    ["conta nova", newAccount, "/aceite"],
    ["aceite pendente", { ...signedIn, consent_required: true }, "/aceite"],
    ["conta nova já aceita", { ...newAccount, consent_required: false }, "/seu-codigo"],
    ["sem onboarding", pending, "/boas-vindas/secoes"],
    ["com onboarding", signedIn, "/"],
  ])("com sessão (%s) vai para %s", async (_name, session, destination) => {
    fakeApi({ [SESSION]: json(200, session) });
    renderAt("/retorno-google");

    await waitFor(() => {
      expect(address()).toBe(destination);
    });
  });

  it("volta à rota pedida quando o onboarding já foi feito", async () => {
    fakeApi({
      [SESSION]: json(200, signedIn),
      "GET /api/v1/sections/": json(200, sectionList(["todos"])),
    });
    renderAt("/retorno-google?next=%2Ftarefas");

    await waitFor(() => {
      expect(address()).toBe("/tarefas");
    });
  });

  it("enquanto a sessão carrega, não decide nada", () => {
    fakeApi();
    renderAt("/retorno-google");

    expect(screen.getByText("Carregando")).toBeDefined();
    expect(address()).toBe("/retorno-google");
  });
});

describe("/aceite", () => {
  const accept = async () => {
    await userEvent.click(await screen.findByRole("checkbox"));
    await userEvent.click(screen.getByRole("button", { name: "Continuar" }));
  };

  it("explica o primeiro acesso, sem pedir senha, e abre a política em outra guia", async () => {
    fakeApi({ [SESSION]: json(200, newAccount) });
    renderAt("/aceite");

    await heading("Política de privacidade");

    expect(screen.getByText(/primeiro acesso pelo Google/)).toBeDefined();
    const link = screen.getByRole("link", { name: /Ler a Política de Privacidade/ });
    expect(link.getAttribute("href")).toBe("/privacidade");
    expect(link.getAttribute("target")).toBe("_blank");
    expect(document.querySelector("input[type=password]")).toBeNull();
  });

  it("para uma sessão antiga, não fala em primeiro acesso", async () => {
    fakeApi({ [SESSION]: json(200, { ...signedIn, consent_required: true }) });
    renderAt("/aceite");

    await heading("Política de privacidade");

    expect(screen.queryByText(/primeiro acesso/)).toBeNull();
  });

  it("envia o aceite e mostra o código da conta nova", async () => {
    const api = fakeApi({
      [SESSION]: json(200, newAccount),
      [CONSENT]: json(200, { ...newAccount, consent_required: false }),
    });
    renderAt("/aceite");

    await accept();

    await waitFor(() => {
      expect(address()).toBe("/seu-codigo");
    });
    const call = api.last("POST", "/api/v1/auth/consent/");
    expect(call?.body).toEqual({ accept_privacy: true });
    expect(call?.headers.get("X-CSRFToken")).toBe("abc123");
  });

  it.each([
    [
      "no campo",
      refusal(400, "validation_error", "Verifique os campos informados.", {
        accept_privacy: ["Aceite a política de privacidade para continuar."],
      }),
      "Aceite a política de privacidade para continuar.",
    ],
    ["geral", refusal(403, "csrf_failed", "Falha na verificação."), "Falha na verificação."],
  ])("mostra o erro da API (%s)", async (_name, response, message) => {
    fakeApi({ [SESSION]: json(200, newAccount), [CONSENT]: response });
    renderAt("/aceite");

    await userEvent.click(await screen.findByRole("button", { name: "Continuar" }));

    expect(await screen.findByText(message)).toBeDefined();
    expect(address()).toBe("/aceite");
  });

  it("permite sair sem aceitar", async () => {
    fakeApi({ [SESSION]: json(200, newAccount), [LOGOUT]: noContent });
    renderAt("/aceite");

    await userEvent.click(await screen.findByRole("button", { name: "Sair sem aceitar" }));

    await waitFor(() => {
      expect(address()).toBe("/entrar");
    });
  });

  it("sem aceite pendente, segue adiante", async () => {
    fakeApi({ [SESSION]: json(200, pending) });
    renderAt("/aceite");

    await waitFor(() => {
      expect(address()).toBe("/boas-vindas/secoes");
    });
  });

  it("sem sessão, pede o login", async () => {
    fakeApi({ [SESSION]: json(200, anonymous) });
    renderAt("/aceite");

    await waitFor(() => {
      expect(address()).toBe("/entrar?next=%2Faceite");
    });
  });
});

describe("/seu-codigo", () => {
  const created = { ...newAccount, consent_required: false };

  it("mostra o código com o foco no título e confirma ao continuar", async () => {
    const api = fakeApi({ [SESSION]: json(200, created), [SEEN]: noContent });
    renderAt("/seu-codigo");

    const title = await heading("Conta criada");
    await waitFor(() => {
      expect(document.activeElement).toBe(title);
    });
    expect(screen.getByTestId("codigo").textContent).toBe("SIGP07");
    expect(screen.getByText(/Configurações → Segurança/)).toBeDefined();

    api.on(SESSION, json(200, { ...created, show_code: false }));
    await userEvent.click(screen.getByRole("button", { name: "Continuar" }));

    expect(await heading("Escolha suas seções")).toBeDefined();
    expect(api.last("POST", "/api/v1/auth/code/seen/")).toBeDefined();
  });

  it("se a confirmação falhar, mostra o erro e continua na tela", async () => {
    fakeApi({
      [SESSION]: json(200, created),
      [SEEN]: refusal(500, "server_error", "Erro interno."),
    });
    renderAt("/seu-codigo");

    await userEvent.click(await screen.findByRole("button", { name: "Continuar" }));

    expect(await screen.findByText("Erro interno.")).toBeDefined();
    expect(address()).toBe("/seu-codigo");
  });

  it.each([
    ["sem conta recém-criada", pending, "/boas-vindas/secoes"],
    ["com aceite pendente", newAccount, "/aceite"],
  ])("%s, não mostra o código", async (_name, session, destination) => {
    fakeApi({ [SESSION]: json(200, session) });
    renderAt("/seu-codigo");

    await waitFor(() => {
      expect(address()).toBe(destination);
    });
    expect(screen.queryByTestId("codigo")).toBeNull();
  });
});
