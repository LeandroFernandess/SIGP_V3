/*
 * Tela Lista de tarefas (RF07): lista, filtros e contadores, formulário,
 * conclusão, exclusão e paginação. CA-07.2 e CA-SEC.2 na tela.
 */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, renderHook, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it } from "vitest";

import { useSaveSections } from "../features/sections/catalog";
import { useReturnFocus } from "../features/sections/sectionData";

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
  todo,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const LIST = "GET /api/v1/todos/";
const COUNTERS = "GET /api/v1/todos/counters/";
const CREATE = "POST /api/v1/todos/";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const cnh = todo(1, "Renovar a CNH", {
  description: "Levar o documento antigo",
  category: "personal",
  category_label: "Pessoal",
  priority: "high",
  priority_label: "Alta",
});
const report = todo(2, "Entregar relatório", { category: "work", category_label: "Trabalho" });
const done = todo(3, "Pagar a conta", {
  is_completed: true,
  completed_at: "2026-12-23T12:00:00-03:00",
});

function start(routes: Parameters<typeof fakeApi>[0] = {}, rows = [cnh, report, done]) {
  const pending = rows.filter((row) => !row.is_completed).length;
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["todos"])),
    [LIST]: json(200, page(rows)),
    [COUNTERS]: json(200, { total: rows.length, pending, completed: rows.length - pending }),
    ...routes,
  });
  const view = renderAt("/tarefas");
  return { api, ...view };
}

/** A tabela (≥ 768 px); os cartões repetem o conteúdo no jsdom. */
const table = () => screen.findByRole("table", { name: "Tarefas" });
const row = async (title: string) =>
  within(await table()).getByRole("row", { name: new RegExp(title) });
const checkbox = async (title: string) =>
  within(await row(title)).getByRole<HTMLInputElement>("checkbox", { name: title });
const titles = async () =>
  within(await table())
    .getAllByRole("checkbox")
    .map((box) => box.closest("label")?.textContent);

const newButton = () => screen.findByRole("button", { name: "Nova tarefa" });
const form = () => screen.findByRole("form", { name: /tarefa$/ });
const field = async (label: RegExp | string) => within(await form()).getByLabelText(label);
const save = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Salvar" }));

describe("Lista de tarefas", () => {
  it("mostra o título, as tarefas com categoria, prioridade e data de conclusão", async () => {
    start();

    expect(await heading("Lista de tarefas")).toBeDefined();
    expect(await titles()).toEqual(["Renovar a CNH", "Entregar relatório", "Pagar a conta"]);
    const first = await row("Renovar a CNH");
    expect(within(first).getByText("Pessoal")).toBeDefined();
    expect(within(first).getByText("Alta")).toBeDefined();
    expect(within(first).getByText("Levar o documento antigo")).toBeDefined();
    expect((await checkbox("Pagar a conta")).checked).toBe(true);
    expect(within(await row("Pagar a conta")).getByText("Concluída em 23/12/2026")).toBeDefined();
    expect(document.title).toBe("Lista de tarefas — SIGP");
  });

  it("mostra os contadores nos filtros de status, com Todas marcada", async () => {
    start();

    const group = await screen.findByRole("group", { name: "Status" });
    expect(await within(group).findByRole("button", { name: "Todas 3" })).toBeDefined();
    const all = within(group).getByRole("button", { name: "Todas 3" });
    expect(all.getAttribute("aria-pressed")).toBe("true");
    expect(within(group).getByRole("button", { name: "Pendentes 2" })).toBeDefined();
    expect(within(group).getByRole("button", { name: "Concluídas 1" })).toBeDefined();
  });

  it("filtra por status e prioridade juntos (CA-07.2)", async () => {
    const { api } = start({
      "GET /api/v1/todos/?status=pending": json(200, page([cnh, report])),
      "GET /api/v1/todos/?status=pending&priority=high": json(200, page([cnh])),
    });
    await table();

    await userEvent.click(await screen.findByRole("button", { name: "Pendentes 2" }));
    await userEvent.selectOptions(screen.getByLabelText("Prioridade"), "high");

    await waitFor(async () => {
      expect(await titles()).toEqual(["Renovar a CNH"]);
    });
    expect(api.last("GET", "/api/v1/todos/?status=pending&priority=high")).toBeDefined();
    expect(screen.getByRole("button", { name: "Pendentes 2" }).getAttribute("aria-pressed")).toBe(
      "true",
    );
  });

  it("filtra por categoria com os rótulos da API", async () => {
    start({ "GET /api/v1/todos/?category=work": json(200, page([report])) });
    await table();

    await userEvent.selectOptions(screen.getByLabelText("Categoria"), "Trabalho");

    await waitFor(async () => {
      expect(await titles()).toEqual(["Entregar relatório"]);
    });
  });

  it("sem resultado para o filtro, não diz que não há tarefas", async () => {
    start({ "GET /api/v1/todos/?priority=low": json(200, page([])) });
    await table();

    await userEvent.selectOptions(screen.getByLabelText("Prioridade"), "low");

    expect(await screen.findByText("Nenhuma tarefa com esses filtros.")).toBeDefined();
    expect(screen.queryByRole("heading", { name: "Nenhuma tarefa ainda" })).toBeNull();
    expect(screen.getByRole("button", { name: "Todas 3" })).toBeDefined();
  });

  it("sem tarefa alguma: ilustração, convite e botão", async () => {
    const { container } = start({}, []);

    expect(await screen.findByRole("heading", { name: "Nenhuma tarefa ainda" })).toBeDefined();
    expect(container.querySelector('main svg[viewBox="0 0 160 120"]')).not.toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
    await userEvent.click(await newButton());
    expect(await form()).toBeDefined();
  });

  it("se a lista falhar, permite tentar de novo", async () => {
    const { api } = start({ [LIST]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(LIST, json(200, page([cnh])));
    await userEvent.click(retry);

    expect(await titles()).toEqual(["Renovar a CNH"]);
  });
});

describe("criar e editar", () => {
  it("cria com categoria e prioridade, avisa e atualiza lista e contadores", async () => {
    const { api } = start({ [CREATE]: json(201, todo(4, "Comprar ração")) });
    await table();
    const countersBefore = api.calls.filter((call) => call.path.endsWith("counters/")).length;

    await userEvent.click(await newButton());
    expect(document.activeElement).toBe(await field(/^Título/));
    await userEvent.type(await field(/^Título/), "Comprar ração");
    await userEvent.type(await field("Descrição"), "Saco de 10 kg");
    await userEvent.selectOptions(await field("Categoria"), "personal");
    await userEvent.selectOptions(await field("Prioridade"), "high");
    api.on(LIST, json(200, page([todo(4, "Comprar ração"), cnh, report, done])));
    await save();

    expect(await screen.findByText("Tarefa criada.")).toBeDefined();
    expect(api.last("POST", "/api/v1/todos/")?.body).toEqual({
      title: "Comprar ração",
      description: "Saco de 10 kg",
      category: "personal",
      priority: "high",
    });
    expect(api.last("POST", "/api/v1/todos/")?.headers.get("X-CSRFToken")).toBe("abc123");
    expect(screen.queryByRole("form", { name: /tarefa$/ })).toBeNull();
    await waitFor(async () => {
      expect(await titles()).toContain("Comprar ração");
    });
    expect(api.calls.filter((call) => call.path.endsWith("counters/")).length).toBeGreaterThan(
      countersBefore,
    );
    expect(document.activeElement).toBe(await newButton());
  });

  it("começa com categoria Outros e prioridade Média", async () => {
    start();
    await userEvent.click(await newButton());

    expect(((await field("Categoria")) as HTMLSelectElement).value).toBe("other");
    expect(((await field("Prioridade")) as HTMLSelectElement).value).toBe("medium");
  });

  it("mostra o erro da API no campo e leva o foco a ele (CA-SEC.2)", async () => {
    start({
      [CREATE]: refusal(400, "validation_error", "Verifique os campos informados.", {
        title: ["Este campo não pode estar em branco."],
      }),
    });
    await userEvent.click(await newButton());

    await save();

    expect(await screen.findByText("Este campo não pode estar em branco.")).toBeDefined();
    const title = await field(/^Título/);
    expect(title.getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(title);
    expect(screen.queryByText("Verifique os campos informados.")).toBeNull();
  });

  it("mostra o erro geral quando não é de um campo", async () => {
    start({ [CREATE]: refusal(500, "server_error", "Erro interno.") });
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "x");

    await save();

    expect(await screen.findByText("Erro interno.")).toBeDefined();
    expect(((await field(/^Título/)) as HTMLInputElement).value).toBe("x");
  });

  it("edita com os valores atuais e envia só o que mudou", async () => {
    const { api } = start({
      "PATCH /api/v1/todos/1/": json(200, { ...cnh, title: "Renovar a CNH hoje" }),
    });
    await table();

    await userEvent.click(
      within(await row("Renovar a CNH")).getByRole("button", { name: "Editar Renovar a CNH" }),
    );
    expect(await screen.findByRole("heading", { name: "Editar tarefa" })).toBeDefined();
    expect(((await field(/^Título/)) as HTMLInputElement).value).toBe("Renovar a CNH");
    expect(((await field("Prioridade")) as HTMLSelectElement).value).toBe("high");
    await userEvent.type(await field(/^Título/), " hoje");
    await save();

    expect(await screen.findByText("Tarefa salva.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/todos/1/")?.body).toEqual({ title: "Renovar a CNH hoje" });
  });

  it("salvar sem mudar nada só fecha o formulário", async () => {
    const { api } = start();
    await userEvent.click(
      within(await row("Renovar a CNH")).getByRole("button", { name: "Editar Renovar a CNH" }),
    );

    await save();

    expect(screen.queryByRole("form", { name: /tarefa$/ })).toBeNull();
    expect(api.calls.some((call) => call.method === "PATCH")).toBe(false);
  });

  it("cancelar descarta e devolve o foco", async () => {
    start();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "x");

    await userEvent.click(within(await form()).getByRole("button", { name: "Cancelar" }));

    expect(screen.queryByRole("form", { name: /tarefa$/ })).toBeNull();
    expect(document.activeElement).toBe(await newButton());
  });
});

describe("concluir e reabrir", () => {
  it("marca na hora, envia a ação e atualiza os contadores", async () => {
    let answer: (response: Response) => void = () => undefined;
    const { api } = start({
      "POST /api/v1/todos/1/complete/": () =>
        new Promise<Response>((resolve) => {
          answer = resolve;
        }),
    });

    await userEvent.click(await checkbox("Renovar a CNH"));

    // Antes da resposta.
    expect((await checkbox("Renovar a CNH")).checked).toBe(true);
    // Um segundo clique enquanto a primeira ação não respondeu é ignorado.
    await userEvent.click(await checkbox("Renovar a CNH"));
    const completed = { ...cnh, is_completed: true, completed_at: done.completed_at };
    api.on(LIST, json(200, page([completed, report, done])));
    api.on(COUNTERS, json(200, { total: 3, pending: 1, completed: 2 }));
    answer(new Response(JSON.stringify(completed), { status: 200 }));

    expect(await screen.findByRole("button", { name: "Pendentes 1" })).toBeDefined();
    expect((await checkbox("Renovar a CNH")).checked).toBe(true);
    expect(api.calls.filter((call) => call.method === "POST")).toHaveLength(1);
  });

  it("reabre uma concluída", async () => {
    const { api } = start({ "POST /api/v1/todos/3/reopen/": json(200, done) });

    await userEvent.click(await checkbox("Pagar a conta"));

    await waitFor(() => {
      expect(api.last("POST", "/api/v1/todos/3/reopen/")).toBeDefined();
    });
  });

  it("se a ação falhar, volta atrás e avisa", async () => {
    const { api } = start({
      "POST /api/v1/todos/1/complete/": refusal(500, "server_error", "Erro interno."),
    });

    await userEvent.click(await checkbox("Renovar a CNH"));

    expect(await screen.findByText("Erro interno.")).toBeDefined();
    await waitFor(async () => {
      expect((await checkbox("Renovar a CNH")).checked).toBe(false);
    });
    expect(api.calls.some((call) => call.path.endsWith("/complete/"))).toBe(true);
  });

  it("seção desativada em outra aba: a recusa atualiza o catálogo", async () => {
    const { api } = start({
      "POST /api/v1/todos/1/complete/": refusal(
        403,
        "section_inactive",
        "Esta seção não está ativa na sua conta.",
      ),
    });
    await table();
    api.on(SECTIONS, json(200, sectionList([])));

    await userEvent.click(await checkbox("Renovar a CNH"));

    await waitFor(() => {
      expect(screen.queryByRole("link", { name: "Lista de tarefas", hidden: true })).toBeNull();
    });
  });
});

describe("excluir", () => {
  const remove = async () =>
    userEvent.click(
      within(await row("Renovar a CNH")).getByRole("button", { name: "Excluir Renovar a CNH" }),
    );

  it("pede confirmação e cancelar mantém", async () => {
    const { api } = start();

    await remove();
    const dialog = await screen.findByRole("dialog", { name: "Excluir tarefa?" });
    expect(within(dialog).getByText(/“Renovar a CNH” será excluída/)).toBeDefined();
    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(api.calls.some((call) => call.method === "DELETE")).toBe(false);
  });

  it("confirmando, exclui, avisa e leva o foco a um lugar estável", async () => {
    const { api } = start({ "DELETE /api/v1/todos/1/": noContent });

    await remove();
    api.on(LIST, json(200, page([report, done])));
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    expect(await screen.findByText("Tarefa excluída.")).toBeDefined();
    await waitFor(async () => {
      expect(await titles()).toEqual(["Entregar relatório", "Pagar a conta"]);
    });
    expect(document.activeElement).toBe(await newButton());
  });

  it("excluir a tarefa em edição fecha o formulário", async () => {
    start({ "DELETE /api/v1/todos/1/": noContent });
    await userEvent.click(
      within(await row("Renovar a CNH")).getByRole("button", { name: "Editar Renovar a CNH" }),
    );

    await remove();
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    await screen.findByText("Tarefa excluída.");
    expect(screen.queryByRole("form", { name: /tarefa$/ })).toBeNull();
  });

  it("o erro aparece no diálogo", async () => {
    start({ "DELETE /api/v1/todos/1/": refusal(500, "server_error", "Erro interno.") });

    await remove();
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Excluir" }));

    expect(await within(dialog).findByText("Erro interno.")).toBeDefined();
  });
});

describe("paginação", () => {
  const many = Array.from({ length: 20 }, (_, index) => todo(index + 1, `Tarefa ${index + 1}`));

  it("mostra 20 por página e vai à segunda", async () => {
    const { api } = start({
      [LIST]: json(200, page(many, 25)),
      "GET /api/v1/todos/?page=2": json(200, page([todo(21, "Tarefa 21")], 25)),
    });
    await table();

    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));

    await waitFor(async () => {
      expect(await titles()).toEqual(["Tarefa 21"]);
    });
    expect(api.last("GET", "/api/v1/todos/?page=2")).toBeDefined();
  });

  it("mudar o filtro volta à primeira página", async () => {
    const { api } = start({
      [LIST]: json(200, page(many, 25)),
      "GET /api/v1/todos/?page=2": json(200, page([todo(21, "Tarefa 21")], 25)),
      "GET /api/v1/todos/?priority=high": json(200, page([cnh])),
    });
    await table();
    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));
    await screen.findAllByText("Tarefa 21");

    await userEvent.selectOptions(screen.getByLabelText("Prioridade"), "high");

    await waitFor(async () => {
      expect(await titles()).toEqual(["Renovar a CNH"]);
    });
    expect(api.last("GET", "/api/v1/todos/?priority=high")).toBeDefined();
  });

  it("se a página some (o último item dela foi excluído), volta à anterior", async () => {
    const { api } = start({
      [LIST]: json(200, page(many, 21)),
      "GET /api/v1/todos/?page=2": json(200, page([todo(21, "Tarefa 21")], 21)),
      "DELETE /api/v1/todos/21/": noContent,
    });
    await table();
    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));
    await waitFor(async () => {
      expect(await titles()).toEqual(["Tarefa 21"]);
    });

    api.on("GET /api/v1/todos/?page=2", refusal(404, "not_found", "Página inválida."));
    api.on(LIST, json(200, page(many, 20)));
    await userEvent.click(
      within(await row("Tarefa 21")).getByRole("button", { name: "Excluir Tarefa 21" }),
    );
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    await waitFor(async () => {
      expect((await titles())[0]).toBe("Tarefa 1");
    });
    expect(screen.queryByRole("button", { name: "Tentar de novo" })).toBeNull();
  });
});

describe("formulário nas guias (RF18.6)", () => {
  const closeByKeyboard = async () => {
    screen.getByRole("tab", { name: "Lista de tarefas" }).focus();
    await userEvent.keyboard("{Delete}");
  };

  it("fechar a guia com formulário alterado pede confirmação", async () => {
    start();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "ainda não salvo");

    await closeByKeyboard();

    expect(await screen.findByRole("dialog", { name: "Fechar a guia?" })).toBeDefined();
  });

  it("com o formulário aberto e sem mudança, fecha direto", async () => {
    start();
    await userEvent.click(await newButton());

    await closeByKeyboard();

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByRole("tab", { name: "Lista de tarefas" })).toBeNull();
  });
});

describe("foco e cliques repetidos", () => {
  it("um segundo clique antes da resposta é ignorado", async () => {
    const { api } = start({
      "POST /api/v1/todos/1/complete/": () => new Promise<Response>(() => undefined),
    });

    await userEvent.click(await checkbox("Renovar a CNH"));
    await userEvent.click(await checkbox("Renovar a CNH"));

    expect((await checkbox("Renovar a CNH")).checked).toBe(true);
    expect(api.calls.filter((call) => call.method === "POST")).toHaveLength(1);
  });

  it("fica marcada no próprio clique, sem esperar o cache nem a API", async () => {
    start({ "POST /api/v1/todos/1/complete/": () => new Promise<Response>(() => undefined) });
    const box = await checkbox("Renovar a CNH");

    fireEvent.click(box);

    expect(box.checked).toBe(true);
  });

  it("se a tarefa concluída sai do filtro, o foco não se perde", async () => {
    const PENDING = "GET /api/v1/todos/?status=pending";
    const { api } = start({
      "POST /api/v1/todos/1/complete/": json(200, cnh),
      [PENDING]: json(200, page([cnh, report])),
    });
    await userEvent.click(await screen.findByRole("button", { name: /^Pendentes/ }));
    await waitFor(async () => {
      expect(await titles()).toEqual(["Renovar a CNH", "Entregar relatório"]);
    });
    api.on(PENDING, json(200, page([report])));

    await userEvent.click(await checkbox("Renovar a CNH"));

    await waitFor(async () => {
      expect(await titles()).toEqual(["Entregar relatório"]);
    });
    expect(document.activeElement).toBe(await newButton());
  });

  it("cancelar a edição devolve o foco ao botão Editar", async () => {
    start();
    const edit = within(await row("Renovar a CNH")).getByRole("button", {
      name: "Editar Renovar a CNH",
    });
    await userEvent.click(edit);

    await userEvent.click(within(await form()).getByRole("button", { name: "Cancelar" }));

    await waitFor(() => {
      expect(document.activeElement).toBe(edit);
    });
  });
});

describe("foco depois de marcar", () => {
  it("só vai ao botão principal quando o checkbox marcado sai da tela", () => {
    const main = document.body.appendChild(document.createElement("button"));
    const box = document.body.appendChild(document.createElement("input"));
    const { result, rerender } = renderHook((rows: number) => useReturnFocus(rows), {
      initialProps: 1,
    });
    result.current.fallback.current = main;
    result.current.watch(box);

    // A lista muda, mas a linha continua lá: quem não está em nada fica assim.
    rerender(2);
    expect(document.activeElement).toBe(document.body);

    box.remove();
    rerender(3);
    expect(document.activeElement).toBe(main);
    main.remove();
  });
});

describe("ao desativar a seção", () => {
  it("o que estava em memória é descartado", async () => {
    fakeApi({ "PUT /api/v1/sections/": json(200, sectionList()) });
    const queryClient = new QueryClient();
    queryClient.setQueryData(["todos", "counters"], { total: 1 });
    queryClient.setQueryData(["shopping", "counters"], { total: 1 });
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );
    const { result } = renderHook(() => useSaveSections(), { wrapper });

    result.current.mutate({ enabled: [], confirm_delete: ["todos"] });

    await waitFor(() => {
      expect(queryClient.getQueryData(["todos", "counters"])).toBeUndefined();
    });
  });
});
