/*
 * Tela Lista de desejos (RF14): soma em BRL vinda da API (CA-14.1), ordenação,
 * preço digitado em pt-BR, erros no campo, exclusão, paginação e guias.
 */
import { screen, waitFor, within } from "@testing-library/react";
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
  wish,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const LIST = "GET /api/v1/wishlist/";
const SUMMARY = "GET /api/v1/wishlist/summary/";
const CREATE = "POST /api/v1/wishlist/";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const bike = wish(1, "Bicicleta", {
  estimated_price: "1234.56",
  priority: 1,
  priority_label: "Alta",
  description: "Aro 29",
  link: "https://loja.example.com/bike",
});
const course = wish(2, "Curso", { estimated_price: null });

function start(
  routes: Parameters<typeof fakeApi>[0] = {},
  rows = [bike, course],
  summary = { total: "4500.00", count: 3, priced: 2 },
) {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["wishlist"])),
    [LIST]: json(200, page(rows)),
    [SUMMARY]: json(200, rows.length ? summary : { total: "0.00", count: 0, priced: 0 }),
    ...routes,
  });
  const view = renderAt("/desejos");
  return { api, ...view };
}

const table = () => screen.findByRole("table", { name: "Lista de desejos" });
const row = async (title: string) =>
  within(await table()).getByRole("row", { name: new RegExp(title) });
/** Os títulos na ordem das linhas, lidos do nome do botão de editar. */
const titles = async () =>
  within(await table())
    .getAllByRole("button", { name: /^Editar / })
    .map((button) => button.getAttribute("aria-label")?.slice("Editar ".length));
const sum = () => screen.findByRole("region", { name: "Soma dos preços" });

const newButton = () => screen.findByRole("button", { name: "Novo desejo" });
const form = () => screen.findByRole("form", { name: /desejo$/ });
const field = async (label: RegExp | string) => within(await form()).getByLabelText(label);
const save = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Salvar" }));

describe("Lista de desejos", () => {
  it("mostra o título h1, prioridade, preço em reais e o link", async () => {
    start();

    expect(await heading("Lista de desejos")).toBeDefined();
    expect(await titles()).toEqual(["Bicicleta", "Curso"]);
    const first = await row("Bicicleta");
    expect(within(first).getByText("Alta")).toBeDefined();
    expect(within(first).getByText("R$ 1.234,56")).toBeDefined();
    expect(within(first).getByText("Aro 29")).toBeDefined();
    const link = within(first).getByRole("link", { name: /Bicicleta.*\(abre em nova aba\)/ });
    expect(link.getAttribute("href")).toBe("https://loja.example.com/bike");
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toBe("noopener noreferrer");
    const second = await row("Curso");
    expect(within(second).getByText("Sem preço")).toBeDefined();
    expect(within(second).queryByRole("link")).toBeNull();
    expect(document.title).toBe("Lista de desejos — SIGP");
  });

  it("a soma vem da API, em reais, e diz quantos entraram (CA-14.1)", async () => {
    // A tela mostraria 1.234,56 se somasse as linhas dela: o total é o do servidor.
    start();

    const region = await sum();

    expect(await within(region).findByText("R$ 4.500,00")).toBeDefined();
    expect(within(region).getByText("2 de 3 itens com preço")).toBeDefined();
  });

  it("soma zero aparece como R$ 0,00 quando nenhum item tem preço", async () => {
    start({}, [course], { total: "0.00", count: 1, priced: 0 });

    expect(await within(await sum()).findByText("R$ 0,00")).toBeDefined();
    expect(screen.getByText("0 de 1 item com preço")).toBeDefined();
  });

  it("ordena pelo que a API oferece, com os rótulos dela", async () => {
    const { api } = start({
      "GET /api/v1/wishlist/?ordering=-price": json(200, page([course, bike])),
    });
    await table();

    const select = screen.getByLabelText<HTMLSelectElement>("Ordenar por");
    expect([...select.options].map((option) => option.textContent)).toEqual([
      "Prioridade",
      "Menor preço",
      "Maior preço",
    ]);
    expect(select.value).toBe("priority");
    await userEvent.selectOptions(select, "Maior preço");

    await waitFor(async () => {
      expect(await titles()).toEqual(["Curso", "Bicicleta"]);
    });
    expect(api.last("GET", "/api/v1/wishlist/?ordering=-price")).toBeDefined();
  });

  it("sem desejo algum: ilustração, convite, e sem soma nem ordenação", async () => {
    const { container } = start({}, []);

    expect(await screen.findByRole("heading", { name: "Nenhum desejo ainda" })).toBeDefined();
    expect(container.querySelector('main svg[viewBox="0 0 160 120"]')).not.toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByRole("region", { name: "Soma dos preços" })).toBeNull();
    expect(screen.queryByLabelText("Ordenar por")).toBeNull();
    await userEvent.click(await newButton());
    expect(await form()).toBeDefined();
  });

  it("se a lista falhar, permite tentar de novo", async () => {
    const { api } = start({ [LIST]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(LIST, json(200, page([bike])));
    await userEvent.click(retry);

    expect(await titles()).toEqual(["Bicicleta"]);
  });
});

describe("soma indisponível", () => {
  it("a falha da soma não esconde a lista, e dá para tentar de novo", async () => {
    const { api } = start({ [SUMMARY]: refusal(500, "server_error", "Erro interno.") });
    const region = await sum();
    const retry = await within(region).findByRole("button", { name: "Tentar de novo" });
    expect(await titles()).toEqual(["Bicicleta", "Curso"]);

    api.on(SUMMARY, json(200, { total: "4500.00", count: 3, priced: 2 }));
    await userEvent.click(retry);

    expect(await within(await sum()).findByText("R$ 4.500,00")).toBeDefined();
  });
});

describe("criar e editar um desejo", () => {
  it("começa sem preço e com prioridade Média, com os rótulos da API", async () => {
    start();
    await userEvent.click(await newButton());

    const priority = (await field("Prioridade")) as HTMLSelectElement;
    expect(priority.value).toBe("2");
    expect([...priority.options].map((option) => option.textContent)).toEqual([
      "Alta",
      "Média",
      "Baixa",
    ]);
    expect(((await field(/^Preço estimado/)) as HTMLInputElement).value).toBe("");
  });

  it("converte o preço digitado em pt-BR para texto decimal", async () => {
    const created = wish(3, "Fone", { estimated_price: "1234.50" });
    const { api } = start({ [CREATE]: json(201, created) });
    await table();

    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "Fone");
    await userEvent.type(await field(/^Preço estimado/), "1.234,5");
    await userEvent.selectOptions(await field("Prioridade"), "1");
    await userEvent.type(await field("Link"), "https://loja.example.com/fone");
    api.on(LIST, json(200, page([created, bike, course])));
    api.on(SUMMARY, json(200, { total: "5734.50", count: 4, priced: 3 }));
    await save();

    expect(await screen.findByText("Desejo criado.")).toBeDefined();
    expect(api.last("POST", "/api/v1/wishlist/")?.body).toEqual({
      title: "Fone",
      description: "",
      link: "https://loja.example.com/fone",
      estimated_price: "1234.50",
      priority: 1,
    });
    expect(await within(await sum()).findByText("R$ 5.734,50")).toBeDefined();
    expect(document.activeElement).toBe(await newButton());
  });

  it("preço vazio vai como sem preço", async () => {
    const { api } = start({ [CREATE]: json(201, wish(3, "Ideia")) });
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "Ideia");

    await save();

    await screen.findByText("Desejo criado.");
    expect(api.last("POST", "/api/v1/wishlist/")?.body).toMatchObject({
      estimated_price: null,
      priority: 2,
    });
  });

  it("ao sair do campo, o preço aparece formatado", async () => {
    start();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Preço estimado/), "1500");

    await userEvent.tab();

    expect(((await field(/^Preço estimado/)) as HTMLInputElement).value).toBe("1.500,00");
  });

  it("o que não é um valor fica no campo, com a mensagem, e nada é enviado", async () => {
    const { api } = start();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "x");
    await userEvent.type(await field(/^Preço estimado/), "12.50");

    await save();

    expect(await screen.findByText("Informe um valor como 1.234,56.")).toBeDefined();
    const price = await field(/^Preço estimado/);
    expect((price as HTMLInputElement).value).toBe("12.50");
    expect(price.getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(price);
    expect(api.calls.some((call) => call.method === "POST")).toBe(false);

    await userEvent.clear(price);
    expect(screen.queryByText("Informe um valor como 1.234,56.")).toBeNull();
  });

  it("o preço negativo é recusado pela API, no campo (CA-14.1)", async () => {
    const message = "Certifique-se de que este valor seja maior ou igual a 0.";
    const { api } = start({
      [CREATE]: refusal(400, "validation_error", "Verifique os campos informados.", {
        estimated_price: [message],
      }),
    });
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "x");
    await userEvent.type(await field(/^Preço estimado/), "-10");

    await save();

    expect(await screen.findByText(message)).toBeDefined();
    expect(api.last("POST", "/api/v1/wishlist/")?.body).toMatchObject({
      estimated_price: "-10.00",
    });
    const price = await field(/^Preço estimado/);
    expect(price.getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(price);
  });

  it("edita com o preço em pt-BR e envia só o que mudou", async () => {
    const { api } = start({
      "PATCH /api/v1/wishlist/1/": json(200, { ...bike, title: "Bicicleta nova" }),
    });
    await table();

    await userEvent.click(
      within(await row("Bicicleta")).getByRole("button", { name: "Editar Bicicleta" }),
    );
    expect(await screen.findByRole("heading", { name: "Editar desejo" })).toBeDefined();
    expect(((await field(/^Preço estimado/)) as HTMLInputElement).value).toBe("1.234,56");
    expect(((await field("Prioridade")) as HTMLSelectElement).value).toBe("1");
    await userEvent.type(await field(/^Título/), " nova");
    await save();

    expect(await screen.findByText("Desejo salvo.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/wishlist/1/")?.body).toEqual({ title: "Bicicleta nova" });
  });

  it("salvar sem mudar nada só fecha o formulário", async () => {
    const { api } = start();
    await userEvent.click(
      within(await row("Bicicleta")).getByRole("button", { name: "Editar Bicicleta" }),
    );

    await save();

    expect(screen.queryByRole("form", { name: /desejo$/ })).toBeNull();
    expect(api.calls.some((call) => call.method === "PATCH")).toBe(false);
  });

  it("a descrição e o link recusados pela API aparecem nos campos", async () => {
    const { api } = start({
      "PATCH /api/v1/wishlist/1/": refusal(400, "validation_error", "Verifique os campos.", {
        link: ["Informe um endereço completo, começando com http:// ou https://."],
      }),
    });
    await userEvent.click(
      within(await row("Bicicleta")).getByRole("button", { name: "Editar Bicicleta" }),
    );
    await userEvent.type(await field("Descrição"), " de estrada");
    await userEvent.clear(await field("Link"));
    await userEvent.type(await field("Link"), "ftp://loja.example.com");

    await save();

    expect(
      await screen.findByText(/começando com http/, { selector: "p[id$=-error]" }),
    ).toBeDefined();
    expect((await field("Link")).getAttribute("aria-invalid")).toBe("true");
    expect(api.last("PATCH", "/api/v1/wishlist/1/")?.body).toEqual({
      description: "Aro 29 de estrada",
      link: "ftp://loja.example.com",
    });
  });

  it("apagar o preço na edição envia nulo", async () => {
    const { api } = start({
      "PATCH /api/v1/wishlist/1/": json(200, { ...bike, estimated_price: null }),
    });
    await userEvent.click(
      within(await row("Bicicleta")).getByRole("button", { name: "Editar Bicicleta" }),
    );
    await userEvent.clear(await field(/^Preço estimado/));

    await save();

    await screen.findByText("Desejo salvo.");
    expect(api.last("PATCH", "/api/v1/wishlist/1/")?.body).toEqual({ estimated_price: null });
  });
});

describe("excluir um desejo", () => {
  const remove = async () =>
    userEvent.click(
      within(await row("Bicicleta")).getByRole("button", { name: "Excluir Bicicleta" }),
    );

  it("pede confirmação e cancelar mantém", async () => {
    const { api } = start();

    await remove();
    const dialog = await screen.findByRole("dialog", { name: "Excluir desejo?" });
    expect(within(dialog).getByText(/“Bicicleta” será excluído/)).toBeDefined();
    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(api.calls.some((call) => call.method === "DELETE")).toBe(false);
  });

  it("excluir o desejo em edição fecha o formulário", async () => {
    start({ "DELETE /api/v1/wishlist/1/": noContent });
    await userEvent.click(
      within(await row("Bicicleta")).getByRole("button", { name: "Editar Bicicleta" }),
    );

    await remove();
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    await screen.findByText("Desejo excluído.");
    expect(screen.queryByRole("form", { name: /desejo$/ })).toBeNull();
  });

  it("o erro aparece no diálogo", async () => {
    start({ "DELETE /api/v1/wishlist/1/": refusal(500, "server_error", "Erro interno.") });

    await remove();
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Excluir" }));

    expect(await within(dialog).findByText("Erro interno.")).toBeDefined();
  });

  it("confirmando, exclui, atualiza a soma e leva o foco a um lugar estável", async () => {
    const { api } = start({ "DELETE /api/v1/wishlist/1/": noContent });

    await remove();
    api.on(LIST, json(200, page([course])));
    api.on(SUMMARY, json(200, { total: "3265.44", count: 2, priced: 1 }));
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    expect(await screen.findByText("Desejo excluído.")).toBeDefined();
    expect(await screen.findByText("R$ 3.265,44")).toBeDefined();
    expect(document.activeElement).toBe(await newButton());
  });
});

describe("paginação e guias dos desejos", () => {
  const many = Array.from({ length: 20 }, (_, index) => wish(index + 1, `Desejo ${index + 1}`));

  it("mostra 20 por página e mudar a ordem volta à primeira", async () => {
    const { api } = start({
      [LIST]: json(200, page(many, 25)),
      "GET /api/v1/wishlist/?page=2": json(200, page([wish(21, "Desejo 21")], 25)),
      "GET /api/v1/wishlist/?ordering=price": json(200, page([bike])),
    });
    await table();

    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));
    await waitFor(async () => {
      expect(await titles()).toEqual(["Desejo 21"]);
    });
    await userEvent.selectOptions(screen.getByLabelText("Ordenar por"), "price");

    await waitFor(async () => {
      expect(await titles()).toEqual(["Bicicleta"]);
    });
    expect(api.last("GET", "/api/v1/wishlist/?ordering=price")).toBeDefined();
  });

  it("fechar a guia com formulário alterado pede confirmação (RF18.6)", async () => {
    start();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Preço estimado/), "5");

    screen.getByRole("tab", { name: "Lista de desejos" }).focus();
    await userEvent.keyboard("{Delete}");

    expect(await screen.findByRole("dialog", { name: "Fechar a guia?" })).toBeDefined();
  });
});
