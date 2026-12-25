/*
 * Tela Links úteis (RF12): lista, filtro por categoria, links em nova aba,
 * formulário com o erro da API no campo, exclusão, paginação e guias.
 */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  bookmark,
  fakeApi,
  heading,
  json,
  noContent,
  page,
  refusal,
  renderAt,
  sectionList,
  signedIn,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const LIST = "GET /api/v1/bookmarks/";
const CREATE = "POST /api/v1/bookmarks/";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const bank = bookmark(1, "Banco", {
  url: "https://banco.example.com/entrar",
  category: "work",
  category_label: "Trabalho",
  description: "Extrato e boletos",
});
const course = bookmark(2, "Curso", {
  url: "http://curso.example.com",
  category: "studies",
  category_label: "Estudos",
});

function start(routes: Parameters<typeof fakeApi>[0] = {}, rows = [bank, course]) {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["bookmarks"])),
    [LIST]: json(200, page(rows)),
    ...routes,
  });
  const view = renderAt("/links");
  return { api, ...view };
}

/** A tabela (≥ 768 px); os cartões repetem o conteúdo no jsdom. */
const table = () => screen.findByRole("table", { name: "Links úteis" });
const row = async (title: string) =>
  within(await table()).getByRole("row", { name: new RegExp(title) });
/** Os títulos na ordem das linhas, lidos do nome do botão de editar. */
const titles = async () =>
  within(await table())
    .getAllByRole("button", { name: /^Editar / })
    .map((button) => button.getAttribute("aria-label")?.slice("Editar ".length));

const newButton = () => screen.findByRole("button", { name: "Novo link" });
const form = () => screen.findByRole("form", { name: /link$/ });
const field = async (label: RegExp | string) => within(await form()).getByLabelText(label);
const save = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Salvar" }));

describe("Links úteis", () => {
  it("mostra o título h1, os links com endereço, categoria e descrição", async () => {
    start();

    expect(await heading("Links úteis")).toBeDefined();
    expect(await titles()).toEqual(["Banco", "Curso"]);
    const first = await row("Banco");
    expect(within(first).getByText("https://banco.example.com/entrar")).toBeDefined();
    expect(within(first).getByText("Trabalho")).toBeDefined();
    expect(within(first).getByText("Extrato e boletos")).toBeDefined();
    expect(document.title).toBe("Links úteis — SIGP");
  });

  it("cada link abre em nova aba, sem entregar a janela ao destino (RF12)", async () => {
    start();

    const links = within(await table()).getAllByRole<HTMLAnchorElement>("link");
    expect(links).toHaveLength(2);
    for (const link of links) {
      expect(link.tagName).toBe("A");
      expect(link.getAttribute("target")).toBe("_blank");
      expect(link.getAttribute("rel")).toBe("noopener noreferrer");
    }
    expect(links[0]?.getAttribute("href")).toBe("https://banco.example.com/entrar");
    expect(
      within(await table()).getByRole("link", { name: /Banco.*\(abre em nova aba\)/ }),
    ).toBeDefined();
  });

  it("filtra por categoria com os rótulos da API", async () => {
    const { api } = start({
      "GET /api/v1/bookmarks/?category=studies": json(200, page([course])),
    });
    await table();

    await userEvent.selectOptions(screen.getByLabelText("Categoria"), "Estudos");

    await waitFor(async () => {
      expect(await titles()).toEqual(["Curso"]);
    });
    expect(api.last("GET", "/api/v1/bookmarks/?category=studies")).toBeDefined();
  });

  it("categoria sem links não diz que não há link nenhum", async () => {
    start({ "GET /api/v1/bookmarks/?category=work": json(200, page([])) });
    await table();

    await userEvent.selectOptions(screen.getByLabelText("Categoria"), "work");

    expect(await screen.findByText("Nenhum link nessa categoria.")).toBeDefined();
    expect(screen.queryByRole("heading", { name: "Nenhum link ainda" })).toBeNull();
    expect(screen.getByLabelText("Categoria")).toBeDefined();
  });

  it("sem link algum: ilustração, convite e botão", async () => {
    const { container } = start({}, []);

    expect(await screen.findByRole("heading", { name: "Nenhum link ainda" })).toBeDefined();
    expect(container.querySelector('main svg[viewBox="0 0 160 120"]')).not.toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByLabelText("Categoria")).toBeNull();
    await userEvent.click(await newButton());
    expect(await form()).toBeDefined();
  });

  it("se a lista falhar, permite tentar de novo", async () => {
    const { api } = start({ [LIST]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(LIST, json(200, page([bank])));
    await userEvent.click(retry);

    expect(await titles()).toEqual(["Banco"]);
  });
});

describe("criar e editar um link", () => {
  it("cria com categoria e descrição, avisa e atualiza a lista", async () => {
    const created = bookmark(3, "Vídeo");
    const { api } = start({ [CREATE]: json(201, created) });
    await table();

    await userEvent.click(await newButton());
    expect(document.activeElement).toBe(await field(/^Título/));
    await userEvent.type(await field(/^Título/), "Vídeo");
    await userEvent.type(await field(/^Endereço/), "https://video.example.com");
    await userEvent.selectOptions(await field("Categoria"), "studies");
    await userEvent.type(await field("Descrição"), "Aula");
    api.on(LIST, json(200, page([created, bank, course])));
    await save();

    expect(await screen.findByText("Link criado.")).toBeDefined();
    expect(api.last("POST", "/api/v1/bookmarks/")?.body).toEqual({
      title: "Vídeo",
      url: "https://video.example.com",
      category: "studies",
      description: "Aula",
    });
    expect(api.last("POST", "/api/v1/bookmarks/")?.headers.get("X-CSRFToken")).toBe("abc123");
    expect(screen.queryByRole("form", { name: /link$/ })).toBeNull();
    await waitFor(async () => {
      expect(await titles()).toContain("Vídeo");
    });
    expect(document.activeElement).toBe(await newButton());
  });

  it("o endereço recusado pela API aparece no campo e recebe o foco (CA-SEC.2)", async () => {
    const message = "Informe um endereço completo, começando com http:// ou https://.";
    start({
      [CREATE]: refusal(400, "validation_error", "Verifique os campos informados.", {
        url: [message],
      }),
    });
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "Ruim");
    await userEvent.type(await field(/^Endereço/), "javascript:alert(1)");

    await save();

    expect(await screen.findByText(message)).toBeDefined();
    const url = await field(/^Endereço/);
    expect(url.getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(url);
  });

  it("edita com os valores atuais e envia só o que mudou", async () => {
    const { api } = start({
      "PATCH /api/v1/bookmarks/1/": json(200, { ...bank, title: "Banco novo" }),
    });
    await table();

    await userEvent.click(within(await row("Banco")).getByRole("button", { name: "Editar Banco" }));
    expect(await screen.findByRole("heading", { name: "Editar link" })).toBeDefined();
    expect(((await field(/^Endereço/)) as HTMLInputElement).value).toBe(
      "https://banco.example.com/entrar",
    );
    expect(((await field("Categoria")) as HTMLSelectElement).value).toBe("work");
    await userEvent.type(await field(/^Título/), " novo");
    await save();

    expect(await screen.findByText("Link salvo.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/bookmarks/1/")?.body).toEqual({ title: "Banco novo" });
  });

  it("salvar sem mudar nada só fecha o formulário", async () => {
    const { api } = start();
    await userEvent.click(within(await row("Banco")).getByRole("button", { name: "Editar Banco" }));

    await save();

    expect(screen.queryByRole("form", { name: /link$/ })).toBeNull();
    expect(api.calls.some((call) => call.method === "PATCH")).toBe(false);
  });
});

describe("excluir um link", () => {
  const remove = async () =>
    userEvent.click(within(await row("Banco")).getByRole("button", { name: "Excluir Banco" }));

  it("pede confirmação e cancelar mantém", async () => {
    const { api } = start();

    await remove();
    const dialog = await screen.findByRole("dialog", { name: "Excluir link?" });
    expect(within(dialog).getByText(/“Banco” será excluído/)).toBeDefined();
    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(api.calls.some((call) => call.method === "DELETE")).toBe(false);
  });

  it("confirmando, exclui, avisa e leva o foco a um lugar estável", async () => {
    const { api } = start({ "DELETE /api/v1/bookmarks/1/": noContent });

    await remove();
    api.on(LIST, json(200, page([course])));
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    expect(await screen.findByText("Link excluído.")).toBeDefined();
    await waitFor(async () => {
      expect(await titles()).toEqual(["Curso"]);
    });
    expect(document.activeElement).toBe(await newButton());
  });

  it("excluir o link em edição fecha o formulário", async () => {
    start({ "DELETE /api/v1/bookmarks/1/": noContent });
    await userEvent.click(within(await row("Banco")).getByRole("button", { name: "Editar Banco" }));

    await remove();
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    await screen.findByText("Link excluído.");
    expect(screen.queryByRole("form", { name: /link$/ })).toBeNull();
  });

  it("o erro aparece no diálogo", async () => {
    start({ "DELETE /api/v1/bookmarks/1/": refusal(500, "server_error", "Erro interno.") });

    await remove();
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Excluir" }));

    expect(await within(dialog).findByText("Erro interno.")).toBeDefined();
  });
});

describe("paginação e guias dos links", () => {
  const many = Array.from({ length: 20 }, (_, index) => bookmark(index + 1, `Link ${index + 1}`));

  it("mostra 20 por página, vai à segunda e o filtro volta à primeira", async () => {
    const { api } = start({
      [LIST]: json(200, page(many, 25)),
      "GET /api/v1/bookmarks/?page=2": json(200, page([bookmark(21, "Link 21")], 25)),
      "GET /api/v1/bookmarks/?category=work": json(200, page([bank])),
    });
    await table();

    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));
    await waitFor(async () => {
      expect(await titles()).toEqual(["Link 21"]);
    });
    await userEvent.selectOptions(screen.getByLabelText("Categoria"), "work");

    await waitFor(async () => {
      expect(await titles()).toEqual(["Banco"]);
    });
    expect(api.last("GET", "/api/v1/bookmarks/?category=work")).toBeDefined();
  });

  it("fechar a guia com formulário alterado pede confirmação (RF18.6)", async () => {
    start();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "ainda não salvo");

    screen.getByRole("tab", { name: "Links úteis" }).focus();
    await userEvent.keyboard("{Delete}");

    expect(await screen.findByRole("dialog", { name: "Fechar a guia?" })).toBeDefined();
  });
});
