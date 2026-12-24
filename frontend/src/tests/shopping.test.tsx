/*
 * Tela Compras (RF08): agrupamento, contadores, formulário, comprado, limpar
 * comprados e exclusão. CA-SEC.2 na tela.
 */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  fakeApi,
  heading,
  item,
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
const LIST = "GET /api/v1/shopping/";
const COUNTERS = "GET /api/v1/shopping/counters/";
const CREATE = "POST /api/v1/shopping/";
const CLEAR = "POST /api/v1/shopping/clear-purchased/";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const rice = item(1, "Arroz", { quantity: 2 });
const beans = item(2, "Feijão", { is_purchased: true });
const juice = item(3, "Suco", { category: "drinks", category_label: "Bebidas" });

function start(routes: Parameters<typeof fakeApi>[0] = {}, rows = [rice, beans, juice]) {
  const purchased = rows.filter((row) => row.is_purchased).length;
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["shopping"])),
    [LIST]: json(200, page(rows)),
    [COUNTERS]: json(200, { total: rows.length, pending: rows.length - purchased, purchased }),
    ...routes,
  });
  const view = renderAt("/compras");
  return { api, ...view };
}

/** A tabela de uma categoria (≥ 768 px); os cartões repetem o conteúdo no jsdom. */
const table = (category: string) => screen.findByRole("table", { name: category });
const row = async (category: string, name: string) =>
  within(await table(category)).getByRole("row", { name: new RegExp(name) });
const checkbox = async (category: string, name: string) =>
  within(await row(category, name)).getByRole<HTMLInputElement>("checkbox", { name });
const names = async (category: string) =>
  within(await table(category))
    .getAllByRole("checkbox")
    .map((box) => box.closest("label")?.textContent);

const newButton = () => screen.findByRole("button", { name: "Novo item" });
const form = () => screen.findByRole("form", { name: /item$/ });
const field = async (label: RegExp | string) => within(await form()).getByLabelText(label);
const save = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Salvar" }));
const clearButton = () => screen.findByRole("button", { name: "Limpar comprados" });
const counter = (label: string) =>
  within(screen.getByRole("group", { name: "Contadores" }))
    .getByText(label)
    .closest("div");

describe("Compras", () => {
  it("agrupa por categoria, na ordem da API, com quantidade", async () => {
    start();

    expect(await heading("Compras")).toBeDefined();
    expect(await names("Alimentos")).toEqual(["Arroz", "Feijão"]);
    expect(await names("Bebidas")).toEqual(["Suco"]);
    expect(screen.getAllByRole("heading", { level: 2 }).map((title) => title.textContent)).toEqual([
      "Alimentos",
      "Bebidas",
    ]);
    expect(within(await row("Alimentos", "Arroz")).getByText("2")).toBeDefined();
    expect((await checkbox("Alimentos", "Feijão")).checked).toBe(true);
    expect(document.title).toBe("Compras — SIGP");
  });

  it("mostra total, a comprar e comprados", async () => {
    start();
    await table("Alimentos");

    await waitFor(() => {
      expect(counter("Total")?.textContent).toBe("Total3");
    });
    expect(counter("A comprar")?.textContent).toBe("A comprar2");
    expect(counter("Comprados")?.textContent).toBe("Comprados1");
  });

  it("sem item algum: ilustração, convite e nada a limpar", async () => {
    const { container } = start({}, []);

    expect(await screen.findByRole("heading", { name: "Nada para comprar" })).toBeDefined();
    expect(container.querySelector('main svg[viewBox="0 0 160 120"]')).not.toBeNull();
    expect((await clearButton()).hasAttribute("disabled")).toBe(true);
    await userEvent.click(await newButton());
    expect(await form()).toBeDefined();
  });

  it("se a lista falhar, permite tentar de novo", async () => {
    const { api } = start({ [LIST]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(LIST, json(200, page([rice])));
    await userEvent.click(retry);

    expect(await names("Alimentos")).toEqual(["Arroz"]);
  });

  it("cria com quantidade e categoria", async () => {
    const { api } = start({ [CREATE]: json(201, item(4, "Leite")) });
    await table("Alimentos");

    await userEvent.click(await newButton());
    expect(document.activeElement).toBe(await field(/^Item/));
    expect(((await field(/^Quantidade/)) as HTMLInputElement).value).toBe("1");
    await userEvent.type(await field(/^Item/), "Leite");
    await userEvent.clear(await field(/^Quantidade/));
    await userEvent.type(await field(/^Quantidade/), "3");
    await userEvent.selectOptions(await field("Categoria"), "drinks");
    await save();

    expect(await screen.findByText("Item adicionado.")).toBeDefined();
    expect(api.last("POST", "/api/v1/shopping/")?.body).toEqual({
      name: "Leite",
      quantity: 3,
      category: "drinks",
    });
    expect(screen.queryByRole("form", { name: /item$/ })).toBeNull();
    expect(document.activeElement).toBe(await newButton());
  });

  it("mostra o erro da quantidade no campo (CA-SEC.2)", async () => {
    const { api } = start({
      [CREATE]: refusal(400, "validation_error", "Verifique os campos informados.", {
        quantity: ["Certifique-se de que este valor seja maior ou igual a 1."],
      }),
    });
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Item/), "Leite");
    await userEvent.clear(await field(/^Quantidade/));
    await userEvent.type(await field(/^Quantidade/), "0");

    await save();

    expect(await screen.findByText(/maior ou igual a 1/)).toBeDefined();
    const quantity = await field(/^Quantidade/);
    expect(quantity.getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(quantity);
    expect((api.last("POST", "/api/v1/shopping/")?.body as { quantity: number }).quantity).toBe(0);
  });

  it("edita e envia só o que mudou", async () => {
    const { api } = start({ "PATCH /api/v1/shopping/1/": json(200, { ...rice, quantity: 5 }) });

    await userEvent.click(
      within(await row("Alimentos", "Arroz")).getByRole("button", { name: "Editar Arroz" }),
    );
    expect(await screen.findByRole("heading", { name: "Editar item" })).toBeDefined();
    expect(((await field(/^Quantidade/)) as HTMLInputElement).value).toBe("2");
    await userEvent.clear(await field(/^Quantidade/));
    await userEvent.type(await field(/^Quantidade/), "5");
    await save();

    expect(await screen.findByText("Item salvo.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/shopping/1/")?.body).toEqual({ quantity: 5 });
  });

  it("exclui depois da confirmação", async () => {
    const { api } = start({ "DELETE /api/v1/shopping/1/": noContent });

    await userEvent.click(
      within(await row("Alimentos", "Arroz")).getByRole("button", { name: "Excluir Arroz" }),
    );
    const dialog = await screen.findByRole("dialog", { name: "Excluir item?" });
    expect(api.calls.some((call) => call.method === "DELETE")).toBe(false);
    api.on(LIST, json(200, page([beans, juice])));
    await userEvent.click(within(dialog).getByRole("button", { name: "Excluir" }));

    expect(await screen.findByText("Item excluído.")).toBeDefined();
    await waitFor(async () => {
      expect(await names("Alimentos")).toEqual(["Feijão"]);
    });
  });

  it("marca e desmarca como comprado na hora", async () => {
    const { api } = start({
      "POST /api/v1/shopping/1/purchase/": json(200, { ...rice, is_purchased: true }),
      "POST /api/v1/shopping/2/unpurchase/": json(200, { ...beans, is_purchased: false }),
    });
    api.on(LIST, json(200, page([rice, beans, juice])));

    await userEvent.click(await checkbox("Alimentos", "Arroz"));
    await userEvent.click(await checkbox("Alimentos", "Feijão"));

    await waitFor(() => {
      expect(api.last("POST", "/api/v1/shopping/2/unpurchase/")).toBeDefined();
    });
    expect(api.last("POST", "/api/v1/shopping/1/purchase/")).toBeDefined();
  });

  it("se marcar falhar, volta atrás e avisa", async () => {
    start({
      "POST /api/v1/shopping/1/purchase/": refusal(500, "server_error", "Erro interno."),
    });

    await userEvent.click(await checkbox("Alimentos", "Arroz"));

    expect(await screen.findByText("Erro interno.")).toBeDefined();
    await waitFor(async () => {
      expect((await checkbox("Alimentos", "Arroz")).checked).toBe(false);
    });
  });
});

describe("limpar comprados (CA-08.2)", () => {
  it("diz quantos saem, confirma e avisa", async () => {
    const { api } = start({ [CLEAR]: json(200, { removed: 1 }) });
    await table("Alimentos");

    await userEvent.click(await clearButton());
    const dialog = await screen.findByRole("dialog", { name: "Limpar comprados?" });
    expect(within(dialog).getByText(/1 item comprado será removido/)).toBeDefined();
    expect(api.calls.some((call) => call.path.includes("clear-purchased"))).toBe(false);
    api.on(LIST, json(200, page([rice, juice])));
    api.on(COUNTERS, json(200, { total: 2, pending: 2, purchased: 0 }));
    await userEvent.click(within(dialog).getByRole("button", { name: "Limpar comprados" }));

    expect(await screen.findByText("1 item comprado removido.")).toBeDefined();
    await waitFor(async () => {
      expect(await names("Alimentos")).toEqual(["Arroz"]);
    });
    await waitFor(async () => {
      expect((await clearButton()).hasAttribute("disabled")).toBe(true);
    });
  });

  it("fala no plural com mais de um", async () => {
    start({ [CLEAR]: json(200, { removed: 2 }) }, [beans, { ...juice, is_purchased: true }]);
    await table("Alimentos");

    await userEvent.click(await clearButton());
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText(/2 itens comprados serão removidos/)).toBeDefined();
    await userEvent.click(within(dialog).getByRole("button", { name: "Limpar comprados" }));

    expect(await screen.findByText("2 itens comprados removidos.")).toBeDefined();
  });

  it("o erro aparece no diálogo", async () => {
    start({ [CLEAR]: refusal(500, "server_error", "Erro interno.") });
    await table("Alimentos");
    await userEvent.click(await clearButton());
    const dialog = await screen.findByRole("dialog");

    await userEvent.click(within(dialog).getByRole("button", { name: "Limpar comprados" }));

    expect(await within(dialog).findByText("Erro interno.")).toBeDefined();
  });
});

describe("formulário de item", () => {
  const openEdit = async (name: string) => {
    await userEvent.click(
      within(await row("Alimentos", name)).getByRole("button", { name: `Editar ${name}` }),
    );
  };

  it("mudando nome e categoria, não envia a quantidade", async () => {
    const { api } = start({ "PATCH /api/v1/shopping/1/": json(200, rice) });
    await openEdit("Arroz");
    await userEvent.type(await field("Item *"), " integral");
    await userEvent.selectOptions(await field("Categoria"), "drinks");

    await save();

    expect(await screen.findByText("Item salvo.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/shopping/1/")?.body).toEqual({
      name: "Arroz integral",
      category: "drinks",
    });
  });

  it("salvar sem mudar nada só fecha", async () => {
    const { api } = start();
    await openEdit("Arroz");

    await save();

    await waitFor(() => {
      expect(screen.queryByRole("form", { name: /item$/ })).toBeNull();
    });
    expect(api.calls.some((call) => call.method === "PATCH")).toBe(false);
  });

  it("excluir o item em edição fecha o formulário", async () => {
    start({ "DELETE /api/v1/shopping/1/": noContent });
    await openEdit("Arroz");
    await userEvent.click(
      within(await row("Alimentos", "Arroz")).getByRole("button", { name: "Excluir Arroz" }),
    );

    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    expect(await screen.findByText("Item excluído.")).toBeDefined();
    expect(screen.queryByRole("form", { name: /item$/ })).toBeNull();
  });

  it("limpar comprados fecha a edição de um item comprado", async () => {
    start({ [CLEAR]: json(200, { removed: 1 }) });
    await openEdit("Feijão");
    await userEvent.click(await clearButton());

    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Limpar comprados" }),
    );

    expect(await screen.findByText("1 item comprado removido.")).toBeDefined();
    expect(screen.queryByRole("form", { name: /item$/ })).toBeNull();
  });
});
