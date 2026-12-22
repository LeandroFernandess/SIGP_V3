import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";

import { Avatar } from "../components/Avatar";
import { Badge } from "../components/Badge";
import { Card } from "../components/Card";
import { EmptyState } from "../components/EmptyState";
import { initials } from "../components/initials";
import { List } from "../components/List";
import { pageRange } from "../components/pageRange";
import { Pagination } from "../components/Pagination";

describe("Card", () => {
  it("com título é uma região nomeada", () => {
    render(<Card title="Tarefas">4 pendentes</Card>);

    expect(screen.getByRole("region", { name: "Tarefas" }).textContent).toContain("4 pendentes");
  });

  it("com destino é um link", () => {
    render(
      <MemoryRouter>
        <Card title="Tarefas" to="/tarefas">
          4 pendentes
        </Card>
      </MemoryRouter>,
    );

    expect(screen.getByRole("link").getAttribute("href")).toBe("/tarefas");
  });
});

describe("Badge", () => {
  it.each(["danger", "success", "warning"] as const)(
    "o tom %s vem com ícone e texto, não só cor",
    (tone) => {
      const { container } = render(<Badge tone={tone}>Situação</Badge>);

      expect(container.querySelector("svg")).not.toBeNull();
      expect(screen.getByText("Situação")).toBeDefined();
      // Fundo próprio: o contraste não depende de onde o selo está.
      expect(screen.getByText("Situação").className).toContain("bg-bg");
    },
  );

  it("o neutro dispensa ícone", () => {
    const { container } = render(<Badge>Casa</Badge>);

    expect(container.querySelector("svg")).toBeNull();
  });
});

describe("EmptyState", () => {
  it("mostra ilustração, título no nível pedido, texto e ação", () => {
    const { container } = render(
      <EmptyState
        illustration="todos"
        headingLevel={1}
        title="Nenhuma tarefa"
        description="Crie a primeira."
        action={<button type="button">Criar</button>}
      />,
    );

    expect(screen.getByRole("heading", { level: 1, name: "Nenhuma tarefa" })).toBeDefined();
    expect(screen.getByText("Crie a primeira.")).toBeDefined();
    expect(screen.getByRole("button", { name: "Criar" })).toBeDefined();
    expect(container.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
  });
});

interface Task {
  id: number;
  title: string;
}

describe("List", () => {
  const columns = [{ key: "title", header: "Título", render: (row: Task) => row.title }];
  const rows: Task[] = [{ id: 1, title: "Renovar CNH" }];
  const list = (props: Partial<Parameters<typeof List<Task>>[0]> = {}) => (
    <List caption="Tarefas" columns={columns} rows={rows} rowKey={(row) => row.id} {...props} />
  );

  it("desenha a tabela e os cartões do celular com os mesmos dados", () => {
    render(list({ actions: () => <button type="button">Editar</button> }));
    const table = screen.getByRole("table", { name: "Tarefas" });
    const cards = screen.getByRole("list", { name: "Tarefas" });

    expect(within(table).getByRole("columnheader", { name: "Título" })).toBeDefined();
    expect(within(table).getByRole("cell", { name: "Renovar CNH" })).toBeDefined();
    expect(within(table).getByRole("button", { name: "Editar" })).toBeDefined();
    expect(within(cards).getByText("Renovar CNH")).toBeDefined();
    expect(within(cards).getByRole("button", { name: "Editar" })).toBeDefined();
    // Cada versão só aparece na sua faixa de largura.
    expect(table.parentElement?.className).toContain("hidden");
    expect(cards.className).toContain("md:hidden");
  });

  it("carregando, mostra o indicador", () => {
    render(list({ loading: true }));

    expect(screen.getByRole("status").textContent).toBe("Carregando Tarefas");
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("vazia, mostra o que foi pedido", () => {
    render(list({ rows: [], empty: <p>Nenhuma tarefa</p> }));

    expect(screen.getByText("Nenhuma tarefa")).toBeDefined();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("vazia sem conteúdo próprio, avisa", () => {
    render(list({ rows: [] }));

    expect(screen.getByText("Nada por aqui.")).toBeDefined();
  });
});

describe("Pagination", () => {
  it.each([
    [1, 3, [1, 2, 3]],
    [1, 10, [1, 2, null, 10]],
    [5, 10, [1, null, 4, 5, 6, null, 10]],
    [3, 10, [1, 2, 3, 4, null, 10]],
    [10, 10, [1, null, 9, 10]],
  ])("na página %i de %i mostra %j", (page, count, expected) => {
    expect(pageRange(page, count)).toEqual(expected);
  });

  it("muda de página pelos botões e marca a atual", async () => {
    const onPageChange = vi.fn();
    render(<Pagination page={2} pageCount={3} onPageChange={onPageChange} />);

    expect(screen.getByRole("button", { name: "Página 2" }).getAttribute("aria-current")).toBe(
      "page",
    );
    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));
    await userEvent.click(screen.getByRole("button", { name: "Página anterior" }));
    await userEvent.click(screen.getByRole("button", { name: "Página 3" }));

    expect(onPageChange.mock.calls).toEqual([[3], [1], [3]]);
  });

  it("trava nas pontas", () => {
    render(<Pagination page={1} pageCount={2} onPageChange={vi.fn()} />);

    expect(screen.getByRole("button", { name: "Página anterior" })).toHaveProperty(
      "disabled",
      true,
    );
    expect(screen.getByRole("button", { name: "Próxima página" })).toHaveProperty(
      "disabled",
      false,
    );
  });

  it("some quando há uma página só", () => {
    const { container } = render(<Pagination page={1} pageCount={1} onPageChange={vi.fn()} />);

    expect(container.childElementCount).toBe(0);
  });
});

describe("Avatar", () => {
  it.each([
    ["Ana Beatriz Souza", "AS"],
    ["  ana  ", "A"],
    ["Érica lima", "ÉL"],
    ["", ""],
  ])("iniciais de %j são %j", (name, expected) => {
    expect(initials(name)).toBe(expected);
  });

  it("sem foto, desenha as iniciais em SVG", () => {
    render(<Avatar name="Ana Beatriz" />);

    expect(screen.getByRole("img", { name: "Ana Beatriz" }).textContent).toBe("AB");
  });

  it("decorativo, some do leitor de tela", () => {
    render(<Avatar name="Ana Beatriz" decorative />);

    expect(screen.queryByRole("img")).toBeNull();
  });

  it("com foto, mostra a imagem", () => {
    render(<Avatar name="Ana" src="/media-protegida/foto" />);

    expect(screen.getByRole("img", { name: "Ana" }).getAttribute("src")).toBe(
      "/media-protegida/foto",
    );
  });
});
