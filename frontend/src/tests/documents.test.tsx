/*
 * Tela Documentos (RF11): lista com o ícone do tipo, filtro por categoria, busca
 * por nome, envio e substituição do arquivo, download protegido e exclusão.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  fakeApi,
  heading,
  json,
  noContent,
  page,
  refusal,
  renderAt,
  sectionList,
  signedIn,
  storedDocument,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const LIST = "GET /api/v1/documents/";
const CREATE = "POST /api/v1/documents/";
const OPTIONS = "GET /api/v1/documents/options/";
const MB = 1024 * 1024;

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const deed = storedDocument(1, "Escritura", {
  category: "property",
  category_label: "Imóvel",
  description: "Registro no cartório",
  size_bytes: 1.5 * MB,
});
const photo = storedDocument(2, "Carteira", {
  original_filename: "Carteira de identidade.png",
  file_kind: "image",
  file_kind_label: "Imagem",
});
const budget = storedDocument(3, "Orçamento", {
  original_filename: "orcamento.xlsx",
  file_kind: "spreadsheet",
  file_kind_label: "Planilha",
});
const contract = storedDocument(4, "Contrato", {
  original_filename: "contrato.docx",
  file_kind: "document",
  file_kind_label: "Documento",
});

function start(routes: Parameters<typeof fakeApi>[0] = {}, rows = [deed, photo]) {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["documents"])),
    [LIST]: json(200, page(rows)),
    ...routes,
  });
  const view = renderAt("/documentos");
  return { api, ...view };
}

/** A tabela (≥ 768 px); os cartões repetem o conteúdo no jsdom. */
const table = () => screen.findByRole("table", { name: "Documentos" });
const row = async (title: string) =>
  within(await table()).getByRole("row", { name: new RegExp(title) });
/** Os nomes na ordem das linhas, lidos do nome do botão de editar. */
const names = async () =>
  within(await table())
    .getAllByRole("button", { name: /^Editar / })
    .map((button) => button.getAttribute("aria-label")?.slice("Editar ".length));

const newButton = () => screen.findByRole("button", { name: "Novo documento" });
const form = () => screen.findByRole("form", { name: /documento$/i });
const field = async <Element extends HTMLElement = HTMLElement>(label: RegExp | string) =>
  within(await form()).getByLabelText<Element>(label);
const save = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Salvar" }));
const fileInput = () => field<HTMLInputElement>("Escolher arquivo");
/** Sem o filtro `accept` do `userEvent`: o navegador deixa escolher "Todos os arquivos". */
const forceChoose = async (chosen: File) => {
  fireEvent.change(await fileInput(), { target: { files: [chosen] } });
};
const pdf = (name = "contrato.pdf", size = 2048) =>
  new File([new Uint8Array(size)], name, { type: "application/pdf" });
const sent = (body: unknown) => Object.fromEntries((body as FormData).entries());
const posted = (api: ReturnType<typeof fakeApi>) =>
  api.calls.filter((call) => call.method === "POST" && call.path === "/api/v1/documents/");

describe("Documentos", () => {
  it("mostra o título, o ícone do tipo, o nome, a categoria e o tamanho", async () => {
    start({}, [deed, photo, budget, contract]);

    expect(await heading("Documentos")).toBeDefined();
    expect(await names()).toEqual(["Escritura", "Carteira", "Orçamento", "Contrato"]);
    const first = await row("Escritura");
    expect(within(first).getByRole("img", { name: "PDF" })).toBeDefined();
    expect(within(first).getByText("Imóvel")).toBeDefined();
    expect(within(first).getByText("1,5 MB")).toBeDefined();
    expect(within(first).getByText("Registro no cartório")).toBeDefined();
    expect(within(first).getByText("Escritura.pdf")).toBeDefined();
    expect(within(await row("Carteira")).getByRole("img", { name: "Imagem" })).toBeDefined();
    expect(within(await row("Orçamento")).getByRole("img", { name: "Planilha" })).toBeDefined();
    expect(within(await row("Contrato")).getByRole("img", { name: "Documento" })).toBeDefined();
    expect(document.title).toBe("Documentos — SIGP");
  });

  it("cada tipo tem um desenho diferente", async () => {
    start({}, [deed, photo, budget, contract]);
    await table();

    const drawings = ["PDF", "Imagem", "Planilha", "Documento"].map(
      (kind) => within(screen.getByRole("table")).getByRole("img", { name: kind }).innerHTML,
    );

    expect(new Set(drawings).size).toBe(4);
  });

  it("baixar é um link comum para o endpoint protegido, com o nome original", async () => {
    start();

    const link = within(await row("Carteira")).getByRole<HTMLAnchorElement>("link", {
      name: "Baixar Carteira",
    });

    expect(link.getAttribute("href")).toBe("/api/v1/documents/2/download/");
    expect(link.getAttribute("download")).toBe("Carteira de identidade.png");
    expect(link.getAttribute("target")).toBeNull();
  });

  it("o filtro mostra as categorias da API na ordem do RF11 (CA-11.5)", async () => {
    start();
    await table();

    const select = screen.getByLabelText<HTMLSelectElement>("Categoria");

    await waitFor(() => {
      expect([...select.options].map((option) => option.textContent)).toEqual([
        "Todas",
        "Pessoal",
        "Profissional",
        "Governo",
        "Imóvel",
        "Veículo",
        "Financeiro",
        "Saúde",
        "Educação",
        "Outros",
      ]);
    });
  });

  it("filtra por categoria na API", async () => {
    const { api } = start({
      "GET /api/v1/documents/?category=property": json(200, page([deed])),
    });
    await table();

    await userEvent.selectOptions(screen.getByLabelText("Categoria"), "Imóvel");

    await waitFor(async () => {
      expect(await names()).toEqual(["Escritura"]);
    });
    expect(api.last("GET", "/api/v1/documents/?category=property")).toBeDefined();
  });

  it("busca pelo nome na API, junto com a categoria, e limpa ao esvaziar", async () => {
    const { api } = start({
      "GET /api/v1/documents/?search=cart": json(200, page([photo])),
      "GET /api/v1/documents/?category=other&search=cart": json(200, page([])),
      "GET /api/v1/documents/?category=other": json(200, page([photo])),
    });
    await table();

    const box = screen.getByRole("searchbox", { name: "Buscar por nome" });
    await userEvent.type(box, "cart");
    expect(api.last("GET", "/api/v1/documents/?search=cart")).toBeUndefined();
    await userEvent.type(box, "{Enter}");

    await waitFor(async () => {
      expect(await names()).toEqual(["Carteira"]);
    });
    await userEvent.selectOptions(screen.getByLabelText("Categoria"), "other");
    expect(await screen.findByText("Nenhum documento encontrado.")).toBeDefined();
    expect(api.last("GET", "/api/v1/documents/?category=other&search=cart")).toBeDefined();
    expect(screen.queryByRole("heading", { name: "Nenhum documento ainda" })).toBeNull();

    await userEvent.clear(box);
    await waitFor(async () => {
      expect(await names()).toEqual(["Carteira"]);
    });
    expect(api.last("GET", "/api/v1/documents/?category=other")).toBeDefined();
  });

  it("o botão Buscar também pede à API, sem espaços nas pontas", async () => {
    const { api } = start({ "GET /api/v1/documents/?search=carta": json(200, page([])) });
    await table();

    await userEvent.type(screen.getByRole("searchbox"), "  carta ");
    await userEvent.click(screen.getByRole("button", { name: "Buscar" }));

    expect(await screen.findByText("Nenhum documento encontrado.")).toBeDefined();
    expect(api.last("GET", "/api/v1/documents/?search=carta")).toBeDefined();
  });

  it("mostra 20 por página, e mudar o filtro ou a busca volta à primeira", async () => {
    const many = Array.from({ length: 20 }, (_, index) =>
      storedDocument(index + 1, `Arquivo ${index + 1}`),
    );
    const { api } = start({
      [LIST]: json(200, page(many, 25)),
      "GET /api/v1/documents/?page=2": json(200, page([storedDocument(21, "Arquivo 21")], 25)),
      "GET /api/v1/documents/?category=property": json(200, page([deed])),
      "GET /api/v1/documents/?search=escr": json(200, page([deed])),
    });
    await table();
    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));
    await waitFor(async () => {
      expect(await names()).toEqual(["Arquivo 21"]);
    });

    await userEvent.selectOptions(screen.getByLabelText("Categoria"), "property");
    await waitFor(async () => {
      expect(await names()).toEqual(["Escritura"]);
    });
    await userEvent.selectOptions(screen.getByLabelText("Categoria"), "");
    await userEvent.click(await screen.findByRole("button", { name: "Próxima página" }));
    await waitFor(async () => {
      expect(await names()).toEqual(["Arquivo 21"]);
    });
    await userEvent.type(screen.getByRole("searchbox"), "escr{Enter}");

    await waitFor(async () => {
      expect(await names()).toEqual(["Escritura"]);
    });
    expect(api.last("GET", "/api/v1/documents/?search=escr")).toBeDefined();
  });

  it("sem documento algum: ilustração, convite e botão", async () => {
    const { container } = start({}, []);

    expect(await screen.findByRole("heading", { name: "Nenhum documento ainda" })).toBeDefined();
    expect(container.querySelector('main svg[viewBox="0 0 160 120"]')).not.toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByRole("searchbox")).toBeNull();
    await userEvent.click(await newButton());
    expect(await form()).toBeDefined();
  });

  it("se a lista falhar, permite tentar de novo", async () => {
    const { api } = start({ [LIST]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(LIST, json(200, page([deed])));
    await userEvent.click(retry);

    expect(await names()).toEqual(["Escritura"]);
  });
});

describe("enviar um documento", () => {
  it("manda multipart com nome, categoria, descrição e arquivo, sem Content-Type", async () => {
    const created = storedDocument(3, "Contrato novo");
    const { api } = start({ [CREATE]: json(201, created) });
    await table();

    await userEvent.click(await newButton());
    expect(document.activeElement).toBe(await field(/^Nome/));
    await userEvent.type(await field(/^Nome/), "Contrato novo");
    await userEvent.selectOptions(await field("Categoria"), "professional");
    await userEvent.type(await field("Descrição"), "Assinado");
    await userEvent.upload(await fileInput(), pdf());
    expect(within(await form()).getByText("contrato.pdf (2 KB)")).toBeDefined();
    api.on(LIST, json(200, page([created, deed, photo])));
    await save();

    expect(await screen.findByText("Documento enviado.")).toBeDefined();
    const call = api.last("POST", "/api/v1/documents/");
    expect(call?.body).toBeInstanceOf(FormData);
    const body = sent(call?.body);
    expect(body).toMatchObject({
      name: "Contrato novo",
      category: "professional",
      description: "Assinado",
    });
    expect((body.file as File).name).toBe("contrato.pdf");
    expect(call?.headers.get("Content-Type")).toBeNull();
    expect(call?.headers.get("X-CSRFToken")).toBe("abc123");
    expect(screen.queryByRole("form", { name: /documento$/i })).toBeNull();
    await waitFor(async () => {
      expect(await names()).toContain("Contrato novo");
    });
    expect(document.activeElement).toBe(await newButton());
  });

  it.each([
    ["um SVG", new File(["<svg/>"], "logo.svg", { type: "image/svg+xml" }), /Tipo de arquivo/],
    ["um PDF de 11 MB", pdf("grande.pdf", 11 * MB), /no máximo 10 MB/],
  ])("recusa %s antes de chamar a API (CA-11.1)", async (_label, chosen, message) => {
    const { api } = start();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Nome/), "Ruim");

    await forceChoose(chosen);
    expect(within(await form()).getByText(message)).toBeDefined();
    await save();

    expect(posted(api)).toHaveLength(0);
    expect(document.activeElement).toBe(await fileInput());
    expect(await form()).toBeDefined();
  });

  it("os erros da API aparecem nos campos, com o foco no primeiro", async () => {
    start({
      [CREATE]: refusal(400, "validation_error", "Verifique os campos informados.", {
        name: ["Este campo não pode ser em branco."],
        file: ["Nenhum arquivo foi submetido."],
      }),
    });
    await userEvent.click(await newButton());

    await save();

    expect(await screen.findByText("Este campo não pode ser em branco.")).toBeDefined();
    expect(screen.getByText("Nenhum arquivo foi submetido.")).toBeDefined();
    const name = await field(/^Nome/);
    expect(name.getAttribute("aria-invalid")).toBe("true");
    expect((await fileInput()).getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(name);
  });

  it("escolher outro arquivo apaga o erro da API sobre o anterior", async () => {
    start({
      [CREATE]: refusal(400, "validation_error", "Verifique os campos informados.", {
        file: ["O conteúdo do arquivo não é um PDF válido."],
      }),
    });
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Nome/), "x");
    await userEvent.upload(await fileInput(), pdf());
    await save();
    expect(await screen.findByText("O conteúdo do arquivo não é um PDF válido.")).toBeDefined();

    await userEvent.upload(await fileInput(), pdf("outro.pdf"));

    await waitFor(() => {
      expect(screen.queryByText("O conteúdo do arquivo não é um PDF válido.")).toBeNull();
    });
  });

  it("se as opções falharem, pede para tentar de novo em vez de mostrar seletores vazios", async () => {
    const { api } = start({ [OPTIONS]: refusal(500, "server_error", "Erro interno.") });
    await table();
    await userEvent.click(await newButton());

    expect(
      await screen.findByText("Não foi possível carregar as categorias de documento."),
    ).toBeDefined();
    expect(screen.queryByRole("form", { name: /documento$/i })).toBeNull();
    api.on(OPTIONS, json(200, { categories: [{ value: "other", label: "Outros" }] }));
    await userEvent.click(screen.getByRole("button", { name: "Tentar de novo" }));

    expect(await form()).toBeDefined();
  });

  it("fechar a guia com o formulário alterado pede confirmação (RF18.6)", async () => {
    start();
    await userEvent.click(await newButton());
    await userEvent.upload(await fileInput(), pdf());

    screen.getByRole("tab", { name: "Documentos" }).focus();
    await userEvent.keyboard("{Delete}");

    expect(await screen.findByRole("dialog", { name: "Fechar a guia?" })).toBeDefined();
  });
});

describe("editar um documento", () => {
  const edit = async (name = "Escritura") =>
    userEvent.click(within(await row(name)).getByRole("button", { name: `Editar ${name}` }));

  it("começa com os valores atuais e mostra o arquivo guardado", async () => {
    start();
    await table();

    await edit();

    expect(await screen.findByRole("heading", { name: "Editar documento" })).toBeDefined();
    expect((await field<HTMLInputElement>(/^Nome/)).value).toBe("Escritura");
    expect((await field<HTMLSelectElement>("Categoria")).value).toBe("property");
    expect((await field<HTMLTextAreaElement>("Descrição")).value).toBe("Registro no cartório");
    expect(within(await form()).getByText("Arquivo atual: Escritura.pdf (1,5 MB)")).toBeDefined();
    expect((await fileInput()).required).toBe(false);
  });

  it("mudar só o nome envia só o nome, em JSON", async () => {
    const { api } = start({
      "PATCH /api/v1/documents/1/": json(200, { ...deed, name: "Escritura nova" }),
    });
    await table();
    await edit();
    await userEvent.type(await field(/^Nome/), " nova");

    await save();

    expect(await screen.findByText("Documento salvo.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/documents/1/")?.body).toEqual({ name: "Escritura nova" });
  });

  it("substituir o arquivo envia multipart com o arquivo e o que mudou", async () => {
    const { api } = start({ "PATCH /api/v1/documents/1/": json(200, deed) });
    await table();
    await edit();
    await userEvent.selectOptions(await field("Categoria"), "financial");
    await userEvent.upload(await fileInput(), pdf("novo.pdf"));

    await save();

    expect(await screen.findByText("Documento salvo.")).toBeDefined();
    const body = api.last("PATCH", "/api/v1/documents/1/")?.body;
    expect(body).toBeInstanceOf(FormData);
    const entries = sent(body);
    expect(Object.keys(entries).sort()).toEqual(["category", "file"]);
    expect((entries.file as File).name).toBe("novo.pdf");
  });

  it("um arquivo recusado não deixa salvar como se tivesse sido trocado", async () => {
    const { api } = start();
    await table();
    await edit();
    await userEvent.type(await field(/^Nome/), " nova");
    await forceChoose(new File(["x"], "a.svg"));

    await save();

    expect(api.calls.some((call) => call.method === "PATCH")).toBe(false);
    await userEvent.click(within(await form()).getByRole("button", { name: "Descartar" }));
    api.on("PATCH /api/v1/documents/1/", json(200, deed));
    await save();
    await waitFor(() => {
      expect(api.last("PATCH", "/api/v1/documents/1/")?.body).toEqual({ name: "Escritura nova" });
    });
  });

  it("salvar sem mudar nada só fecha o formulário", async () => {
    const { api } = start();
    await table();
    await edit();

    await save();

    expect(screen.queryByRole("form", { name: /documento$/i })).toBeNull();
    expect(api.calls.some((call) => call.method === "PATCH")).toBe(false);
  });
});

describe("excluir um documento", () => {
  const remove = async () =>
    userEvent.click(
      within(await row("Escritura")).getByRole("button", { name: "Excluir Escritura" }),
    );

  it("pede confirmação dizendo que o arquivo será apagado, e cancelar mantém", async () => {
    const { api } = start();

    await remove();
    const dialog = await screen.findByRole("dialog", { name: "Excluir documento?" });
    expect(within(dialog).getByText(/“Escritura” e o arquivo serão apagados/)).toBeDefined();
    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(api.calls.some((call) => call.method === "DELETE")).toBe(false);
  });

  it("confirmando, exclui, avisa, fecha a edição e leva o foco a um lugar estável", async () => {
    const { api } = start({ "DELETE /api/v1/documents/1/": noContent });
    await userEvent.click(
      within(await row("Escritura")).getByRole("button", { name: "Editar Escritura" }),
    );

    await remove();
    api.on(LIST, json(200, page([photo])));
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    expect(await screen.findByText("Documento excluído.")).toBeDefined();
    await waitFor(async () => {
      expect(await names()).toEqual(["Carteira"]);
    });
    expect(screen.queryByRole("form", { name: /documento$/i })).toBeNull();
    expect(document.activeElement).toBe(await newButton());
  });

  it("o erro aparece no diálogo", async () => {
    start({ "DELETE /api/v1/documents/1/": refusal(500, "server_error", "Erro interno.") });

    await remove();
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Excluir" }));

    expect(await within(dialog).findByText("Erro interno.")).toBeDefined();
  });
});

describe("Início", () => {
  const card = (summary: string) => ({
    key: "documents",
    label: "Documentos",
    icon: "folder",
    path: "/documentos",
    count: Number.parseInt(summary, 10),
    summary,
  });

  it("enviar um documento noutra guia atualiza o cartão, sem recarregar", async () => {
    const api = fakeApi({
      [SESSION]: json(200, signedIn),
      [SECTIONS]: json(200, sectionList(["documents"])),
      "GET /api/v1/dashboard/": json(200, { cards: [card("0 documentos")] }),
      [CREATE]: json(201, storedDocument(1, "Nova")),
    });
    renderAt("/");
    const link = await screen.findByRole("link", { name: /^Documentos 0 documentos/ });
    expect(link.getAttribute("href")).toBe("/documentos");
    const nav = screen.getByRole("navigation", { name: "Principal", hidden: true });
    fireEvent.click(within(nav).getByRole("link", { name: "Documentos", hidden: true }), {
      ctrlKey: true,
    });
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Nome/), "Nova");
    await userEvent.upload(await fileInput(), pdf());
    api.on("GET /api/v1/dashboard/", json(200, { cards: [card("1 documento")] }));
    await save();
    await screen.findByText("Documento enviado.");

    await userEvent.click(screen.getByRole("tab", { name: "Início" }));

    expect(await screen.findByText("1 documento")).toBeDefined();
  });
});
