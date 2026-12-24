import type { QueryClient } from "@tanstack/react-query";
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { App } from "../app/App";
import { createQueryClient } from "../app/queryClient";
import { api } from "../lib/api";
import { ApiError } from "../lib/api/client";
import {
  address,
  ALL_KEYS,
  anonymous,
  fakeApi,
  heading,
  json,
  noContent,
  pending,
  profile,
  refusal,
  renderAt,
  sectionList,
  signedIn,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const LOGIN = "POST /api/v1/auth/login/";
const LOGOUT = "POST /api/v1/auth/logout/";

/** Todas as rotas privadas do PRD §9.5 que a SPA já tem. */
const PRIVATE_ROUTES = [
  "/tarefas",
  "/compras",
  "/renda",
  "/exames",
  "/documentos",
  "/links",
  "/senhas",
  "/desejos",
  "/lembretes",
  "/estudos",
  "/estudos/3/ler",
  "/ia",
  "/ia/7",
  "/ia/melhorias",
  "/configuracoes",
  "/configuracoes/perfil",
  "/configuracoes/secoes",
  "/configuracoes/seguranca",
  "/tarefas?pagina=2",
];

async function fillLogin() {
  await userEvent.type(await screen.findByLabelText(/^Usuário/), "sigp07");
  await userEvent.type(screen.getByLabelText(/^Senha/), "uma-senha");
  await userEvent.click(screen.getByRole("button", { name: "Entrar" }));
}

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

describe("app (fumaça)", () => {
  it("abre em /entrar", async () => {
    fakeApi();
    render(<App />);

    expect(await heading("Entrar")).toBeDefined();
    expect(window.location.pathname).toBe("/entrar");
    expect(window.location.search).toBe("");
  });
});

describe("guarda de sessão (CA-01.11)", () => {
  it.each(PRIVATE_ROUTES)("%s: sem sessão vai ao login e volta depois de entrar", async (route) => {
    fakeApi({
      [LOGIN]: json(200, signedIn),
      "GET /api/v1/sections/": json(200, sectionList(ALL_KEYS)),
    });
    renderAt(route);

    expect(await heading("Entrar")).toBeDefined();
    expect(address()).toBe(`/entrar?next=${encodeURIComponent(route)}`);

    await fillLogin();

    await waitFor(() => {
      expect(address()).toBe(route);
    });
    expect(screen.getByRole("button", { name: "Sair" })).toBeDefined();
  });

  it("/boas-vindas/secoes: sem sessão vai ao login e volta à escolha pendente", async () => {
    fakeApi({ [LOGIN]: json(200, pending) });
    renderAt("/boas-vindas/secoes");

    await heading("Entrar");
    expect(address()).toBe("/entrar?next=%2Fboas-vindas%2Fsecoes");
    await fillLogin();

    expect(await heading("Escolha suas seções")).toBeDefined();
    expect(screen.getByRole("button", { name: "Sair" })).toBeDefined();
  });

  it("o Início não vira next", async () => {
    fakeApi();
    renderAt("/");

    expect(await heading("Entrar")).toBeDefined();
    expect(address()).toBe("/entrar");
  });

  it("ignora um next que aponta para outro site", async () => {
    fakeApi({ [LOGIN]: json(200, signedIn) });
    renderAt("/entrar?next=%2F%2Fexemplo.com");

    await fillLogin();

    await waitFor(() => {
      expect(address()).toBe("/");
    });
  });

  it("enquanto a sessão não chega, mostra o carregamento", () => {
    fakeApi();
    renderAt("/tarefas");

    expect(screen.getByText("Carregando").closest("[role=status]")).not.toBeNull();
    expect(address()).toBe("/tarefas");
  });

  it("sem resposta do servidor, mostra a falha em vez do login", async () => {
    fakeApi({ [SESSION]: refusal(503, "server_error", "x") });
    renderAt("/tarefas");

    expect(await heading("Algo deu errado")).toBeDefined();
    expect(address()).toBe("/tarefas");
  });
});

describe("com sessão", () => {
  it.each(["/entrar", "/entrar?next=%2Ftarefas", "/cadastro"])(
    "%s não pede login de novo (CA-01.17)",
    async (path) => {
      fakeApi({ [SESSION]: json(200, signedIn) });
      renderAt(path);

      await waitFor(() => {
        expect(address()).toBe(path.includes("next") ? "/tarefas" : "/");
      });
    },
  );

  it("mostra o nome e o código vindos da sessão", async () => {
    fakeApi({ [SESSION]: json(200, signedIn) });
    renderAt("/");

    expect(await heading("Olá, Ana Beatriz!")).toBeDefined();
    expect(await screen.findByRole("heading", { name: "Nenhuma seção ativa" })).toBeDefined();
    const nav = screen.getByRole("navigation", { name: "Principal", hidden: true });
    expect(within(nav).getAllByRole("link", { hidden: true })).toHaveLength(2);
    expect(screen.getAllByText("SIGP07", { exact: false }).length).toBeGreaterThan(0);
  });

  it("Sair chama o logout com CSRF e volta a /entrar sem next (CA-01.10)", async () => {
    const api = fakeApi({ [SESSION]: json(200, signedIn), [LOGOUT]: noContent });
    renderAt("/configuracoes");

    await userEvent.click(await screen.findByRole("button", { name: "Sair" }));

    expect(await heading("Entrar")).toBeDefined();
    expect(address()).toBe("/entrar");
    expect(api.last("POST", "/api/v1/auth/logout/")?.headers.get("X-CSRFToken")).toBe("abc123");
  });

  it("se o logout falhar, avisa e continua logado", async () => {
    fakeApi({
      [SESSION]: json(200, signedIn),
      [LOGOUT]: refusal(500, "server_error", "Erro interno. Tente novamente em instantes."),
    });
    renderAt("/configuracoes");

    await userEvent.click(await screen.findByRole("button", { name: "Sair" }));

    expect(await screen.findByText(/Erro interno/)).toBeDefined();
    expect(address()).toBe("/configuracoes");
  });

  it("a troca de tema pelas configurações vale na hora na topbar", async () => {
    fakeApi({
      [SESSION]: json(200, signedIn),
      "PATCH /api/v1/me/": (call) =>
        json(200, { ...profile, ...(call.body as { theme: string }) })(),
    });
    document.documentElement.dataset.theme = "light";
    renderAt("/configuracoes/foto-e-tema");

    await userEvent.click(await screen.findByRole("switch", { name: "Tema escuro" }));

    expect(document.documentElement.dataset.theme).toBe("dark");
    await userEvent.click(screen.getByRole("button", { name: "Usar tema claro" }));
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(screen.getByRole("switch").getAttribute("aria-checked")).toBe("false");
  });
});

describe("título do documento (WCAG 2.4.2)", () => {
  it.each([
    ["/entrar", "Entrar — SIGP"],
    ["/cadastro", "Criar conta — SIGP"],
    ["/recuperar-senha", "Recuperar senha — SIGP"],
    ["/redefinir-senha/ab/cd", "Redefinir senha — SIGP"],
    ["/privacidade", "Política de privacidade — SIGP"],
    ["/nao-existe", "Página não encontrada — SIGP"],
  ])("%s → %s", async (path, title) => {
    fakeApi();
    renderAt(path);

    await waitFor(() => {
      expect(document.title).toBe(title);
    });
  });

  it("acompanha a navegação interna", async () => {
    fakeApi({ [SESSION]: json(200, signedIn) });
    renderAt("/");
    await heading(/Olá/);
    expect(document.title).toBe("Início — SIGP");

    const nav = screen.getByRole("navigation", { name: "Principal", hidden: true });
    await userEvent.click(within(nav).getByRole("link", { name: "Configurações", hidden: true }));
    expect(document.title).toBe("Configurações — SIGP");
  });
});

describe("rotas públicas e desconhecidas", () => {
  it("endereço desconhecido mostra o 404 com ilustração", async () => {
    fakeApi();
    const { container } = renderAt("/rota-desconhecida");

    expect(await heading("Página não encontrada")).toBeDefined();
    expect(container.querySelector('svg[viewBox="0 0 160 120"]')).not.toBeNull();
  });
});

describe("sessão encerrada", () => {
  it("401 da API leva ao login e guarda a rota atual em next", async () => {
    const fake = fakeApi({
      [SESSION]: json(200, signedIn),
      "GET /api/v1/sections/": json(200, sectionList(["todos"])),
    });
    renderAt("/tarefas?pagina=2");
    await heading("Lista de tarefas");
    fake.on("GET /api/v1/qualquer/", refusal(401, "not_authenticated", "x"));
    fake.on(SESSION, json(200, { ...signedIn, user: null }));

    await act(async () => {
      await expect(api.get("/api/v1/qualquer/" as never)).rejects.toBeInstanceOf(ApiError);
    });

    expect(await heading("Entrar")).toBeDefined();
    expect(address()).toBe("/entrar?next=%2Ftarefas%3Fpagina%3D2");
  });
});

describe("sessão mudada em outra aba", () => {
  const sessionChanged = (client: QueryClient) =>
    act(() => client.invalidateQueries({ queryKey: ["session"] }));

  it("descarta os dados de quem estava antes quando a conta muda (§15.5)", async () => {
    const fake = fakeApi({ [SESSION]: json(200, signedIn) });
    const { queryClient } = renderAt("/");
    await heading("Olá, Ana Beatriz!");
    queryClient.setQueryData(["tarefas"], ["tarefa da Ana"]);
    const other = { ...signedIn.user, code: "SIGP08", full_name: "Bruno" };
    fake.on(SESSION, json(200, { ...signedIn, user: other }));

    await sessionChanged(queryClient);

    expect(await heading("Olá, Bruno!")).toBeDefined();
    expect(queryClient.getQueryData(["tarefas"])).toBeUndefined();
  });

  it("depois de sair e voltar a entrar, a sessão que expira guarda a rota (CA-01.11)", async () => {
    const fake = fakeApi({ [SESSION]: json(200, signedIn), [LOGOUT]: noContent });
    const { queryClient } = renderAt("/configuracoes");
    await userEvent.click(await screen.findByRole("button", { name: "Sair" }));
    await heading("Entrar");

    await sessionChanged(queryClient);
    await waitFor(() => {
      expect(address()).toBe("/");
    });
    const links = screen.getAllByRole("link", { name: /Configurações/, hidden: true });
    await userEvent.click(links[0] as HTMLElement);
    fake.on(SESSION, json(200, anonymous));
    await sessionChanged(queryClient);

    await waitFor(() => {
      expect(address()).toBe("/entrar?next=%2Fconfiguracoes");
    });
  });
});

describe("cache da API", () => {
  it("não repete pedidos recusados pelo servidor, só falhas passageiras", () => {
    const retry = createQueryClient().getDefaultOptions().queries?.retry as (
      count: number,
      error: unknown,
    ) => boolean;

    expect(retry(0, new ApiError(404, "not_found", "x"))).toBe(false);
    expect(retry(0, new ApiError(500, "server_error", "x"))).toBe(true);
    expect(retry(0, new ApiError(0, "network_error", "x"))).toBe(true);
    expect(retry(2, new ApiError(500, "server_error", "x"))).toBe(false);
  });
});
