import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useNavigate } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AppShell, DESKTOP_QUERY } from "../app/AppShell";
import { ErrorBoundary } from "../app/ErrorBoundary";
import { ToastProvider } from "../components/Toast";

function viewport(desktop: boolean) {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: desktop && query === DESKTOP_QUERY,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
}

function History() {
  const navigate = useNavigate();
  return (
    <p>
      guias
      <button type="button" onClick={() => void navigate(-1)}>
        voltar
      </button>
      <button type="button" onClick={() => void navigate(1)}>
        avançar
      </button>
    </p>
  );
}

function renderShell() {
  return render(
    <ToastProvider>
      <MemoryRouter>
        <Routes>
          <Route
            element={
              <AppShell
                items={[
                  { to: "/", label: "Início", icon: "home" },
                  { to: "/tarefas", label: "Tarefas", icon: "list-checks" },
                ]}
                footerItems={[]}
                user={{ name: "Ana", code: "SIGP07" }}
                onSignOut={vi.fn()}
                tabBar={<History />}
              />
            }
          >
            <Route path="/" element={<h1>Início</h1>} />
            <Route path="/tarefas" element={<h1>Tarefas</h1>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </ToastProvider>,
  );
}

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
