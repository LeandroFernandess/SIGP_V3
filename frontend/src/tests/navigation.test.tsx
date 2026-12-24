import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";

import type { NavItem } from "../components/navigation";
import { Sidebar, type SidebarProps } from "../components/Sidebar";
import { TabBar, type TabItem } from "../components/TabBar";
import { Topbar } from "../components/Topbar";

const items: NavItem[] = [
  { to: "/", label: "Início", icon: "home" },
  { to: "/tarefas", label: "Tarefas", icon: "list-checks" },
];
const footerItems: NavItem[] = [{ to: "/configuracoes", label: "Configurações", icon: "settings" }];

function renderSidebar(props: Partial<SidebarProps> = {}) {
  const handlers = { onSignOut: vi.fn(), onClose: vi.fn(), onNavigate: vi.fn() };
  render(
    <MemoryRouter initialEntries={["/tarefas"]}>
      <Sidebar
        items={items}
        footerItems={footerItems}
        user={{ name: "Ana Beatriz", code: "SIGP07" }}
        {...handlers}
        {...props}
      />
    </MemoryRouter>,
  );
  return handlers;
}

describe("Sidebar", () => {
  it("mostra logo, seções, Configurações, usuário e Sair", async () => {
    const { onSignOut, onNavigate } = renderSidebar();
    const nav = screen.getByRole("navigation", { name: "Principal" });

    expect(
      within(nav)
        .getAllByRole("link")
        .map((link) => link.textContent),
    ).toEqual(["Início", "Tarefas", "Configurações"]);
    expect(within(nav).getByRole("link", { name: "Tarefas" }).getAttribute("aria-current")).toBe(
      "page",
    );
    expect(within(nav).getByRole("link", { name: "Início" }).hasAttribute("aria-current")).toBe(
      false,
    );
    expect(screen.getByText("SIGP07")).toBeDefined();
    expect(screen.getByText("Ana Beatriz")).toBeDefined();

    await userEvent.click(within(nav).getByRole("link", { name: "Início" }));
    expect(onNavigate).toHaveBeenCalledOnce();
    await userEvent.click(screen.getByRole("button", { name: "Sair" }));
    expect(onSignOut).toHaveBeenCalledOnce();
  });

  it("recolhida, mantém os nomes para o leitor de tela e como dica", async () => {
    const onToggleCollapsed = vi.fn();
    renderSidebar({ collapsed: true, onToggleCollapsed });

    expect(screen.getByRole("link", { name: "Tarefas" }).getAttribute("title")).toBe("Tarefas");
    await userEvent.click(screen.getByRole("button", { name: "Expandir menu" }));
    expect(onToggleCollapsed).toHaveBeenCalledOnce();
  });

  it("como gaveta, é um diálogo que pode ser fechado e nunca fica recolhida", async () => {
    const { onClose } = renderSidebar({ drawer: true, open: true, collapsed: true });
    const dialog = screen.getByRole("dialog", { name: "Menu lateral" });

    expect(dialog.getAttribute("data-open")).toBe("true");
    expect(screen.getByRole("link", { name: "Tarefas" }).hasAttribute("title")).toBe(false);
    await userEvent.click(screen.getByRole("button", { name: "Fechar menu" }));
    expect(onClose).toHaveBeenCalledOnce();
  });
});

describe("Topbar", () => {
  it("abre o menu e expõe o estado dele", async () => {
    const onMenuClick = vi.fn();
    render(
      <Topbar onMenuClick={onMenuClick} menuOpen={false} menuId="menu" actions={<span>ação</span>}>
        guias
      </Topbar>,
    );
    const button = screen.getByRole("button", { name: "Abrir menu" });

    await userEvent.click(button);

    expect(onMenuClick).toHaveBeenCalledOnce();
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(button.getAttribute("aria-controls")).toBe("menu");
    expect(screen.getByText("guias")).toBeDefined();
    expect(screen.getByText("ação")).toBeDefined();
  });
});

const tabs: TabItem[] = [
  { id: "home", label: "Início", icon: "home", closable: false },
  { id: "todos", label: "Tarefas", icon: "list-checks" },
  { id: "vault", label: "Senhas", icon: "lock" },
];

function renderTabs(initial = "home") {
  const handlers = { onClose: vi.fn(), onNew: vi.fn() };
  function Demo() {
    const [active, setActive] = useState(initial);
    return <TabBar tabs={tabs} activeId={active} onSelect={setActive} {...handlers} />;
  }
  render(<Demo />);
  return handlers;
}

const selected = () => screen.getByRole("tab", { selected: true }).textContent;

describe("TabBar", () => {
  it("segue o padrão de abas: setas, Home e End, com um só ponto de Tab", async () => {
    renderTabs();
    screen.getByRole("tab", { name: "Início" }).focus();

    await userEvent.keyboard("{ArrowRight}");
    expect(selected()).toBe("Tarefas");
    expect(document.activeElement).toBe(screen.getByRole("tab", { name: "Tarefas" }));
    await userEvent.keyboard("{End}");
    expect(selected()).toBe("Senhas");
    await userEvent.keyboard("{ArrowRight}");
    expect(selected()).toBe("Início");
    await userEvent.keyboard("{ArrowLeft}");
    expect(selected()).toBe("Senhas");
    await userEvent.keyboard("{Home}");
    expect(selected()).toBe("Início");
    expect(screen.getAllByRole("tab").map((tab) => tab.getAttribute("tabindex"))).toEqual([
      "0",
      "-1",
      "-1",
    ]);
  });

  it("fecha com Delete ou com o X, menos a guia que não fecha", async () => {
    const { onClose } = renderTabs("todos");

    screen.getByRole("tab", { name: "Tarefas" }).focus();
    await userEvent.keyboard("{Delete}");
    await userEvent.click(screen.getByTestId("close-vault"));
    expect(onClose.mock.calls).toEqual([["todos"], ["vault"]]);
    // Fechar não seleciona a guia fechada.
    expect(selected()).toBe("Tarefas");

    screen.getByRole("tab", { name: "Início" }).focus();
    await userEvent.keyboard("{Delete}");
    expect(onClose).toHaveBeenCalledTimes(2);
    expect(screen.queryByTestId("close-home")).toBeNull();
  });

  it("fechando pelo teclado, o foco passa para a guia que ficou ativa", async () => {
    function Removing() {
      const [open, setOpen] = useState(tabs);
      const [active, setActive] = useState("todos");
      return (
        <TabBar
          tabs={open}
          activeId={active}
          onSelect={setActive}
          onNew={vi.fn()}
          onClose={(id) => {
            const rest = open.filter((tab) => tab.id !== id);
            setOpen(rest);
            setActive(rest.at(-1)?.id ?? "");
          }}
        />
      );
    }
    render(<Removing />);

    screen.getByRole("tab", { name: "Tarefas" }).focus();
    await userEvent.keyboard("{Delete}");
    expect(document.activeElement).toBe(screen.getByRole("tab", { name: "Senhas" }));
    await userEvent.keyboard("{Delete}");
    expect(document.activeElement).toBe(screen.getByRole("tab", { name: "Início" }));
  });

  it("anuncia os atalhos das guias e do botão de nova guia", () => {
    renderTabs("todos");

    const shortcuts = screen
      .getAllByRole("tab")
      .map((tab) => tab.getAttribute("aria-keyshortcuts"));
    expect(shortcuts).toEqual(["Alt+1", "Alt+2 Delete Alt+W", "Alt+3 Delete Alt+W"]);
    expect(
      screen.getByRole("button", { name: "Nova guia" }).getAttribute("aria-keyshortcuts"),
    ).toBe("Alt+T");
  });

  it("no celular, troca e fecha pela lista suspensa", async () => {
    const { onClose, onNew } = renderTabs();
    const select = screen.getByRole("combobox", { name: "Guia atual" });

    expect(screen.queryByRole("button", { name: /Fechar guia/ })).toBeNull();
    await userEvent.selectOptions(select, "vault");
    expect(selected()).toBe("Senhas");
    await userEvent.click(screen.getByRole("button", { name: "Fechar guia Senhas" }));
    expect(onClose).toHaveBeenCalledWith("vault");
    await userEvent.click(screen.getByRole("button", { name: "Nova guia" }));
    expect(onNew).toHaveBeenCalledOnce();
  });
});
