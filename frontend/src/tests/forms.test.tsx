import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { Button } from "../components/Button";
import { Checkbox } from "../components/Checkbox";
import { IconButton } from "../components/IconButton";
import { Input } from "../components/Input";
import { Select } from "../components/Select";
import { Spinner } from "../components/Spinner";
import { Switch } from "../components/Switch";
import { Textarea } from "../components/Textarea";

describe("Button", () => {
  it("não envia o formulário por padrão e responde ao clique", async () => {
    const onClick = vi.fn();
    const onSubmit = vi.fn();
    render(
      <form onSubmit={onSubmit}>
        <Button onClick={onClick}>Salvar</Button>
      </form>,
    );

    await userEvent.click(screen.getByRole("button", { name: "Salvar" }));

    expect(onClick).toHaveBeenCalledOnce();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("carregando, fica ocupado e não aceita clique", async () => {
    const onClick = vi.fn();
    render(
      <Button loading onClick={onClick}>
        Salvar
      </Button>,
    );
    const button = screen.getByRole("button", { name: "Salvar" });

    await userEvent.click(button);

    expect(button.getAttribute("aria-busy")).toBe("true");
    expect(button).toHaveProperty("disabled", true);
    expect(onClick).not.toHaveBeenCalled();
  });

  it("desabilitado não aceita clique", () => {
    render(<Button disabled>Salvar</Button>);

    expect(screen.getByRole("button")).toHaveProperty("disabled", true);
  });
});

describe("IconButton", () => {
  it("tem nome acessível e ícone decorativo", () => {
    render(<IconButton icon="plus" label="Adicionar" />);
    const button = screen.getByRole("button", { name: "Adicionar" });

    expect(button.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
    expect(button.className).toContain("size-11");
  });

  it("carregando, fica bloqueado", () => {
    render(<IconButton icon="plus" label="Adicionar" loading />);

    expect(screen.getByRole("button")).toHaveProperty("disabled", true);
  });
});

describe("Spinner", () => {
  it("anuncia o carregamento", () => {
    render(<Spinner label="Carregando tarefas" />);

    expect(screen.getByRole("status").textContent).toBe("Carregando tarefas");
  });

  it("decorativo, não anuncia nada", () => {
    render(<Spinner decorative />);

    expect(screen.queryByRole("status")).toBeNull();
  });
});

describe.each([
  ["Input", Input],
  ["Textarea", Textarea],
] as const)("%s", (_, Field) => {
  it("liga rótulo, dica e erro ao campo", () => {
    render(
      <Field label="Título" hint="Até 80 letras" error="Este campo é obrigatório." required />,
    );
    const field = screen.getByRole("textbox", { name: "Título" });
    const description = (field.getAttribute("aria-describedby") ?? "")
      .split(" ")
      .map((id) => document.getElementById(id)?.textContent);

    expect(field.getAttribute("aria-invalid")).toBe("true");
    expect(field).toHaveProperty("required", true);
    expect(description).toEqual(["Até 80 letras", "Este campo é obrigatório."]);
  });

  it("sem erro, não se declara inválido", () => {
    render(<Field label="Título" />);
    const field = screen.getByRole("textbox");

    expect(field.hasAttribute("aria-invalid")).toBe(false);
    expect(field.hasAttribute("aria-describedby")).toBe(false);
    // 16 px: o iOS não dá zoom ao focar (PRD §12.5).
    expect(field.className).toContain("text-base");
  });

  it("aceita digitação e pode ser desabilitado", async () => {
    render(
      <>
        <Field label="Livre" />
        <Field label="Travado" disabled />
      </>,
    );

    await userEvent.type(screen.getByRole("textbox", { name: "Livre" }), "leite");

    expect(screen.getByRole("textbox", { name: "Livre" })).toHaveProperty("value", "leite");
    expect(screen.getByRole("textbox", { name: "Travado" })).toHaveProperty("disabled", true);
  });
});

describe("Select", () => {
  const options = [
    { value: "low", label: "Baixa" },
    { value: "high", label: "Alta" },
  ];

  it("oferece as opções e a vazia", async () => {
    render(<Select label="Prioridade" placeholder="Todas" options={options} />);
    const select = screen.getByRole("combobox", { name: "Prioridade" });

    await userEvent.selectOptions(select, "high");

    expect(select).toHaveProperty("value", "high");
    expect(screen.getAllByRole("option").map((o) => o.textContent)).toEqual([
      "Todas",
      "Baixa",
      "Alta",
    ]);
  });

  it("mostra o erro", () => {
    render(<Select label="Prioridade" options={options} error="Escolha uma." />);

    expect(screen.getByRole("combobox").getAttribute("aria-invalid")).toBe("true");
    expect(screen.getByText("Escolha uma.")).toBeDefined();
  });
});

describe("Checkbox", () => {
  it("marca ao clicar no rótulo", async () => {
    render(<Checkbox label="Aceito" />);

    await userEvent.click(screen.getByText("Aceito"));

    expect(screen.getByRole("checkbox", { name: "Aceito" })).toHaveProperty("checked", true);
  });

  it("mostra erro e respeita o estado desabilitado", () => {
    render(<Checkbox label="Aceito" error="É obrigatório aceitar." disabled />);
    const box = screen.getByRole("checkbox");

    expect(box.getAttribute("aria-invalid")).toBe("true");
    expect(box).toHaveProperty("disabled", true);
    expect(screen.getByText("É obrigatório aceitar.").id).toBe(
      box.getAttribute("aria-describedby"),
    );
  });
});

describe("Switch", () => {
  function Controlled() {
    const [on, setOn] = useState(false);
    return <Switch label="Lembretes" checked={on} onChange={setOn} />;
  }

  it("liga e desliga pelo clique e pelo teclado", async () => {
    render(<Controlled />);
    const control = screen.getByRole("switch", { name: "Lembretes" });

    await userEvent.click(control);
    expect(control.getAttribute("aria-checked")).toBe("true");

    await userEvent.keyboard(" ");
    expect(control.getAttribute("aria-checked")).toBe("false");
  });

  it("liga ao clicar no rótulo", async () => {
    render(<Controlled />);

    await userEvent.click(screen.getByText("Lembretes"));

    expect(screen.getByRole("switch").getAttribute("aria-checked")).toBe("true");
  });

  it.each([
    ["desabilitado", { disabled: true }],
    ["carregando", { loading: true }],
  ])("%s, não muda", async (_, props) => {
    const onChange = vi.fn();
    render(<Switch label="Lembretes" checked={false} onChange={onChange} {...props} />);

    await userEvent.click(screen.getByRole("switch"));

    expect(onChange).not.toHaveBeenCalled();
  });
});
