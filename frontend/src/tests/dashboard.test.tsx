/* Cartões do Início (RF06): CA-06.1 e a atualização depois de uma gravação. */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  address,
  bookmark,
  fakeApi,
  heading,
  json,
  page,
  refusal,
  renderAt,
  sectionList,
  signedIn,
  todo,
  wish,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const DASHBOARD = "GET /api/v1/dashboard/";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const card = (key: string, label: string, icon: string, path: string, summary: string) => ({
  key,
  label,
  icon,
  path,
  count: Number.parseInt(summary, 10),
  summary,
});
const shoppingCard = card("shopping", "Compras", "cart", "/compras", "2 itens a comprar");
const todoCard = (summary = "3 pendentes") =>
  card("todos", "Lista de tarefas", "list-checks", "/tarefas", summary);

function start(routes: Parameters<typeof fakeApi>[0] = {}) {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["shopping", "todos"])),
    [DASHBOARD]: json(200, { cards: [shoppingCard, todoCard()] }),
    ...routes,
  });
  const view = renderAt("/");
  return { api, ...view };
}

/** Os cartões do Início (os links da sidebar ficam na navegação). */
const cards = () => screen.findByRole("list", { name: "Resumo das seções" });
const cardLink = async (name: RegExp) => within(await cards()).getByRole("link", { name });

describe("cartões do Início", () => {
  it('a tarefa mostra "3 pendentes" e o cartão leva à seção (CA-06.1)', async () => {
    start();

    const link = await cardLink(/^Lista de tarefas/);
    expect(within(link).getByText("3 pendentes")).toBeDefined();
    expect(link.getAttribute("href")).toBe("/tarefas");
    await userEvent.click(link);

    expect(await heading("Lista de tarefas")).toBeDefined();
    expect(address()).toBe("/tarefas");
  });

  it("um cartão por seção, na ordem da API, com ícone SVG", async () => {
    start();

    const links = within(await cards()).getAllByRole("link");
    expect(links.map((link) => link.querySelector("h2")?.textContent)).toEqual([
      "Compras",
      "Lista de tarefas",
    ]);
    for (const link of links) {
      expect(link.querySelector("svg[aria-hidden=true]")).not.toBeNull();
    }
    expect(within(links[0] as HTMLElement).getByText("2 itens a comprar")).toBeDefined();
    expect(screen.queryByRole("heading", { name: "Nenhuma seção ativa" })).toBeNull();
  });

  it("sem seção ativa não pede o resumo", async () => {
    const { api } = start({ [SECTIONS]: json(200, sectionList()) });

    await screen.findByRole("heading", { name: "Nenhuma seção ativa" });

    expect(api.calls.some((call) => call.path === "/api/v1/dashboard/")).toBe(false);
  });

  it("seção ativa sem cartão não vira cartão nem estado vazio", async () => {
    start({
      [SECTIONS]: json(200, sectionList(["vault"])),
      [DASHBOARD]: json(200, { cards: [] }),
    });

    await screen.findByRole("link", { name: "Senhas", hidden: true });
    await waitFor(() => {
      expect(screen.queryByText("Carregando")).toBeNull();
    });
    expect(screen.queryByRole("list", { name: "Resumo das seções" })).toBeNull();
    expect(screen.queryByRole("heading", { name: "Nenhuma seção ativa" })).toBeNull();
  });

  it("se o resumo falhar, avisa e permite tentar de novo", async () => {
    const { api } = start({ [DASHBOARD]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(DASHBOARD, json(200, { cards: [todoCard()] }));
    await userEvent.click(retry);

    expect(await cardLink(/^Lista de tarefas/)).toBeDefined();
  });

  it.each([
    ["bookmarks", "Links úteis", "link", "/links", "3 links"],
    ["wishlist", "Lista de desejos", "heart", "/desejos", "2 itens"],
    [
      "health",
      "Exames médicos e controles",
      "stethoscope",
      "/exames",
      "1 resultado fora da faixa no último exame",
    ],
    ["income", "Renda mensal", "wallet", "/renda", "salário mensal R$ 4.250,50"],
    ["reminders", "Lembretes", "bell", "/lembretes", "2 vencidos, 1 próximo"],
  ])("o cartão de %s mostra o resumo da API e leva à seção", async (...seed) => {
    const [key, label, icon, path, summary] = seed;
    start({
      [SECTIONS]: json(200, sectionList([key])),
      [DASHBOARD]: json(200, { cards: [card(key, label, icon, path, summary)] }),
    });

    const link = await cardLink(new RegExp(`^${label}`));
    expect(within(link).getByText(summary)).toBeDefined();
    expect(link.querySelector("svg[aria-hidden=true]")).not.toBeNull();
    await userEvent.click(link);

    expect(await heading(label)).toBeDefined();
    expect(address()).toBe(path);
  });

  it.each([
    {
      key: "bookmarks",
      label: "Links úteis",
      icon: "link",
      path: "/links",
      button: "Novo link",
      route: "POST /api/v1/bookmarks/",
      created: bookmark(1, "Nova"),
      toast: "Link criado.",
      before: "0 links",
      after: "1 link",
    },
    {
      key: "wishlist",
      label: "Lista de desejos",
      icon: "heart",
      path: "/desejos",
      button: "Novo desejo",
      route: "POST /api/v1/wishlist/",
      created: wish(1, "Nova"),
      toast: "Desejo criado.",
      before: "0 itens",
      after: "1 item",
    },
  ])("gravar em $label atualiza o cartão do Início, sem recarregar", async (seed) => {
    const { api } = start({
      [SECTIONS]: json(200, sectionList([seed.key])),
      [DASHBOARD]: json(200, {
        cards: [card(seed.key, seed.label, seed.icon, seed.path, seed.before)],
      }),
      [seed.route]: json(201, seed.created),
    });
    await cardLink(new RegExp(`^${seed.label}`));
    const nav = screen.getByRole("navigation", { name: "Principal", hidden: true });
    fireEvent.click(within(nav).getByRole("link", { name: seed.label, hidden: true }), {
      ctrlKey: true,
    });
    await userEvent.click(await screen.findByRole("button", { name: seed.button }));
    await userEvent.type(screen.getByLabelText(/^Título/), "Nova");
    if (seed.key === "bookmarks") {
      await userEvent.type(screen.getByLabelText(/^Endereço/), "https://example.com");
    }
    api.on(
      DASHBOARD,
      json(200, { cards: [card(seed.key, seed.label, seed.icon, seed.path, seed.after)] }),
    );

    await userEvent.click(screen.getByRole("button", { name: "Salvar" }));
    await screen.findByText(seed.toast);
    await userEvent.click(screen.getByRole("tab", { name: "Início" }));

    expect(await screen.findByText(seed.after)).toBeDefined();
  });

  it("uma gravação noutra guia atualiza o cartão, sem recarregar", async () => {
    const { api } = start({
      "POST /api/v1/todos/": json(201, todo(4, "Nova")),
      "GET /api/v1/todos/": json(200, page([])),
    });
    await cardLink(/^Lista de tarefas/);
    const link = within(
      screen.getByRole("navigation", { name: "Principal", hidden: true }),
    ).getByRole("link", { name: "Lista de tarefas", hidden: true });
    fireEvent.click(link, { ctrlKey: true });
    await userEvent.click(await screen.findByRole("button", { name: "Nova tarefa" }));
    await userEvent.type(screen.getByLabelText(/^Título/), "Nova");
    api.on(DASHBOARD, json(200, { cards: [shoppingCard, todoCard("4 pendentes")] }));

    await userEvent.click(screen.getByRole("button", { name: "Salvar" }));
    await screen.findByText("Tarefa criada.");
    await userEvent.click(screen.getByRole("tab", { name: "Início" }));

    expect(await screen.findByText("4 pendentes")).toBeDefined();
  });
});
