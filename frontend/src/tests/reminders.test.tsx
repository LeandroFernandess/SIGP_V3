/*
 * Tela Lembretes (RF15): vencimento e situação da API, "Feito hoje" (CA-15.2),
 * formulário com os rótulos da API, edição parcial, exclusão e paginação.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  REMINDER_OPTIONS,
  fakeApi,
  heading,
  json,
  noContent,
  page,
  refusal,
  reminder,
  renderAt,
  sectionList,
  signedIn,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const LIST = "GET /api/v1/reminders/";
const OPTIONS = "GET /api/v1/reminders/options/";
const CREATE = "POST /api/v1/reminders/";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const filterChange = reminder(1, "Trocar filtro", {
  category: "home",
  category_label: "Casa",
  interval_value: 6,
  interval_label: "a cada 6 meses",
  last_done_on: "2026-06-30",
  next_due_on: "2026-12-30",
  status: "upcoming",
  status_label: "Próximo",
  notes: "Filtro de carvão",
});
const vaccine = reminder(2, "Vacinar o cachorro", {
  last_done_on: "2026-01-31",
  next_due_on: "2026-02-28",
  status: "overdue",
  status_label: "Vencido",
});
const annual = reminder(3, "Declarar IR", {
  interval_value: 1,
  interval_unit: "years",
  interval_unit_label: "Anos",
  interval_label: "a cada 1 ano",
  last_done_on: "2026-04-30",
  next_due_on: "2027-04-30",
  status: "on_time",
  status_label: "Em dia",
});

function start(routes: Parameters<typeof fakeApi>[0] = {}, rows = [filterChange, vaccine, annual]) {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["reminders"])),
    [LIST]: json(200, page(rows)),
    [OPTIONS]: json(200, REMINDER_OPTIONS),
    ...routes,
  });
  const view = renderAt("/lembretes");
  return { api, ...view };
}

const table = () => screen.findByRole("table", { name: "Lembretes" });
const row = async (title: string) =>
  within(await table()).getByRole("row", { name: new RegExp(title) });
/** Os títulos na ordem das linhas, lidos do nome do botão de editar. */
const titles = async () =>
  within(await table())
    .getAllByRole("button", { name: /^Editar / })
    .map((button) => button.getAttribute("aria-label")?.slice("Editar ".length));
const newButton = () => screen.findByRole("button", { name: "Novo lembrete" });
const form = () => screen.findByRole("form", { name: /lembrete$/ });
const field = async (label: RegExp | string) => within(await form()).getByLabelText(label);
const save = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Salvar" }));

describe("Lembretes", () => {
  it("mostra título, categoria, intervalo, última vez, próximo e situação", async () => {
    start();

    expect(await heading("Lembretes")).toBeDefined();
    expect(await titles()).toEqual(["Trocar filtro", "Vacinar o cachorro", "Declarar IR"]);
    const first = await row("Trocar filtro");
    expect(within(first).getByText("Casa · a cada 6 meses")).toBeDefined();
    expect(within(first).getByText("Filtro de carvão")).toBeDefined();
    expect(within(first).getByText("30/06/2026")).toBeDefined();
    expect(within(first).getByText("30/12/2026")).toBeDefined();
    expect(within(first).getByText("Próximo")).toBeDefined();
    expect(within(await row("Vacinar o cachorro")).getByText("Vencido")).toBeDefined();
    expect(within(await row("Declarar IR")).getByText("Em dia")).toBeDefined();
    expect(document.title).toBe("Lembretes — SIGP");
  });

  it("sem lembrete algum: ilustração, convite e nenhuma tabela", async () => {
    const { container } = start({}, []);

    expect(await screen.findByRole("heading", { name: "Nenhum lembrete ainda" })).toBeDefined();
    expect(container.querySelector('main svg[viewBox="0 0 160 120"]')).not.toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByRole("button", { name: /^Feito hoje/ })).toBeNull();
    await userEvent.click(await newButton());
    expect(await form()).toBeDefined();
  });

  it("se as opções falharem, o formulário avisa e permite tentar de novo", async () => {
    const { api } = start({ [OPTIONS]: refusal(500, "server_error", "Erro interno.") });
    await table();

    await userEvent.click(await newButton());

    expect(
      await screen.findByText("Não foi possível carregar as opções de lembrete."),
    ).toBeDefined();
    expect(screen.queryByRole("form")).toBeNull();

    api.on(OPTIONS, json(200, REMINDER_OPTIONS));
    await userEvent.click(screen.getByRole("button", { name: "Tentar de novo" }));

    expect(await form()).toBeDefined();
  });

  it("se a lista falhar, permite tentar de novo", async () => {
    const { api } = start({ [LIST]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(LIST, json(200, page([filterChange])));
    await userEvent.click(retry);

    expect(await titles()).toEqual(["Trocar filtro"]);
  });
});

describe("criar e editar um lembrete", () => {
  it("começa com 1 mês, Outros e a data de hoje, com os rótulos da API", async () => {
    start();
    await userEvent.click(await newButton());

    expect(((await field("Categoria")) as HTMLSelectElement).value).toBe("other");
    expect(((await field("Unidade")) as HTMLSelectElement).value).toBe("months");
    expect(((await field(/^Intervalo/)) as HTMLInputElement).value).toBe("1");
    expect(((await field(/^Última vez/)) as HTMLInputElement).value).toMatch(/^\d{4}-\d{2}-\d{2}$/);
    expect(
      [...((await field("Categoria")) as HTMLSelectElement).options].map(
        (option) => option.textContent,
      ),
    ).toEqual(["Casa", "Documentos", "Pessoal", "Saúde", "Veículo", "Outros"]);
    expect(document.activeElement).toBe(await field(/^Título/));
  });

  it("CA-SEC.2: título vazio é recusado pela API e a mensagem fica no campo", async () => {
    const message = "Este campo é obrigatório.";
    const { api } = start({
      [CREATE]: refusal(400, "validation_error", "Verifique os campos informados.", {
        title: [message],
      }),
    });
    await userEvent.click(await newButton());

    await save();

    expect(await screen.findByText(message)).toBeDefined();
    expect(api.last("POST", "/api/v1/reminders/")).toBeDefined();
    expect((await field(/^Título/)).getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(await field(/^Título/));
  });

  it("o intervalo precisa ser inteiro de 1 a 1.000 e não é enviado quando inválido", async () => {
    const { api } = start();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "Trocar óleo");
    await userEvent.clear(await field(/^Intervalo/));
    await userEvent.type(await field(/^Intervalo/), "0");

    await save();

    expect(await screen.findByText("Informe um número inteiro de 1 a 1.000.")).toBeDefined();
    expect((await field(/^Intervalo/)).getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(await field(/^Intervalo/));
    expect(api.calls.some((call) => call.method === "POST")).toBe(false);
  });

  it("cria com os campos digitados e o intervalo como número", async () => {
    const created = reminder(4, "Trocar óleo", {
      category: "vehicle",
      category_label: "Veículo",
      interval_value: 6,
      interval_label: "a cada 6 meses",
      last_done_on: "2026-01-31",
      next_due_on: "2026-07-31",
      notes: "5W30",
      status: "overdue",
      status_label: "Vencido",
    });
    const { api } = start({ [CREATE]: json(201, created) });
    await table();
    await userEvent.click(await newButton());
    await userEvent.type(await field(/^Título/), "Trocar óleo");
    await userEvent.selectOptions(await field("Categoria"), "vehicle");
    await userEvent.clear(await field(/^Intervalo/));
    await userEvent.type(await field(/^Intervalo/), "6");
    await userEvent.selectOptions(await field("Unidade"), "months");
    fireEvent.change(await field(/^Última vez/), { target: { value: "2026-01-31" } });
    await userEvent.type(await field("Observações"), "5W30");
    api.on(LIST, json(200, page([created, filterChange, vaccine, annual])));

    await save();

    expect(await screen.findByText("Lembrete criado.")).toBeDefined();
    expect(api.last("POST", "/api/v1/reminders/")?.body).toEqual({
      title: "Trocar óleo",
      category: "vehicle",
      interval_value: 6,
      interval_unit: "months",
      last_done_on: "2026-01-31",
      notes: "5W30",
    });
    expect(await titles()).toContain("Trocar óleo");
    expect(document.activeElement).toBe(await newButton());
  });

  it("edita com os valores atuais e envia só o que mudou", async () => {
    const { api } = start({
      "PATCH /api/v1/reminders/1/": json(200, { ...filterChange, title: "Trocar filtro da caixa" }),
    });
    await table();

    await userEvent.click(
      within(await row("Trocar filtro")).getByRole("button", { name: "Editar Trocar filtro" }),
    );

    expect(await screen.findByRole("heading", { name: "Editar lembrete" })).toBeDefined();
    expect(((await field(/^Título/)) as HTMLInputElement).value).toBe("Trocar filtro");
    expect(((await field(/^Intervalo/)) as HTMLInputElement).value).toBe("6");
    expect(((await field(/^Última vez/)) as HTMLInputElement).value).toBe("2026-06-30");
    expect(((await field("Observações")) as HTMLTextAreaElement).value).toBe("Filtro de carvão");
    await userEvent.clear(await field(/^Título/));
    await userEvent.type(await field(/^Título/), "Trocar filtro da caixa");
    api.on(
      LIST,
      json(200, page([{ ...filterChange, title: "Trocar filtro da caixa" }, vaccine, annual])),
    );

    await save();

    expect(await screen.findByText("Lembrete salvo.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/reminders/1/")?.body).toEqual({
      title: "Trocar filtro da caixa",
    });
    expect(await titles()).toContain("Trocar filtro da caixa");
  });

  it("salvar sem mudar nada só fecha o formulário, sem PATCH", async () => {
    const { api } = start();
    await table();
    await userEvent.click(
      within(await row("Declarar IR")).getByRole("button", { name: "Editar Declarar IR" }),
    );
    await form();

    await save();

    await waitFor(() => {
      expect(screen.queryByRole("form")).toBeNull();
    });
    expect(api.calls.some((call) => call.method === "PATCH")).toBe(false);
  });
});

describe("Feito hoje e excluir", () => {
  it("CA-15.2: Feito hoje chama a ação e a linha passa a Em dia", async () => {
    const done = {
      ...vaccine,
      status: "on_time",
      status_label: "Em dia",
      next_due_on: "2026-12-25",
    };
    const { api } = start({ "POST /api/v1/reminders/2/done/": json(200, done) });
    await table();
    api.on(LIST, json(200, page([filterChange, done, annual])));

    await userEvent.click(
      within(await row("Vacinar o cachorro")).getByRole("button", {
        name: "Feito hoje: Vacinar o cachorro",
      }),
    );

    expect(await screen.findByText("Lembrete marcado como feito hoje.")).toBeDefined();
    expect(api.last("POST", "/api/v1/reminders/2/done/")).toBeDefined();
    await waitFor(async () => {
      expect(within(await row("Vacinar o cachorro")).getByText("Em dia")).toBeDefined();
    });
  });

  it("se Feito hoje falhar, avisa pelo toast e a linha continua vencida", async () => {
    start({ "POST /api/v1/reminders/2/done/": refusal(500, "server_error", "Erro interno.") });
    await table();

    await userEvent.click(
      within(await row("Vacinar o cachorro")).getByRole("button", {
        name: "Feito hoje: Vacinar o cachorro",
      }),
    );

    expect(await screen.findByText("Erro interno.")).toBeDefined();
    expect(within(await row("Vacinar o cachorro")).getByText("Vencido")).toBeDefined();
  });

  it("excluir pede confirmação; cancelar mantém", async () => {
    const { api } = start();
    await userEvent.click(
      within(await row("Trocar filtro")).getByRole("button", { name: "Excluir Trocar filtro" }),
    );

    const dialog = await screen.findByRole("dialog", { name: "Excluir lembrete?" });
    expect(within(dialog).getByText(/“Trocar filtro” será excluído/)).toBeDefined();
    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(api.calls.some((call) => call.method === "DELETE")).toBe(false);
  });

  it("confirmar exclui e devolve o foco ao botão principal", async () => {
    const { api } = start({
      "DELETE /api/v1/reminders/1/": noContent,
    });
    await table();
    await userEvent.click(
      within(await row("Trocar filtro")).getByRole("button", { name: "Excluir Trocar filtro" }),
    );
    api.on(LIST, json(200, page([vaccine, annual])));

    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    expect(await screen.findByText("Lembrete excluído.")).toBeDefined();
    await waitFor(async () => {
      expect(await titles()).toEqual(["Vacinar o cachorro", "Declarar IR"]);
    });
    expect(document.activeElement).toBe(await newButton());
  });

  it("o erro da exclusão aparece no diálogo", async () => {
    start({ "DELETE /api/v1/reminders/1/": refusal(500, "server_error", "Erro interno.") });
    await userEvent.click(
      within(await row("Trocar filtro")).getByRole("button", { name: "Excluir Trocar filtro" }),
    );
    const dialog = await screen.findByRole("dialog");

    await userEvent.click(within(dialog).getByRole("button", { name: "Excluir" }));

    expect(await within(dialog).findByText("Erro interno.")).toBeDefined();
  });
});

describe("paginação dos lembretes", () => {
  const many = Array.from({ length: 20 }, (_, index) =>
    reminder(index + 1, `Lembrete ${index + 1}`),
  );

  it("mostra 20 por página e pede a seguinte", async () => {
    const { api } = start({
      [LIST]: json(200, page(many, 25)),
      "GET /api/v1/reminders/?page=2": json(200, page([reminder(21, "Lembrete 21")], 25)),
    });
    await table();

    await userEvent.click(screen.getByRole("button", { name: "Próxima página" }));

    await waitFor(async () => {
      expect(await titles()).toEqual(["Lembrete 21"]);
    });
    expect(api.last("GET", "/api/v1/reminders/?page=2")).toBeDefined();
  });
});
