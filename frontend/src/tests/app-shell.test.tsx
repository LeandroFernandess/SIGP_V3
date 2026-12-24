import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AppShell, DESKTOP_QUERY } from "../app/AppShell";
import { ErrorBoundary } from "../app/ErrorBoundary";
import { ToastProvider } from "../components/Toast";
import { SessionContext, type SessionApi } from "../features/auth/sessionContext";

function viewport(desktop: boolean) {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: desktop && query === DESKTOP_QUERY,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
}

/** A casca com um histórico mínimo, como o que as guias lhe entregam. */
function Demo() {
  const [history, setHistory] = useState({ entries: ["/"], index: 0 });
  const path = history.entries[history.index] ?? "/";
  const push = (to: unknown) => {
    const next = typeof to === "string" ? to : ((to as { pathname?: string }).pathname ?? "/");
    setHistory(({ entries, index }) => ({
      entries: [...entries.slice(0, index + 1), next],
      index: index + 1,
    }));
  };
  const go = (delta: number) => {
    setHistory(({ entries, index }) => ({ entries, index: index + delta }));
  };

  return (
    <AppShell
      items={[
        { to: "/", label: "Início", icon: "home" },
        { to: "/tarefas", label: "Tarefas", icon: "list-checks" },
      ]}
      footerItems={[]}
      user={{ name: "Ana", code: "SIGP07" }}
      onSignOut={vi.fn()}
      location={path}
      locationKey={`${history.index}:${path}`}
      navigator={{
        createHref: (to) => (typeof to === "string" ? to : (to.pathname ?? "/")),
        push,
        replace: push,
        go,
      }}
      tabBar={
        <p>
          guias
          <button
            type="button"
            onClick={() => {
              go(-1);
            }}
          >
            voltar
          </button>
          <button
            type="button"
            onClick={() => {
              go(1);
            }}
          >
            avançar
          </button>
        </p>
      }
    >
      <h1>{path === "/" ? "Início" : "Tarefas"}</h1>
    </AppShell>
  );
}

// O botão de tema da topbar consulta a sessão; aqui não há ninguém logado.
const noSession: SessionApi = {
  session: { status: "anonymous", signedOut: false },
  signIn: vi.fn(),
  signOut: vi.fn(),
  expire: vi.fn(),
  refresh: vi.fn(),
};

const renderShell = () =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <SessionContext value={noSession}>
        <ToastProvider>
          <Demo />
        </ToastProvider>
      </SessionContext>
    </QueryClientProvider>,
  );

const menuButton = () => screen.getByRole("button", { name: "Abrir menu" });

describe("AppShell abaixo de 1024 px", () => {
  beforeEach(() => {
    viewport(false);
  });

  it("abre a gaveta pelo botão, prende o foco e fecha com Esc", async () => {
    renderShell();
    const drawer = screen.getByRole("dialog", { name: "Menu lateral", hidden: true });
    expect(drawer.getAttribute("data-open")).toBe("false");

    await userEvent.click(menuButton());

    expect(drawer.getAttribute("data-open")).toBe("true");
    expect(menuButton().getAttribute("aria-expanded")).toBe("true");
    expect(drawer.contains(document.activeElement)).toBe(true);
    expect(screen.getByRole("main").parentElement?.hasAttribute("inert")).toBe(true);

    await userEvent.keyboard("{Escape}");
    expect(drawer.getAttribute("data-open")).toBe("false");
    expect(document.activeElement).toBe(menuButton());
    expect(screen.getByRole("main").parentElement?.hasAttribute("inert")).toBe(false);
  });

  it("não reabre sozinha ao voltar e avançar no histórico", async () => {
    renderShell();
    await userEvent.click(menuButton());
    await userEvent.click(screen.getByRole("link", { name: "Tarefas" }));
    await userEvent.click(menuButton());

    // Os botões de histórico ficam atrás da gaveta (inert): clique direto.
    fireEvent.click(screen.getByText("voltar"));
    expect(menuButton().getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(screen.getByText("avançar"));

    expect(screen.getByRole("heading", { level: 1, name: "Tarefas" })).toBeDefined();
    expect(menuButton().getAttribute("aria-expanded")).toBe("false");
  });

  it("fecha ao escolher um destino ou clicar fora", async () => {
    renderShell();

    await userEvent.click(menuButton());
    await userEvent.click(screen.getByRole("link", { name: "Tarefas" }));
    expect(screen.getByRole("heading", { level: 1, name: "Tarefas" })).toBeDefined();
    expect(menuButton().getAttribute("aria-expanded")).toBe("false");

    await userEvent.click(menuButton());
    await userEvent.click(screen.getByTestId("drawer-backdrop"));
    expect(menuButton().getAttribute("aria-expanded")).toBe("false");
  });
});

describe("Pular para o conteúdo", () => {
  it("leva o foco ao conteúdo sem mexer no endereço, que é o da guia", async () => {
    renderShell();
    window.history.replaceState(null, "", "/tarefas");

    await userEvent.click(screen.getByRole("link", { name: "Pular para o conteúdo" }));

    expect(document.activeElement).toBe(screen.getByRole("main"));
    expect(window.location.hash).toBe("");
  });
});

describe("AppShell a partir de 1024 px", () => {
  it("mostra a sidebar fixa, que recolhe para ícones", async () => {
    viewport(true);
    renderShell();

    expect(screen.queryByRole("dialog", { hidden: true })).toBeNull();
    expect(screen.getByText("guias")).toBeDefined();
    expect(screen.getByRole("link", { name: "Pular para o conteúdo" })).toBeDefined();

    await userEvent.click(screen.getByRole("button", { name: "Recolher menu" }));
    expect(screen.getByRole("link", { name: "Tarefas" }).getAttribute("title")).toBe("Tarefas");
    expect(screen.getByRole("button", { name: "Expandir menu" })).toBeDefined();
  });
});

describe("falha geral", () => {
  function Broken(): never {
    throw new Error("detalhe técnico interno");
  }

  it("mostra a tela de falha sem detalhes técnicos e se recupera em outra rota", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    const { rerender, container } = render(
      <ErrorBoundary resetKey="/a">
        <Broken />
      </ErrorBoundary>,
    );

    expect(screen.getByRole("heading", { level: 1, name: "Algo deu errado" })).toBeDefined();
    expect(screen.getByRole("button", { name: "Recarregar" })).toBeDefined();
    expect(container.textContent).not.toContain("detalhe técnico");

    rerender(
      <ErrorBoundary resetKey="/b">
        <p>ok</p>
      </ErrorBoundary>,
    );
    expect(screen.getByText("ok")).toBeDefined();
  });
});
