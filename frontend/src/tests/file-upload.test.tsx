/* O campo de envio de arquivo: aviso antes do envio, nome, tamanho e substituição. */
import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { FileUpload, type FileUploadProps } from "../components/FileUpload";

const MB = 1024 * 1024;
const file = (name: string, size = 2048, type = "application/pdf") =>
  new File([new Uint8Array(size)], name, { type });

function Demo(props: Partial<FileUploadProps>) {
  const [chosen, setChosen] = useState<File | null>(null);
  return (
    <FileUpload
      title="Arquivo"
      label="Escolher arquivo"
      extensions={["pdf", "png"]}
      accept=".pdf,.png"
      typesLabel="PDF ou PNG"
      subject="O arquivo"
      maxBytes={10 * MB}
      hint="PDF ou PNG, até 10 MB."
      {...props}
      file={chosen}
      onChange={(next) => {
        setChosen(next);
        props.onChange?.(next);
      }}
    />
  );
}

const input = () => screen.getByLabelText<HTMLInputElement>("Escolher arquivo");
/** Sem o filtro `accept` do `userEvent`: o navegador deixa escolher "Todos os arquivos". */
const choose = (chosen: File) => {
  fireEvent.change(input(), { target: { files: [chosen] } });
};

describe("FileUpload", () => {
  it("é um grupo com nome, e o campo diz o que aceita", () => {
    render(<Demo required />);

    expect(screen.getByRole("group", { name: /^Arquivo/ })).toBeDefined();
    expect(input().getAttribute("accept")).toBe(".pdf,.png");
    expect(input().required).toBe(true);
    const described = input().getAttribute("aria-describedby") ?? "";
    expect(document.getElementById(described)?.textContent).toBe("PDF ou PNG, até 10 MB.");
  });

  it("aceita o arquivo e mostra nome e tamanho", async () => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);
    const chosen = file("nota.PDF", 1.5 * MB);

    await userEvent.upload(input(), chosen);

    expect(onChange).toHaveBeenLastCalledWith(chosen);
    expect(screen.getByText("nota.PDF (1,5 MB)")).toBeDefined();
    expect(screen.queryByRole("alert")?.textContent).toBe("");
  });

  it.each([
    [file("desenho.svg", 10, "image/svg+xml"), "Tipo de arquivo não aceito. Envie PDF ou PNG."],
    [file("sem-extensao", 10), "Tipo de arquivo não aceito. Envie PDF ou PNG."],
    [file("vazio.pdf", 0), "O arquivo está vazio."],
    [file("grande.pdf", 11 * MB), "O arquivo deve ter no máximo 10 MB."],
  ])("recusa antes do envio: %#", (chosen, message) => {
    const onChange = vi.fn();
    const onRefusal = vi.fn();
    render(<Demo onChange={onChange} onRefusal={onRefusal} />);

    choose(chosen);

    expect(screen.getByRole("alert").textContent).toBe(message);
    expect(onChange).toHaveBeenLastCalledWith(null);
    expect(onRefusal).toHaveBeenLastCalledWith(message);
    expect(input().getAttribute("aria-invalid")).toBe("true");
  });

  it("aceita exatamente o limite", () => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);

    choose(file("limite.pdf", 10 * MB));

    expect(screen.getByRole("alert").textContent).toBe("");
    expect(onChange).toHaveBeenLastCalledWith(expect.any(File));
  });

  it("descartar limpa a escolha e a recusa, e devolve o foco ao campo", async () => {
    const onRefusal = vi.fn();
    render(<Demo onRefusal={onRefusal} />);
    choose(file("desenho.svg"));

    await userEvent.click(screen.getByRole("button", { name: "Descartar" }));

    expect(screen.getByRole("alert").textContent).toBe("");
    expect(onRefusal).toHaveBeenLastCalledWith(undefined);
    expect(screen.queryByRole("button", { name: "Descartar" })).toBeNull();
    expect(document.activeElement).toBe(input());
  });

  it("o mesmo arquivo pode ser escolhido de novo", async () => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);
    const chosen = file("a.pdf");

    await userEvent.upload(input(), chosen);
    await userEvent.upload(input(), chosen);

    expect(onChange).toHaveBeenCalledTimes(2);
    expect(input().value).toBe("");
  });

  it("na edição mostra o arquivo atual e o que vai substituí-lo", async () => {
    render(<Demo current={{ name: "antigo.pdf", size: 2048 }} />);

    expect(screen.getByText("Arquivo atual: antigo.pdf (2 KB)")).toBeDefined();
    await userEvent.upload(input(), file("novo.pdf"));

    expect(screen.getByText("Substituir por: novo.pdf (2 KB)")).toBeDefined();
    expect(screen.getByText("Arquivo atual: antigo.pdf (2 KB)")).toBeDefined();
  });

  it("mostra o erro da API, que a recusa local substitui", () => {
    render(<Demo error="O conteúdo do arquivo não é um PDF válido." />);

    expect(screen.getByRole("alert").textContent).toBe(
      "O conteúdo do arquivo não é um PDF válido.",
    );
    choose(file("x.svg"));
    expect(screen.getByRole("alert").textContent).toContain("Tipo de arquivo não aceito.");
  });

  it("desabilitado, não deixa escolher nem descartar", async () => {
    const onChange = vi.fn();
    render(<Demo disabled onChange={onChange} />);

    await userEvent.upload(input(), file("a.pdf"));

    expect(input().disabled).toBe(true);
    expect(onChange).not.toHaveBeenCalled();
  });
});
