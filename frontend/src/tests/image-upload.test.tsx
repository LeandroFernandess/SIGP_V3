/* O componente de envio de imagem: aviso antes do envio, prévia e limpeza. */
import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ImageUpload } from "../components/ImageUpload";

const MB = 1024 * 1024;
const png = (name = "foto.png", size = 10) =>
  new File([new Uint8Array(size)], name, { type: "image/png" });

let created: string[];
let revoked: string[];

beforeEach(() => {
  created = [];
  revoked = [];
  URL.createObjectURL = vi.fn(() => {
    const url = `blob:teste/${created.length + 1}`;
    created.push(url);
    return url;
  });
  URL.revokeObjectURL = vi.fn((url: string) => {
    revoked.push(url);
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

function Demo({
  onChange,
  error,
}: {
  onChange?: (file: File | null) => void;
  error?: string | undefined;
}) {
  const [file, setFile] = useState<File | null>(null);
  return (
    <ImageUpload
      label="Escolher foto"
      extensions={["jpg", "jpeg", "png", "webp"]}
      accept="image/jpeg,image/png,image/webp"
      typesLabel="JPEG, PNG ou WebP"
      subject="A foto"
      maxBytes={2 * MB}
      previewAlt="Prévia da foto escolhida"
      hint="JPEG, PNG ou WebP, até 2 MB."
      file={file}
      error={error}
      onChange={(next) => {
        setFile(next);
        onChange?.(next);
      }}
    />
  );
}

const input = () => screen.getByLabelText<HTMLInputElement>("Escolher foto");
const choose = (file: File) => userEvent.upload(input(), file, { applyAccept: false });

describe("ImageUpload", () => {
  it("entrega o arquivo válido e mostra a prévia, o nome e o tamanho", async () => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);
    const file = png("Minha Foto.PNG", 1536 * 1024);

    await choose(file);

    expect(onChange).toHaveBeenLastCalledWith(file);
    const preview = screen.getByRole("img", { name: "Prévia da foto escolhida" });
    expect(preview.getAttribute("src")).toBe("blob:teste/1");
    expect(screen.getByText(/Minha Foto\.PNG/).textContent).toContain("1,5 MB");
    expect(input().getAttribute("accept")).toBe("image/jpeg,image/png,image/webp");
  });

  it.each([
    ["desenho.svg", "Tipo de arquivo não aceito. Envie JPEG, PNG ou WebP."],
    ["foto.gif", "Tipo de arquivo não aceito. Envie JPEG, PNG ou WebP."],
    ["semextensao", "Tipo de arquivo não aceito. Envie JPEG, PNG ou WebP."],
  ])("recusa %s antes do envio", async (name, message) => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);

    await choose(png(name));

    expect(screen.getByRole("alert").textContent).toContain(message);
    expect(onChange).toHaveBeenLastCalledWith(null);
    expect(screen.queryByRole("img")).toBeNull();
    expect(input().getAttribute("aria-invalid")).toBe("true");
    expect(input().getAttribute("aria-describedby")).toContain("-error");
  });

  it("aceita o limite exato e recusa um byte a mais, dizendo o limite", async () => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);
    const exact = png("a.png", 2 * MB);
    await choose(exact);
    expect(onChange).toHaveBeenLastCalledWith(exact);

    await choose(png("b.png", 2 * MB + 1));

    expect(screen.getByRole("alert").textContent).toContain("A foto deve ter no máximo 2 MB.");
    expect(onChange).toHaveBeenLastCalledWith(null);
  });

  it("recusa um arquivo vazio", async () => {
    render(<Demo />);

    await choose(png("a.png", 0));

    expect(screen.getByRole("alert").textContent).toContain("O arquivo está vazio.");
  });

  it("descartar limpa a escolha, libera a prévia e devolve o foco ao campo", async () => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);
    await choose(png());

    await userEvent.click(screen.getByRole("button", { name: "Descartar" }));

    expect(onChange).toHaveBeenLastCalledWith(null);
    expect(screen.queryByRole("img")).toBeNull();
    expect(revoked).toEqual(created);
    expect(document.activeElement).toBe(input());
  });

  it("libera a prévia anterior ao trocar e a última ao sair da tela", async () => {
    const { unmount } = render(<Demo />);
    await choose(png("a.png"));
    await choose(png("b.png"));
    expect(revoked).toContain(created[0]);

    unmount();

    expect([...revoked].sort()).toEqual([...created].sort());
  });

  it("o mesmo arquivo pode ser escolhido de novo", async () => {
    render(<Demo />);
    await choose(png("a.png"));

    expect(input().value).toBe("");
  });

  it("se a prévia não puder ser desenhada, avisa em vez de mostrar imagem quebrada", async () => {
    render(<Demo />);
    await choose(png());

    fireEvent.error(screen.getByRole("img"));

    expect(screen.queryByRole("img")).toBeNull();
    expect(screen.getByText("Não foi possível mostrar a prévia.")).toBeDefined();
  });

  it("mostra o erro do servidor, até que outro arquivo seja escolhido", () => {
    render(<Demo error="O conteúdo do arquivo não é um PNG válido." />);

    expect(screen.getByRole("alert").textContent).toContain("não é um PNG válido");
    expect(input().getAttribute("aria-invalid")).toBe("true");
  });

  it("cancelar a janela de arquivos mantém o que estava escolhido", async () => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);
    await choose(png());
    onChange.mockClear();

    fireEvent.change(input(), { target: { files: [] } });

    expect(onChange).not.toHaveBeenCalled();
    expect(screen.getByRole("img")).toBeDefined();
  });
});
