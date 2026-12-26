/*
 * Tela Exames médicos e controles (RF10): lista com filtros, formulário com os
 * resultados e o laudo, histórico de cada marcador e as duas comparações.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { oneYearBefore, today } from "../lib/format";
import {
  address,
  examResult,
  fakeApi,
  heading,
  healthExam,
  historyPoint,
  nth,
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
const LIST = "GET /api/v1/health/exams/";
const CREATE = "POST /api/v1/health/exams/";
const OPTIONS = "GET /api/v1/health/options/";
const MARKERS = "GET /api/v1/health/markers/";
const HISTORY = "GET /api/v1/health/markers/5/history/";
const LABEL = "Exames médicos e controles";

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

const glucose = examResult(1, "Glicose", {
  marker_id: 5,
  value: "118.0000",
  status: "high",
  status_label: "Acima",
  notes: "Em jejum",
});
const creatinine = examResult(2, "Creatinina", {
  marker_id: 6,
  value: "0.8500",
  reference_min: null,
  reference_max: "1.3000",
});
const checkup = healthExam(1, "Check-up", {
  collected_on: "2026-03-10",
  specialty: "Cardiologia",
  lab: "Laboratório Central",
  doctor: "Dra. Lia",
  notes: "Rotina",
  results: [glucose, creatinine],
});
const bloodwork = healthExam(2, "Hemograma", { collected_on: "2025-01-05" });

const specialties = [{ value: "Cardiologia", label: "Cardiologia" }];
const choices = [
  { id: 1, name: "Check-up", collected_on: "2026-03-10" },
  { id: 2, name: "Hemograma", collected_on: "2025-01-05" },
];
const years = [2026, 2025];
const markers = [
  { id: 5, name: "Glicose", results_count: 2 },
  { id: 6, name: "Creatinina", results_count: 1 },
  { id: 7, name: "Glicemia", results_count: 0 },
];

function start(routes: Parameters<typeof fakeApi>[0] = {}, path = "/exames") {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["health"])),
    [LIST]: json(200, page([checkup, bloodwork])),
    [OPTIONS]: json(200, { specialties, exams: choices, years }),
    [MARKERS]: json(200, page(markers)),
    "GET /api/v1/health/exams/1/": json(200, checkup),
    ...routes,
  });
  const view = renderAt(path);
  return { api, ...view };
}

/** O painel da visão aberta ("Exames", "Histórico"...). */
const panel = (name: string) => screen.findByRole("tabpanel", { name });
/** A tabela (≥ 768 px); os cartões repetem o conteúdo no jsdom. */
const table = (name = "Exames") => screen.findByRole("table", { name });
const row = async (title: string, name = "Exames") =>
  within(await table(name)).getByRole("row", { name: new RegExp(title) });
const newButton = async () =>
  within(await panel("Exames")).findAllByRole("button", { name: "Novo exame" });
const openNew = async () => userEvent.click(nth(await newButton(), 0));
const form = () => screen.findByRole("form", { name: /^(Novo|Editar) exame$/ });
const field = async <Element extends HTMLElement = HTMLInputElement>(label: RegExp | string) =>
  within(await form()).getByLabelText<Element>(label);
const result = async (number: number) =>
  within(await form()).getByRole("group", { name: `Resultado ${number}` });
const cell = async <Element extends HTMLElement = HTMLInputElement>(
  number: number,
  label: RegExp,
) => within(await result(number)).getByLabelText<Element>(label);
const fill = async (number: number, values: Record<string, string>) => {
  const labels: Record<string, RegExp> = {
    marker: /^Marcador/,
    value: /^Valor/,
    unit: /^Unidade/,
    min: /^Referência mínima/,
    max: /^Referência máxima/,
    notes: /^Observação/,
  };
  for (const [name, value] of Object.entries(values)) {
    await userEvent.type(await cell(number, labels[name] ?? /^$/), value);
  }
};
const addResult = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Adicionar resultado" }));
const save = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Salvar" }));
const pdf = () => new File([new Uint8Array(2048)], "laudo.pdf", { type: "application/pdf" });
const attach = async () => userEvent.upload(await field("Escolher arquivo"), pdf());
const sent = (body: unknown) => Object.fromEntries((body as FormData).entries());
const writes = (api: ReturnType<typeof fakeApi>) =>
  api.calls.filter((call) => call.method !== "GET");
const describedBy = (element: HTMLElement) =>
  (element.getAttribute("aria-describedby") ?? "")
    .split(" ")
    .map((id) => document.getElementById(id)?.textContent ?? "")
    .join(" ");

describe("lista de exames", () => {
  it("tem o título, as visões e os exames com data, especialidade e contagens", async () => {
    start();

    expect(await heading(LABEL)).toBeDefined();
    expect(document.title).toBe(`${LABEL} — SIGP`);
    const views = screen.getByRole("tablist", { name: "Visões dos exames" });
    expect(
      within(views)
        .getAllByRole("tab")
        .map((tab) => tab.textContent),
    ).toEqual(["Exames", "Histórico", "Comparar exames", "Comparar períodos"]);
    const first = await row("Check-up");
    expect(first.textContent).toContain("10/03/2026");
    expect(first.textContent).toContain("Cardiologia");
    expect(first.textContent).toContain("Laboratório Central");
    expect(first.textContent).toContain("2 resultados");
    expect(first.textContent).toContain("1 fora da faixa");
    expect((await row("Hemograma")).textContent).toContain("Nenhum resultado");
  });

  it("mostra cada resultado com a faixa, a situação em texto e ícone e o marcador", async () => {
    start();

    const items = within(await row("Check-up")).getAllByRole("listitem");

    expect(items).toHaveLength(2);
    expect(items[0]?.textContent).toContain("118 mg/dL");
    expect(items[0]?.textContent).toContain("Referência: 70 a 99");
    expect(items[0]?.textContent).toContain("Acima");
    expect(items[0]?.textContent).toContain("Em jejum");
    expect(items[0]?.querySelector("svg")).not.toBeNull();
    expect(items[1]?.textContent).toContain("0,85 mg/dL");
    expect(items[1]?.textContent).toContain("Referência: até 1,3");
    expect(items[1]?.textContent).toContain("Dentro");
    expect(within(nth(items, 0)).getByRole("link", { name: "Glicose" }).getAttribute("href")).toBe(
      "/exames?ver=historico&marcador=5",
    );
  });

  it("abrir e baixar o laudo são links comuns para o endpoint protegido", async () => {
    start();
    const line = await row("Check-up");

    const open = within(line).getByRole("link", { name: "Abrir laudo de Check-up" });
    const download = within(line).getByRole("link", { name: "Baixar Check-up" });

    expect(open.getAttribute("href")).toBe("/api/v1/health/exams/1/report/?inline=1");
    expect(open.getAttribute("target")).toBe("_blank");
    expect(open.getAttribute("rel")).toBe("noopener");
    expect(open.getAttribute("download")).toBeNull();
    expect(download.getAttribute("href")).toBe("/api/v1/health/exams/1/report/");
    expect(download.getAttribute("download")).toBe("Check-up.pdf");
    expect(download.getAttribute("target")).toBeNull();
  });

  it("sem exames, mostra o estado vazio com o botão de criar", async () => {
    start({ [LIST]: json(200, page([])), [OPTIONS]: json(200, { specialties: [], exams: [] }) });

    expect(await screen.findByRole("heading", { name: "Nenhum exame ainda" })).toBeDefined();
    const buttons = await newButton();
    expect(buttons).toHaveLength(2);
    await userEvent.click(nth(buttons, 1));
    expect(await screen.findByRole("form", { name: "Novo exame" })).toBeDefined();
  });

  it("filtra por especialidade, com as opções da API", async () => {
    const { api } = start({
      [`${LIST}?specialty=Cardiologia`]: json(200, page([checkup])),
    });
    const select = await screen.findByLabelText<HTMLSelectElement>("Especialidade");
    await waitFor(() => {
      expect([...select.options].map((option) => option.text)).toEqual(["Todas", "Cardiologia"]);
    });

    await userEvent.selectOptions(select, "Cardiologia");

    await waitFor(() => {
      expect(api.last("GET", "/api/v1/health/exams/?specialty=Cardiologia")).toBeDefined();
    });
  });

  it("a especialidade que sumiu das opções deixa de filtrar a lista", async () => {
    const filtered = `${LIST}?specialty=Cardiologia`;
    const { api, queryClient } = start({ [filtered]: json(200, page([checkup])) });
    const select = await screen.findByLabelText<HTMLSelectElement>("Especialidade");
    await waitFor(() => {
      expect(select.options.length).toBe(2);
    });
    await userEvent.selectOptions(select, "Cardiologia");
    await waitFor(() => {
      expect(api.last("GET", filtered.slice("GET ".length))).toBeDefined();
    });

    // O último exame de Cardiologia foi excluído ou mudou de especialidade.
    api.on(filtered, json(200, page([])));
    api.on(OPTIONS, json(200, { specialties: [], exams: choices }));
    await queryClient.invalidateQueries({ queryKey: ["health"] });

    const lists = () => api.calls.filter((call) => call.path.startsWith("/api/v1/health/exams/"));
    await waitFor(() => {
      expect(lists().at(-1)?.path).toBe("/api/v1/health/exams/");
    });
    expect(await row("Hemograma")).toBeDefined();
    expect(screen.getByLabelText<HTMLSelectElement>("Especialidade").value).toBe("");

    // Se a especialidade voltar a existir, o filtro não se religa sozinho.
    api.on(OPTIONS, json(200, { specialties, exams: choices }));
    await queryClient.invalidateQueries({ queryKey: ["health"] });
    await waitFor(() => {
      expect(screen.getByLabelText<HTMLSelectElement>("Especialidade").options.length).toBe(2);
    });
    expect(screen.getByLabelText<HTMLSelectElement>("Especialidade").value).toBe("");
    expect(lists().at(-1)?.path).toBe("/api/v1/health/exams/");
  });

  it("filtra por período, com o atalho dos últimos 12 meses e o de tudo", async () => {
    const year = `${LIST}?from=${oneYearBefore(today())}&to=${today()}`;
    const { api } = start({
      [`${LIST}?from=2026-01-01`]: json(200, page([checkup])),
      [`${LIST}?from=2026-01-01&to=2026-01-31`]: json(200, page([])),
      [year]: json(200, page([checkup])),
    });
    const period = within(await screen.findByRole("group", { name: "Período" }));

    fireEvent.change(period.getByLabelText("De"), { target: { value: "2026-01-01" } });
    fireEvent.change(period.getByLabelText("Até"), { target: { value: "2026-01-31" } });
    expect(await screen.findByText("Nenhum exame neste filtro.")).toBeDefined();
    expect(screen.queryByRole("heading", { name: "Nenhum exame ainda" })).toBeNull();

    await userEvent.click(period.getByRole("button", { name: "Últimos 12 meses" }));
    expect(period.getByLabelText<HTMLInputElement>("De").value).toBe(oneYearBefore(today()));
    expect(period.getByLabelText<HTMLInputElement>("Até").value).toBe(today());
    await waitFor(() => {
      expect(api.last("GET", year.slice("GET ".length))).toBeDefined();
    });

    await userEvent.click(period.getByRole("button", { name: "Tudo" }));
    expect(period.getByLabelText<HTMLInputElement>("De").value).toBe("");
    expect(period.getByLabelText<HTMLInputElement>("Até").value).toBe("");
    expect(await row("Hemograma")).toBeDefined();
  });

  it('o ano preenche o período inteiro, e "Todos os anos" o limpa', async () => {
    const whole = `${LIST}?from=2025-01-01&to=2025-12-31`;
    const { api } = start({
      [whole]: json(200, page([bloodwork])),
      [`${LIST}?from=2025-03-01&to=2025-12-31`]: json(200, page([])),
    });
    const period = within(await screen.findByRole("group", { name: "Período" }));
    const year = await period.findByLabelText<HTMLSelectElement>("Ano");
    const from = period.getByLabelText<HTMLInputElement>("De");
    const to = period.getByLabelText<HTMLInputElement>("Até");
    expect([...year.options].map((option) => option.text)).toEqual([
      "Todos os anos",
      "2026",
      "2025",
    ]);
    expect(year.value).toBe("");

    await userEvent.selectOptions(year, "2025");

    expect([from.value, to.value]).toEqual(["2025-01-01", "2025-12-31"]);
    expect(year.value).toBe("2025");
    await waitFor(() => {
      expect(api.last("GET", whole.slice("GET ".length))).toBeDefined();
    });
    // Um intervalo que não cobre o ano inteiro não é um ano.
    fireEvent.change(from, { target: { value: "2025-03-01" } });
    expect(year.value).toBe("");
    fireEvent.change(from, { target: { value: "2025-01-01" } });
    expect(year.value).toBe("2025");

    await userEvent.selectOptions(year, "Todos os anos");

    expect([from.value, to.value]).toEqual(["", ""]);
    expect(await row("Check-up")).toBeDefined();
  });

  it("um período invertido é apontado sem consultar a API", async () => {
    const { api } = start({ [`${LIST}?from=2026-02-01`]: json(200, page([])) });
    const period = within(await screen.findByRole("group", { name: "Período" }));
    fireEvent.change(period.getByLabelText("De"), { target: { value: "2026-02-01" } });
    const before = api.calls.length;

    fireEvent.change(period.getByLabelText("Até"), { target: { value: "2026-01-01" } });

    expect(describedBy(period.getByLabelText("Até"))).toContain(
      "O fim não pode ser antes do começo.",
    );
    expect(api.calls.length).toBe(before);
  });

  it("pagina pela API", async () => {
    const { api } = start({
      [LIST]: json(200, page([checkup], 25)),
      [`${LIST}?page=2`]: json(200, page([bloodwork], 25)),
    });

    await userEvent.click(await screen.findByRole("button", { name: "Próxima página" }));

    expect(await row("Hemograma")).toBeDefined();
    expect(api.last("GET", "/api/v1/health/exams/?page=2")).toBeDefined();
  });

  it("excluir pede confirmação antes", async () => {
    const { api } = start({ "DELETE /api/v1/health/exams/1/": noContent });
    await userEvent.click(
      within(await row("Check-up")).getByRole("button", { name: "Excluir Check-up" }),
    );
    const dialog = await screen.findByRole("dialog", { name: "Excluir exame?" });
    expect(dialog.textContent).toContain("Check-up");
    expect(dialog.textContent).toContain("laudo");

    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));
    expect(writes(api)).toHaveLength(0);

    await userEvent.click(
      within(await row("Check-up")).getByRole("button", { name: "Excluir Check-up" }),
    );
    await userEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Excluir" }),
    );

    expect(await screen.findByText("Exame excluído.")).toBeDefined();
    expect(api.last("DELETE", "/api/v1/health/exams/1/")).toBeDefined();
  });

  it("se a lista falhar, permite tentar de novo", async () => {
    const { api } = start({ [LIST]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });

    api.on(LIST, json(200, page([checkup])));
    await userEvent.click(retry);

    expect(await row("Check-up")).toBeDefined();
  });
});

describe("novo exame", () => {
  it("envia os campos, o laudo e os resultados digitados em pt-BR", async () => {
    const { api } = start({ [CREATE]: json(201, checkup) });
    await openNew();
    fireEvent.change(await field(/^Data da coleta/), { target: { value: "2026-03-10" } });
    await userEvent.type(await field(/^Nome do exame/), "Check-up");
    await userEvent.type(await field(/^Especialidade/), "Cardiologia");
    await userEvent.type(await field(/^Laboratório/), "Central");
    await userEvent.type(await field(/^Médico solicitante/), "Dra. Lia");
    await userEvent.type(await field(/^Observações/), "Rotina");
    await attach();
    await addResult();
    await fill(1, { marker: "Glicose", value: "92,5", unit: "mg/dL", min: "70", max: "99" });
    await addResult();
    await fill(2, { marker: "Creatinina", value: "0.85", unit: "mg/dL", notes: "soro" });

    await save();

    expect(await screen.findByText("Exame registrado.")).toBeDefined();
    const body = sent(api.last("POST", "/api/v1/health/exams/")?.body);
    expect(body).toMatchObject({
      collected_on: "2026-03-10",
      name: "Check-up",
      specialty: "Cardiologia",
      lab: "Central",
      doctor: "Dra. Lia",
      notes: "Rotina",
    });
    expect((body.report_file as File).name).toBe("laudo.pdf");
    expect(JSON.parse(body.results as string)).toEqual([
      {
        marker: "Glicose",
        value: "92.5",
        unit: "mg/dL",
        reference_min: "70",
        reference_max: "99",
        notes: "",
      },
      {
        marker: "Creatinina",
        value: "0.85",
        unit: "mg/dL",
        reference_min: null,
        reference_max: null,
        notes: "soro",
      },
    ]);
    expect(screen.queryByRole("form", { name: "Novo exame" })).toBeNull();
  });

  it("o marcador sugere os que já existem, buscando pelo que foi digitado", async () => {
    const { api } = start({ [`${MARKERS}?search=gli`]: json(200, page([nth(markers, 0)])) });
    await openNew();
    await addResult();
    const input = await cell(1, /^Marcador/);
    expect(document.activeElement).toBe(input);

    await userEvent.type(input, "gli");

    await waitFor(() => {
      expect(api.last("GET", "/api/v1/health/markers/?search=gli")).toBeDefined();
    });
    await waitFor(() => {
      const list = document.getElementById(input.getAttribute("list") ?? "");
      expect([...(list?.querySelectorAll("option") ?? [])].map((option) => option.value)).toEqual([
        "Glicose",
      ]);
    });
  });

  it("confere cada resultado antes de enviar e foca o primeiro campo errado", async () => {
    const { api } = start();
    await openNew();
    await addResult();
    await fill(1, { value: "doze", min: "99", max: "70" });

    await save();

    expect(describedBy(await cell(1, /^Marcador/))).toContain("Informe o marcador.");
    expect(describedBy(await cell(1, /^Valor/))).toContain("Digite um número");
    expect(describedBy(await cell(1, /^Unidade/))).toContain("Informe a unidade.");
    expect(describedBy(await cell(1, /^Referência máxima/))).toContain(
      "A referência máxima não pode ser menor que a mínima.",
    );
    expect(document.activeElement).toBe(await cell(1, /^Marcador/));
    expect(writes(api)).toHaveLength(0);
  });

  it("remover um resultado renumera os outros e a linha em branco não vai", async () => {
    const { api } = start({ [CREATE]: json(201, checkup) });
    await openNew();
    await addResult();
    await fill(1, { marker: "Fica de fora" });
    await addResult();
    await addResult();
    await fill(3, { marker: "Glicose", value: "92", unit: "mg/dL" });

    await userEvent.click(
      within(await form()).getByRole("button", { name: "Remover resultado 1" }),
    );
    // Sobram a linha em branco e a preenchida.
    expect((await cell(2, /^Marcador/)).value).toBe("Glicose");
    expect(within(await form()).queryByRole("group", { name: "Resultado 3" })).toBeNull();
    await attach();
    await save();

    await screen.findByText("Exame registrado.");
    const results = JSON.parse(
      sent(api.last("POST", "/api/v1/health/exams/")?.body).results as string,
    ) as { marker: string }[];
    expect(results.map((item) => item.marker)).toEqual(["Glicose"]);
  });

  it("mostra o erro da API no campo e na linha certa", async () => {
    start({
      [CREATE]: refusal(400, "validation_error", "Dados inválidos.", {
        collected_on: ["Data no futuro."],
        report_file: ["Arquivo recusado."],
        "results.0.unit": ["Unidade estranha."],
      }),
    });
    await openNew();
    await attach();
    // A primeira linha fica em branco: o índice 0 da API é a segunda da tela.
    await addResult();
    await addResult();
    await fill(2, { marker: "Glicose", value: "92", unit: "??" });

    await save();

    await waitFor(async () => {
      expect(describedBy(await field(/^Data da coleta/))).toContain("Data no futuro.");
    });
    expect(describedBy(await field("Escolher arquivo"))).toContain("Arquivo recusado.");
    expect(describedBy(await cell(2, /^Unidade/))).toContain("Unidade estranha.");
    expect(describedBy(await cell(1, /^Unidade/))).not.toContain("Unidade estranha.");
    expect((await cell(2, /^Marcador/)).value).toBe("Glicose");
  });

  it("um arquivo de tipo errado é avisado antes e não deixa salvar", async () => {
    const { api } = start();
    await openNew();

    fireEvent.change(await field("Escolher arquivo"), {
      target: { files: [new File(["x"], "laudo.exe")] },
    });
    await save();

    expect((await form()).textContent).toContain("PDF ou imagem");
    expect(writes(api)).toHaveLength(0);
  });

  it("fechar a guia com o formulário alterado pede confirmação (RF18.6)", async () => {
    start();
    await openNew();
    await addResult();
    await fill(1, { marker: "Glicose" });

    screen.getByRole("tab", { name: LABEL }).focus();
    await userEvent.keyboard("{Delete}");

    expect(await screen.findByRole("dialog", { name: "Fechar a guia?" })).toBeDefined();
  });
});

describe("editar um exame", () => {
  const edit = async () =>
    userEvent.click(within(await row("Check-up")).getByRole("button", { name: "Editar Check-up" }));
  const PATCH = "PATCH /api/v1/health/exams/1/";

  it("abre com o que está gravado, os valores em pt-BR e o laudo atual", async () => {
    start();

    await edit();

    expect((await field(/^Nome do exame/)).value).toBe("Check-up");
    expect((await field(/^Data da coleta/)).value).toBe("2026-03-10");
    expect((await cell(1, /^Valor/)).value).toBe("118");
    expect((await cell(2, /^Valor/)).value).toBe("0,85");
    expect((await cell(2, /^Referência mínima/)).value).toBe("");
    expect((await cell(2, /^Referência máxima/)).value).toBe("1,3");
    expect((await form()).textContent).toContain("Arquivo atual: Check-up.pdf");
  });

  it("manda só o campo que mudou, sem tocar nos resultados", async () => {
    const { api } = start({ [PATCH]: json(200, checkup) });
    await edit();
    await userEvent.type(await field(/^Nome do exame/), " anual");

    await save();

    expect(await screen.findByText("Exame salvo.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/health/exams/1/")?.body).toEqual({
      name: "Check-up anual",
    });
  });

  it("um resultado alterado manda a lista inteira", async () => {
    const { api } = start({ [PATCH]: json(200, checkup) });
    await edit();
    const value = await cell(1, /^Valor/);
    await userEvent.clear(value);
    await userEvent.type(value, "100");

    await save();

    await screen.findByText("Exame salvo.");
    const body = api.last("PATCH", "/api/v1/health/exams/1/")?.body as {
      results: { marker: string; value: string }[];
    };
    expect(Object.keys(body)).toEqual(["results"]);
    expect(body.results.map((item) => [item.marker, item.value])).toEqual([
      ["Glicose", "100"],
      ["Creatinina", "0.85"],
    ]);
  });

  it("salvar sem mudar nada só fecha o formulário", async () => {
    const { api } = start();
    await edit();

    await save();

    await waitFor(() => {
      expect(screen.queryByRole("form", { name: "Editar exame" })).toBeNull();
    });
    expect(writes(api)).toHaveLength(0);
  });
});

const series = (unit: string, points: unknown[]) => ({
  unit,
  reference_min: "70.0000",
  reference_max: "99.0000",
  points,
});
const WARNING = "Há mais de uma unidade: os valores não são convertidos.";
const history = {
  marker: markers[0],
  series: [
    series("mg/dL", [
      historyPoint(2, "2025-01-05", "90.0000"),
      historyPoint(1, "2026-03-10", "118.0000", { status: "high", status_label: "Acima" }),
    ]),
    series("mmol/L", [historyPoint(3, "2024-01-05", "5.2000")]),
  ],
  has_multiple_units: true,
  warning: WARNING,
};

describe("histórico", () => {
  const atMarker = (routes: Parameters<typeof fakeApi>[0] = {}) =>
    start({ [HISTORY]: json(200, history), ...routes }, "/exames?ver=historico&marcador=5");

  it("sem marcador escolhido, lista os marcadores para abrir", async () => {
    start({ [HISTORY]: json(200, history) });
    await userEvent.click(await screen.findByRole("tab", { name: "Histórico" }));
    const view = within(await panel("Histórico"));

    await userEvent.click(nth(await view.findAllByRole("link", { name: "Glicose" }), 0));

    expect(await screen.findByRole("heading", { level: 2, name: "Glicose" })).toBeDefined();
    expect(address()).toBe("/exames?ver=historico&marcador=5");
  });

  it("o nome do marcador na lista de exames leva ao histórico, e o voltar retorna", async () => {
    start({ [HISTORY]: json(200, history) });

    await userEvent.click(within(await row("Check-up")).getByRole("link", { name: "Glicose" }));
    expect(await screen.findByRole("heading", { level: 2, name: "Glicose" })).toBeDefined();
    expect(screen.getByRole("tab", { name: "Histórico" }).getAttribute("aria-selected")).toBe(
      "true",
    );

    window.history.back();

    await waitFor(() => {
      expect(screen.getByRole("tab", { name: "Exames" }).getAttribute("aria-selected")).toBe(
        "true",
      );
    });
  });

  it("mostra um gráfico e uma tabela por unidade, com o aviso (CA-10.8)", async () => {
    atMarker();

    expect(await screen.findByRole("heading", { level: 2, name: "Glicose" })).toBeDefined();
    expect(screen.getByText(WARNING)).toBeDefined();
    expect(screen.getAllByRole("img", { name: /^Gráfico de Glicose/ })).toHaveLength(2);
    expect(screen.getByRole("table", { name: "Valores de Glicose em mg/dL" })).toBeDefined();
    expect(screen.getByRole("table", { name: "Valores de Glicose em mmol/L" })).toBeDefined();
  });

  it("filtra por ano", async () => {
    const whole = `${HISTORY}?from=2025-01-01&to=2025-12-31`;
    const { api } = atMarker({ [whole]: json(200, history) });
    const view = within(await panel("Histórico"));
    const period = within(await view.findByRole("group", { name: "Período" }));

    await userEvent.selectOptions(await period.findByLabelText("Ano"), "2025");

    await waitFor(() => {
      expect(api.last("GET", whole.slice("GET ".length))).toBeDefined();
    });
  });

  it("filtra por período", async () => {
    const { api } = atMarker({
      [`${HISTORY}?from=2030-01-01`]: json(200, {
        ...history,
        series: [],
        has_multiple_units: false,
        warning: "",
      }),
    });
    const view = within(await panel("Histórico"));
    const period = within(await view.findByRole("group", { name: "Período" }));

    fireEvent.change(period.getByLabelText("De"), { target: { value: "2030-01-01" } });

    expect(await view.findByText("Nenhum resultado neste período.")).toBeDefined();
    expect(api.last("GET", "/api/v1/health/markers/5/history/?from=2030-01-01")).toBeDefined();
  });

  it("abrir um ponto leva ao exame de origem", async () => {
    atMarker();
    const values = await screen.findByRole("table", { name: "Valores de Glicose em mg/dL" });

    await userEvent.click(
      within(values).getByRole("button", { name: /^Abrir exame de 10\/03\/2026/ }),
    );

    expect((await field(/^Nome do exame/)).value).toBe("Check-up");
    expect(screen.getByRole("tab", { name: "Exames" }).getAttribute("aria-selected")).toBe("true");
    expect(address()).toBe("/exames");
  });

  it("renomeia o marcador e mostra a recusa da API no campo", async () => {
    const RENAME = "PATCH /api/v1/health/markers/5/";
    const { api } = atMarker({
      [RENAME]: refusal(400, "validation_error", "Dados inválidos.", {
        name: ["Já existe um marcador com esse nome."],
      }),
    });
    const rename = within(await screen.findByRole("form", { name: "Renomear marcador" }));
    const input = rename.getByLabelText<HTMLInputElement>(/^Nome do marcador/);
    expect(input.value).toBe("Glicose");
    await userEvent.clear(input);
    await userEvent.type(input, "Creatinina");

    await userEvent.click(rename.getByRole("button", { name: "Renomear" }));
    await waitFor(() => {
      expect(describedBy(input)).toContain("Já existe um marcador com esse nome.");
    });

    api.on(RENAME, json(200, { id: 5, name: "Glicose em jejum", results_count: 2 }));
    await userEvent.clear(input);
    await userEvent.type(input, "Glicose em jejum");
    await userEvent.click(rename.getByRole("button", { name: "Renomear" }));

    expect(await screen.findByText("Marcador renomeado.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/health/markers/5/")?.body).toEqual({
      name: "Glicose em jejum",
    });
  });

  it("juntar marcadores pede confirmação e vai para o que ficou", async () => {
    const MERGE = "POST /api/v1/health/markers/5/merge/";
    const { api } = atMarker({
      [`${MARKERS}?search=Glicemia`]: json(200, page([nth(markers, 2)])),
      [MERGE]: json(200, markers[2]),
      "GET /api/v1/health/markers/7/history/": json(200, { ...history, marker: markers[2] }),
    });
    const merge = within(await screen.findByRole("form", { name: "Juntar marcadores" }));
    await userEvent.type(merge.getByLabelText(/^Juntar este marcador a/), "Glicemia");

    await userEvent.click(merge.getByRole("button", { name: "Juntar" }));
    const dialog = await screen.findByRole("dialog", { name: "Juntar marcadores?" });
    expect(dialog.textContent).toContain("Glicose");
    expect(dialog.textContent).toContain("Glicemia");
    expect(writes(api)).toHaveLength(0);
    await userEvent.click(within(dialog).getByRole("button", { name: "Juntar" }));

    expect(await screen.findByText("Marcadores juntados.")).toBeDefined();
    expect(api.last("POST", "/api/v1/health/markers/5/merge/")?.body).toEqual({ target: 7 });
    expect(await screen.findByRole("heading", { level: 2, name: "Glicemia" })).toBeDefined();
    expect(address()).toBe("/exames?ver=historico&marcador=7");
  });

  it("juntar exige um marcador da lista, que não seja ele mesmo", async () => {
    atMarker({ [`${MARKERS}?search=Glicose`]: json(200, page([nth(markers, 0)])) });
    const merge = within(await screen.findByRole("form", { name: "Juntar marcadores" }));
    const input = merge.getByLabelText(/^Juntar este marcador a/);
    await userEvent.type(input, "Glicose");

    await userEvent.click(merge.getByRole("button", { name: "Juntar" }));

    await waitFor(() => {
      expect(describedBy(input)).toContain("Escolha outro marcador da lista.");
    });
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

const side = (value: string, extra: Record<string, unknown> = {}) => ({
  value,
  unit: "mg/dL",
  reference_min: "70.0000",
  reference_max: "99.0000",
  status: "in_range",
  status_label: "Dentro",
  ...extra,
});
const comparison = {
  a: choices[1],
  b: choices[0],
  rows: [
    {
      marker_id: 5,
      marker: "Glicose",
      a: side("92.0000"),
      b: side("110.0000", { status: "high", status_label: "Acima" }),
      difference: "18.0000",
      difference_percent: "19.6",
      units_differ: false,
    },
    {
      marker_id: 6,
      marker: "Creatinina",
      a: side("0.8500"),
      b: null,
      difference: null,
      difference_percent: null,
      units_differ: false,
    },
    {
      marker_id: 8,
      marker: "Colesterol",
      a: side("200.0000"),
      b: side("5.2000", { unit: "mmol/L" }),
      difference: null,
      difference_percent: null,
      units_differ: true,
    },
  ],
};

describe("comparar exames", () => {
  const COMPARE = "GET /api/v1/health/compare/exams/?a=2&b=1";
  const choose = async (label: string, value: string) => {
    const select = await screen.findByLabelText<HTMLSelectElement>(label);
    await waitFor(() => {
      expect(select.options.length).toBeGreaterThan(1);
    });
    await userEvent.selectOptions(select, value);
  };

  it("mostra valores, diferença, variação e situação de cada lado (CA-10.6)", async () => {
    start({ [COMPARE]: json(200, comparison) }, "/exames?ver=comparar");

    await choose("Exame A", "2");
    await choose("Exame B", "1");

    const name = "Comparação entre os exames";
    const first = await row("Glicose", name);
    expect(first.textContent).toContain("92 mg/dL");
    expect(first.textContent).toContain("110 mg/dL");
    expect(first.textContent).toContain("+18 mg/dL");
    expect(first.textContent).toContain("+19,6%");
    expect(first.textContent).toContain("Dentro");
    expect(first.textContent).toContain("Acima");
    const missing = within(await row("Creatinina", name)).getAllByRole("cell");
    expect(missing.slice(2).map((item) => item.textContent)).toEqual(["—", "—", "—"]);
    const units = await row("Colesterol", name);
    expect(units.textContent).toContain("Unidades diferentes");
    expect(units.textContent).toContain("5,2 mmol/L");
  });

  it("o marcador repetido no exame, na mesma unidade, vira duas linhas sem chave repetida", async () => {
    const errors = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const repeated = (a: string, b: string) => ({
      marker_id: 5,
      marker: "Glicose",
      a: side(a),
      b: side(b),
      difference: "1.0000",
      difference_percent: "1.1",
      units_differ: false,
    });
    const rows = [repeated("92.0000", "93.0000"), repeated("140.0000", "141.0000")];
    start({ [COMPARE]: json(200, { ...comparison, rows }) }, "/exames?ver=comparar");

    await choose("Exame A", "2");
    await choose("Exame B", "1");

    const lines = within(await table("Comparação entre os exames")).getAllByRole("row", {
      name: /Glicose/,
    });
    expect(lines.map((line) => line.textContent)).toEqual([
      expect.stringContaining("92 mg/dL"),
      expect.stringContaining("140 mg/dL"),
    ]);
    expect(errors.mock.calls.filter((call) => String(call[0]).includes("same key"))).toEqual([]);
    errors.mockRestore();
  });

  it("os seletores mostram a data e o nome", async () => {
    start({}, "/exames?ver=comparar");
    const select = await screen.findByLabelText<HTMLSelectElement>("Exame A");

    await waitFor(() => {
      expect([...select.options].map((option) => option.text)).toEqual([
        "Escolha um exame",
        "10/03/2026 · Check-up",
        "05/01/2025 · Hemograma",
      ]);
    });
  });

  it("o mesmo exame dos dois lados é apontado sem consultar a API", async () => {
    const { api } = start({}, "/exames?ver=comparar");

    await choose("Exame A", "1");
    await choose("Exame B", "1");

    expect(describedBy(screen.getByLabelText("Exame B"))).toContain(
      "Escolha dois exames diferentes.",
    );
    expect(api.calls.filter((call) => call.path.includes("/compare/"))).toEqual([]);
  });

  it("com menos de dois exames, explica o que falta", async () => {
    start({ [OPTIONS]: json(200, { specialties, exams: [choices[0]] }) }, "/exames?ver=comparar");

    expect(await screen.findByText(/pelo menos dois exames/)).toBeDefined();
    expect(screen.queryByLabelText("Exame A")).toBeNull();
  });

  it("o período limita os exames oferecidos, e a escolha que sai deixa de valer", async () => {
    const exams = [{ id: 3, name: "Lipídios", collected_on: "2026-06-01" }, ...choices];
    const { api } = start(
      { [OPTIONS]: json(200, { specialties, exams, years }), [COMPARE]: json(200, comparison) },
      "/exames?ver=comparar",
    );
    await choose("Exame A", "2");
    await choose("Exame B", "1");
    await table("Comparação entre os exames");
    const period = within(screen.getByRole("group", { name: "Período" }));
    const offered = (label: string) =>
      [...screen.getByLabelText<HTMLSelectElement>(label).options].map((option) => option.value);
    const chosen = (label: string) => screen.getByLabelText<HTMLSelectElement>(label).value;
    const compared = () => api.calls.filter((call) => call.path.includes("/compare/")).length;
    const before = compared();

    await userEvent.selectOptions(period.getByLabelText("Ano"), "2026");

    expect(offered("Exame A")).toEqual(["", "3", "1"]);
    expect([chosen("Exame A"), chosen("Exame B")]).toEqual(["", "1"]);
    expect(screen.queryByRole("table", { name: "Comparação entre os exames" })).toBeNull();
    expect(compared()).toBe(before);

    // As pontas do intervalo entram.
    fireEvent.change(period.getByLabelText("De"), { target: { value: "2026-03-10" } });
    fireEvent.change(period.getByLabelText("Até"), { target: { value: "2026-06-01" } });
    expect(offered("Exame A")).toEqual(["", "3", "1"]);

    await userEvent.selectOptions(period.getByLabelText("Ano"), "2025");
    expect(
      screen.getByText("Registre pelo menos dois exames neste período para compará-los."),
    ).toBeDefined();
    expect(screen.queryByLabelText("Exame A")).toBeNull();

    fireEvent.change(period.getByLabelText("De"), { target: { value: "2030-01-01" } });
    fireEvent.change(period.getByLabelText("Até"), { target: { value: "" } });
    expect(screen.getByText("Nenhum exame neste período.")).toBeDefined();

    fireEvent.change(period.getByLabelText("Até"), { target: { value: "2029-01-01" } });
    expect(describedBy(period.getByLabelText("Até"))).toContain(
      "O fim não pode ser antes do começo.",
    );
    expect(screen.queryByText("Nenhum exame neste período.")).toBeNull();
    expect(screen.queryByLabelText("Exame A")).toBeNull();
    expect(compared()).toBe(before);

    await userEvent.click(period.getByRole("button", { name: "Tudo" }));
    expect(offered("Exame A")).toEqual(["", "3", "1", "2"]);
  });

  it("um exame excluído deixa de estar escolhido e não é mais consultado", async () => {
    const { api, queryClient } = start(
      { [COMPARE]: json(200, comparison) },
      "/exames?ver=comparar",
    );
    await choose("Exame A", "2");
    await choose("Exame B", "1");
    await table("Comparação entre os exames");

    const third = { id: 3, name: "Lipídios", collected_on: "2024-05-05" };
    api.on(OPTIONS, json(200, { specialties, exams: [choices[0], third] }));
    await queryClient.invalidateQueries({ queryKey: ["health"] });

    await waitFor(() => {
      expect(screen.queryByRole("table", { name: "Comparação entre os exames" })).toBeNull();
    });
    expect(screen.getByLabelText<HTMLSelectElement>("Exame A").value).toBe("");
    // Dali em diante, a comparação com o exame apagado não é mais pedida.
    const compared = () => api.calls.filter((call) => call.path.includes("/compare/")).length;
    const before = compared();
    await queryClient.invalidateQueries({ queryKey: ["health"] });
    expect(compared()).toBe(before);
    expect(screen.queryByRole("button", { name: "Tentar de novo" })).toBeNull();
  });
});

describe("comparar períodos", () => {
  const year = Number(today().slice(0, 4));
  const PERIODS =
    "GET /api/v1/health/compare/periods/" +
    `?from1=${year - 1}-01-01&to1=${year - 1}-12-31&from2=${year}-01-01&to2=${year}-12-31`;
  const figures = (count: number, mean: string | null, min: string | null, max: string | null) => ({
    count,
    mean,
    min,
    max,
  });
  const periods = {
    period1: { from: `${year - 1}-01-01`, to: `${year - 1}-12-31` },
    period2: { from: `${year}-01-01`, to: `${year}-12-31` },
    rows: [
      {
        marker_id: 5,
        marker: "Glicose",
        unit: "mg/dL",
        period1: figures(3, "93.3333", "90.0000", "100.0000"),
        period2: figures(0, null, null, null),
      },
      {
        marker_id: 6,
        marker: "Creatinina",
        unit: "mg/dL",
        period1: figures(1, "0.8500", "0.8500", "0.8500"),
        period2: figures(2, "0.9125", "0.9000", "0.9250"),
      },
    ],
  };
  const name = "Comparação entre os períodos";

  it("compara o ano anterior com o atual: medições, média, mínimo e máximo", async () => {
    start({ [PERIODS]: json(200, periods) }, "/exames?ver=periodos");

    const first = (await row("Glicose", name)).textContent;
    expect(first).toContain("mg/dL");
    expect(first).toContain("Medições3");
    expect(first).toContain("Média93,33");
    expect(first).toContain("Mínimo90");
    expect(first).toContain("Máximo100");
    expect(first).toContain("Sem medições");
    // A média mostra pelo menos as casas dos valores medidos.
    expect((await row("Creatinina", name)).textContent).toContain("Média0,913");
  });

  it("todos os marcadores vêm marcados e dá para escolher quais ver", async () => {
    start({ [PERIODS]: json(200, periods) }, "/exames?ver=periodos");
    await row("Glicose", name);
    const choice = within(screen.getByRole("group", { name: "Marcadores" }));
    const boxes = choice.getAllByRole<HTMLInputElement>("checkbox");
    expect(boxes.map((box) => box.checked)).toEqual([true, true]);

    await userEvent.click(choice.getByRole("checkbox", { name: "Glicose" }));

    expect(within(await table(name)).queryByRole("row", { name: /Glicose/ })).toBeNull();
    expect(await row("Creatinina", name)).toBeDefined();
    await userEvent.click(choice.getByRole("checkbox", { name: "Creatinina" }));
    expect(screen.getByText("Marque ao menos um marcador.")).toBeDefined();
  });

  it("o ano preenche as datas de um dos períodos", async () => {
    const chosen = PERIODS.replace(
      `from2=${year}-01-01&to2=${year}-12-31`,
      `from2=${year - 3}-01-01&to2=${year - 3}-12-31`,
    );
    const { api } = start(
      {
        [PERIODS]: json(200, periods),
        [chosen]: json(200, periods),
        [OPTIONS]: json(200, { specialties, exams: choices, years: [year - 1, year - 3] }),
      },
      "/exames?ver=periodos",
    );
    await row("Glicose", name);
    const second = within(screen.getByRole("group", { name: "Período 2" }));
    const select = await second.findByLabelText<HTMLSelectElement>("Ano");
    // O ano inteiro já preenchido aparece, mesmo sem exame nele.
    expect(select.value).toBe(String(year));

    await userEvent.selectOptions(select, String(year - 3));

    expect(second.getByLabelText<HTMLInputElement>("De").value).toBe(`${year - 3}-01-01`);
    expect(second.getByLabelText<HTMLInputElement>("Até").value).toBe(`${year - 3}-12-31`);
    await waitFor(() => {
      expect(api.last("GET", chosen.slice("GET ".length))).toBeDefined();
    });
    const first = within(screen.getByRole("group", { name: "Período 1" }));
    expect(first.getByLabelText<HTMLSelectElement>("Ano").value).toBe(String(year - 1));
    await userEvent.selectOptions(select, "Todos os anos");
    expect(screen.getByText("Preencha as datas dos dois períodos.")).toBeDefined();
  });

  it("sem anos com exame, o campo Ano não aparece", async () => {
    start(
      {
        [PERIODS]: json(200, periods),
        [OPTIONS]: json(200, { specialties: [], exams: [], years: [] }),
      },
      "/exames?ver=periodos",
    );
    await row("Glicose", name);

    expect(screen.queryByLabelText("Ano")).toBeNull();
  });

  it("um período incompleto ou invertido não é consultado", async () => {
    const { api } = start({ [PERIODS]: json(200, periods) }, "/exames?ver=periodos");
    await row("Glicose", name);
    const second = within(screen.getByRole("group", { name: "Período 2" }));
    const before = api.calls.length;

    fireEvent.change(second.getByLabelText("Até"), { target: { value: "" } });
    expect(screen.getByText("Preencha as datas dos dois períodos.")).toBeDefined();
    fireEvent.change(second.getByLabelText("Até"), { target: { value: `${year - 5}-01-01` } });

    expect(describedBy(second.getByLabelText("Até"))).toContain(
      "O fim não pode ser antes do começo.",
    );
    expect(api.calls.length).toBe(before);
  });
});
