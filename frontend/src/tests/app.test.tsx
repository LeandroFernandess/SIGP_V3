import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../app/App";
import { AppRoutes } from "../app/AppRoutes";
import { createQueryClient } from "../app/queryClient";
import { UnauthorizedRedirect } from "../app/UnauthorizedRedirect";
import { ToastProvider } from "../components/Toast";
import { SessionProvider } from "../features/auth/SessionProvider";
import { api } from "../lib/api";
import { ApiError } from "../lib/api/client";

function Address() {
  const { pathname, search } = useLocation();
  return <output data-testid="address">{`${pathname}${search}`}</output>;
}

const address = () => screen.getByTestId("address").textContent;

function renderAt(path: string) {
  return render(
    <SessionProvider>
      <ToastProvider>
        <MemoryRouter initialEntries={[path]}>
          <UnauthorizedRedirect />
          <AppRoutes />
          <Address />
        </MemoryRouter>
      </ToastProvider>
    </SessionProvider>,
  );
}

const heading = (name: string | RegExp) => screen.getByRole("heading", { level: 1, name });
const openDemo = () =>
  userEvent.click(screen.getByRole("button", { name: "Explorar o layout com dados fictícios" }));

beforeEach(() => {
  sessionStorage.clear();
});

describe("app (fumaça)", () => {
  it("abre em /entrar", () => {
    render(<App />);
    expect(heading("Entrar")).toBeDefined();
    expect(window.location.pathname).toBe("/entrar");
    expect(window.location.search).toBe("");
  });
});

describe("guarda de sessão", () => {
  it.each([
    ["/", "/entrar"],
    ["/tarefas?pagina=2", "/entrar?next=%2Ftarefas%3Fpagina%3D2"],
    ["/configuracoes/seguranca", "/entrar?next=%2Fconfiguracoes%2Fseguranca"],
    ["/estudos/3/ler", "/entrar?next=%2Festudos%2F3%2Fler"],
  ])("sem sessão, %s leva a %s", (from, to) => {
    renderAt(from);

    expect(heading("Entrar")).toBeDefined();
    expect(address()).toBe(to);
  });

  it.each([
    "/cadastro",
    "/recuperar-senha",
    "/redefinir-senha/ab/cd",
    "/retorno-google",
    "/privacidade",
  ])("%s é pública", (path) => {
    renderAt(path);

    expect(screen.getByText("Disponível em breve.")).toBeDefined();
    expect(address()).toBe(path);
  });

  it("endereço desconhecido mostra o 404 com ilustração", () => {
    const { container } = renderAt("/rota-desconhecida");

    expect(heading("Página não encontrada")).toBeDefined();
    expect(container.querySelector('svg[viewBox="0 0 160 120"]')).not.toBeNull();
  });

  it("depois de entrar, volta para a rota pedida e o Sair não guarda next", async () => {
    renderAt("/tarefas");
    await openDemo();

    expect(heading("Lista de tarefas")).toBeDefined();
    expect(address()).toBe("/tarefas");

    await userEvent.click(screen.getByRole("button", { name: "Sair" }));
    expect(address()).toBe("/entrar");
  });

  it("ignora um next que aponta para outro site", async () => {
    renderAt("/entrar?next=%2F%2Fexemplo.com");
    await openDemo();

    expect(address()).toBe("/");
  });
});

describe("layout com dados fictícios", () => {
  it("navega pelas seções e pelas configurações", async () => {
    renderAt("/entrar");
    await openDemo();

    expect(heading("Olá, Ana Beatriz!")).toBeDefined();
    const nav = screen.getByRole("navigation", { name: "Principal", hidden: true });
    expect(within(nav).getAllByRole("link", { hidden: true })).toHaveLength(13);

    await userEvent.click(within(screen.getByRole("main")).getByRole("link", { name: /^Senhas/ }));
    expect(heading("Senhas")).toBeDefined();
  });

  it("a troca de tema pelas configurações vale na hora na topbar", async () => {
    sessionStorage.setItem("sigp-demo-session", "1");
    document.documentElement.dataset.theme = "light";
    renderAt("/configuracoes");

    await userEvent.click(screen.getByRole("switch", { name: "Tema escuro" }));

    expect(document.documentElement.dataset.theme).toBe("dark");
    await userEvent.click(screen.getByRole("button", { name: "Usar tema claro" }));
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(screen.getByRole("switch").getAttribute("aria-checked")).toBe("false");
  });

  it("concluir uma tarefa avisa com um toast", async () => {
    sessionStorage.setItem("sigp-demo-session", "1");
    renderAt("/tarefas");

    const table = screen.getByRole("table", { name: "Tarefas" });
    await userEvent.click(within(table).getByRole("button", { name: "Concluir Renovar CNH" }));

    expect(screen.getByText(/"Renovar CNH" concluída\./).closest("[role=status]")).not.toBeNull();
    expect(within(table).queryByText("Renovar CNH")).toBeNull();
  });

  it("sem seções ativas, mostra o convite", () => {
    sessionStorage.setItem("sigp-demo-session", "1");
    renderAt("/boas-vindas/secoes");

    expect(screen.getByRole("heading", { name: "Nenhuma seção ativa" })).toBeDefined();
  });
});

describe("título do documento (WCAG 2.4.2)", () => {
  it.each([
    ["/entrar", "Entrar — SIGP"],
    ["/privacidade", "Política de privacidade — SIGP"],
    ["/nao-existe", "Página não encontrada — SIGP"],
  ])("%s → %s", (path, title) => {
    renderAt(path);

    expect(document.title).toBe(title);
  });

  it("acompanha a navegação interna", async () => {
    renderAt("/entrar");
    await openDemo();
    expect(document.title).toBe("Início — SIGP");

    const nav = screen.getByRole("navigation", { name: "Principal", hidden: true });
    await userEvent.click(within(nav).getByRole("link", { name: "Senhas", hidden: true }));
    expect(document.title).toBe("Senhas — SIGP");
  });
});

describe("sessão encerrada", () => {
  it("401 da API leva ao login e guarda a rota atual em next", async () => {
    sessionStorage.setItem("sigp-demo-session", "1");
    vi.stubGlobal("fetch", () => Promise.resolve(new Response("{}", { status: 401 })));
    renderAt("/tarefas?pagina=2");

    await act(async () => {
      await expect(api.get("/api/v1/qualquer/" as never)).rejects.toBeInstanceOf(ApiError);
    });

    expect(address()).toBe("/entrar?next=%2Ftarefas%3Fpagina%3D2");
    expect(sessionStorage.getItem("sigp-demo-session")).toBeNull();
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
