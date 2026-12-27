/*
 * Leitura de laudos por IA (RF10.3, CA-10.11 a CA-10.15) e Configurações →
 * Privacidade, onde os consentimentos são dados e revogados.
 */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  AI_OFF,
  examResult,
  fakeApi,
  heading,
  healthExam,
  json,
  page,
  refusal,
  renderAt,
  sectionList,
  signedIn,
  suggestion,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const SECTIONS = "GET /api/v1/sections/";
const LIST = "GET /api/v1/health/exams/";
const EXAM = "GET /api/v1/health/exams/1/";
const PATCH = "PATCH /api/v1/health/exams/1/";
const STATUS = "GET /api/v1/ai/status/";
const CONSENTS = "PUT /api/v1/ai/consents/";
const PREFERENCES = "PUT /api/v1/ai/preferences/";
const READ = "POST /api/v1/health/exams/1/ai-read/";
const READ_PATH = "/api/v1/health/exams/1/ai-read/";

const ON = { ...AI_OFF, ai_enabled: true, health_ai_enabled: true };
const CONSENTED = { ...ON, ai_consented: true, health_ai_consented: true };

const READING = {
  collected_on: "2026-03-10",
  name: "Perfil lipídico e glicose",
  lab: "Laboratório Simulado",
  results: [
    suggestion("Glicose em jejum", "92"),
    suggestion("Colesterol total", "210.5", { reference_min: null, reference_max: "190" }),
    suggestion("Plaquetas", "250000", { unit: "/mm³" }),
    suggestion("TSH", "inferior a 0,01", {
      unit: "mUI/L",
      needs_review: true,
      review_reasons: ["Valor não numérico"],
    }),
  ],
  model: "modelo-e2e",
  pages: 2,
};

const exam = healthExam(1, "Check-up", { collected_on: "2026-03-10" });
const typed = healthExam(1, "Check-up", {
  collected_on: "2026-01-02",
  lab: "Laboratório Central",
  results: [examResult(1, "Ureia", { value: "30.0000" })],
});

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

function start(routes: Parameters<typeof fakeApi>[0] = {}, path = "/exames") {
  const api = fakeApi({
    [SESSION]: json(200, signedIn),
    [SECTIONS]: json(200, sectionList(["health"])),
    [LIST]: json(200, page([exam])),
    [EXAM]: json(200, exam),
    [STATUS]: json(200, CONSENTED),
    [READ]: json(200, READING),
    ...routes,
  });
  const view = renderAt(path);
  return { api, ...view };
}

const form = () => screen.findByRole("form", { name: /^(Novo|Editar) exame$/ });
const edit = async () => {
  const buttons = await screen.findAllByRole("button", { name: "Editar Check-up" });
  await userEvent.click(buttons[0] as HTMLElement);
  return form();
};
const create = async () => {
  const buttons = await screen.findAllByRole("button", { name: "Novo exame" });
  await userEvent.click(buttons[0] as HTMLElement);
  return form();
};
const readButton = async () =>
  within(await form()).findByRole("button", { name: "Ler valores com IA" });
const read = async () => userEvent.click(await readButton());
const result = async (number: number) =>
  within(await form()).findByRole("group", { name: `Resultado ${number}` });
const input = async (number: number, label: RegExp) =>
  within(await result(number)).getByLabelText<HTMLInputElement>(label);
const save = async () =>
  userEvent.click(within(await form()).getByRole("button", { name: "Salvar" }));
const writes = (api: ReturnType<typeof fakeApi>) =>
  api.calls.filter((call) => call.method !== "GET").map((call) => `${call.method} ${call.path}`);

describe("botão de leitura por IA", () => {
  it("não aparece com o recurso desligado no servidor (CA-10.15)", async () => {
    const { api } = start({ [STATUS]: json(200, AI_OFF) });
    await edit();
    await waitFor(() => {
      expect(api.last("GET", "/api/v1/ai/status/")).toBeDefined();
    });

    expect(screen.queryByRole("button", { name: "Ler valores com IA" })).toBeNull();
    expect(screen.queryByText(/laudo com IA/)).toBeNull();
  });

  it("no exame novo, pede para salvar antes", async () => {
    start();
    const open = await create();

    expect(await within(open).findByText("Salve o exame para ler o laudo com IA.")).toBeDefined();
    expect(within(open).queryByRole("button", { name: "Ler valores com IA" })).toBeNull();
  });

  it("com um laudo novo escolhido, pede para salvar antes de ler", async () => {
    start();
    const open = await edit();
    await readButton();

    const file = new File([new Uint8Array(16)], "novo.pdf", { type: "application/pdf" });
    await userEvent.upload(within(open).getByLabelText("Escolher arquivo"), file);

    expect(within(open).getByText("Salve o exame para ler o novo laudo com IA.")).toBeDefined();
    expect(within(open).queryByRole("button", { name: "Ler valores com IA" })).toBeNull();
  });

  it("deixa abrir o laudo ao lado da leitura", async () => {
    start();
    const open = await edit();
    await readButton();

    const link = within(open).getByRole("link", { name: /Abrir laudo/ });
    expect(link.getAttribute("href")).toBe("/api/v1/health/exams/1/report/?inline=1");
  });
});

describe("consentimento na primeira leitura", () => {
  it('explica o envio e, em "Agora não", nada sai', async () => {
    const { api } = start({ [STATUS]: json(200, ON) });
    await edit();
    await read();

    const dialog = await screen.findByRole("dialog", { name: "Ler o laudo com IA?" });
    expect(dialog.textContent).toContain("Hermes");
    expect(dialog.textContent).toContain("OpenCode Go");
    expect(dialog.textContent).toContain("dados de saúde");
    await userEvent.click(within(dialog).getByRole("button", { name: "Agora não" }));

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(writes(api)).toEqual([]);
  });

  it('em "Aceitar e ler", grava os dois consentimentos e lê', async () => {
    const { api } = start({ [STATUS]: json(200, ON), [CONSENTS]: json(200, CONSENTED) });
    await edit();
    await read();
    const dialog = await screen.findByRole("dialog", { name: "Ler o laudo com IA?" });
    await userEvent.click(within(dialog).getByRole("button", { name: "Aceitar e ler" }));

    expect((await input(1, /^Marcador/)).value).toBe("Glicose em jejum");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(api.last("PUT", "/api/v1/ai/consents/")?.body).toEqual({ ai: true, health_ai: true });
    expect(writes(api)).toEqual(["PUT /api/v1/ai/consents/", `POST ${READ_PATH}`]);
  });

  it("se a gravação do aceite falhar, o diálogo diz e nada é lido", async () => {
    const { api } = start({
      [STATUS]: json(200, ON),
      [CONSENTS]: refusal(500, "server_error", "Algo deu errado."),
    });
    await edit();
    await read();
    const dialog = await screen.findByRole("dialog", { name: "Ler o laudo com IA?" });
    await userEvent.click(within(dialog).getByRole("button", { name: "Aceitar e ler" }));

    expect((await within(dialog).findByRole("alert")).textContent).toBe("Algo deu errado.");
    expect(api.last("POST", READ_PATH)).toBeUndefined();
  });

  it("um 403 da API leva ao diálogo", async () => {
    start({ [READ]: refusal(403, "ai_consent_required", "Falta o seu consentimento.") });
    await edit();
    await read();

    expect(await screen.findByRole("dialog", { name: "Ler o laudo com IA?" })).toBeDefined();
  });
});

describe("sugestões na tabela de revisão", () => {
  it("entram editáveis, em pt-BR, sem gravar nada (CA-10.11)", async () => {
    const { api } = start();
    const open = await edit();
    await read();

    expect((await input(1, /^Valor/)).value).toBe("92");
    expect((await input(2, /^Valor/)).value).toBe("210,5");
    expect((await input(2, /^Referência máxima/)).value).toBe("190");
    expect((await input(2, /^Referência mínima/)).value).toBe("");
    expect((await input(3, /^Valor/)).value).toBe("250000");
    expect((await input(4, /^Valor/)).value).toBe("inferior a 0,01");
    expect(within(open).getByLabelText<HTMLInputElement>(/^Laboratório/).value).toBe(
      "Laboratório Simulado",
    );
    expect(within(open).getByText(/4 resultados sugeridos/).textContent).toContain(
      "Nada foi salvo",
    );
    expect(writes(api)).toEqual([`POST ${READ_PATH}`]);
  });

  it("marca a linha a conferir com o motivo, até ela ser corrigida (CA-10.12)", async () => {
    const { api } = start({ [PATCH]: json(200, exam) });
    await edit();
    await read();

    const flagged = await result(4);
    expect(within(flagged).getByText("Conferir")).toBeDefined();
    expect(within(flagged).getByText("Valor não numérico")).toBeDefined();
    expect(flagged.getAttribute("aria-describedby")).toBeTruthy();
    expect(within(await result(1)).queryByText("Conferir")).toBeNull();

    await save();
    expect(within(flagged).getByText(/Digite um número/)).toBeDefined();
    expect(api.last("PATCH", "/api/v1/health/exams/1/")).toBeUndefined();

    const value = await input(4, /^Valor/);
    await userEvent.clear(value);
    await userEvent.type(value, "0,01");
    expect(within(flagged).queryByText("Conferir")).toBeNull();
    await save();

    await waitFor(() => {
      expect(api.last("PATCH", "/api/v1/health/exams/1/")).toBeDefined();
    });
    const body = api.last("PATCH", "/api/v1/health/exams/1/")?.body as {
      results: { marker: string; value: string }[];
      lab: string;
    };
    expect(body.lab).toBe("Laboratório Simulado");
    expect(body.results.map((item) => [item.marker, item.value])).toEqual([
      ["Glicose em jejum", "92"],
      ["Colesterol total", "210.5"],
      ["Plaquetas", "250000"],
      ["TSH", "0.01"],
    ]);
  });

  it("com linhas já digitadas, pergunta antes de substituir", async () => {
    start({ [EXAM]: json(200, typed) });
    const open = await edit();
    await read();

    const dialog = await screen.findByRole("dialog", { name: "Substituir os resultados?" });
    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));
    expect((await input(1, /^Marcador/)).value).toBe("Ureia");

    await read();
    const again = await screen.findByRole("dialog", { name: "Substituir os resultados?" });
    await userEvent.click(within(again).getByRole("button", { name: "Substituir" }));
    expect((await input(1, /^Marcador/)).value).toBe("Glicose em jejum");
    expect(within(open).queryByDisplayValue("Ureia")).toBeNull();
    // O que a pessoa já tinha preenchido fica, e a data diferente é apontada.
    expect(within(open).getByLabelText<HTMLInputElement>(/^Laboratório/).value).toBe(
      "Laboratório Central",
    );
    expect(within(open).getByText(/coleta no laudo: 10\/03\/2026/)).toBeDefined();
  });

  it("mostra o progresso enquanto lê", async () => {
    let answer: (response: Response) => void = () => undefined;
    start({
      [READ]: () =>
        new Promise<Response>((resolve) => {
          answer = resolve;
        }),
    });
    const open = await edit();
    await read();

    expect(await within(open).findByText("Lendo o laudo…")).toBeDefined();
    expect((await readButton()).hasAttribute("disabled")).toBe(true);
    answer(json(200, READING)());
    expect((await input(1, /^Marcador/)).value).toBe("Glicose em jejum");
    expect(within(open).queryByText("Lendo o laudo…")).toBeNull();
  });

  it.each([
    [429, "ai_daily_limit", "Você atingiu o limite de hoje; ele volta em 3 horas."],
    [504, "ai_provider_timeout", "Não foi possível ler este laudo; digite os valores."],
  ])("o erro %s aparece com a mensagem da API (CA-10.14)", async (status, code, detail) => {
    start({ [EXAM]: json(200, typed), [READ]: refusal(status, code, detail) });
    const open = await edit();
    await read();

    expect((await within(open).findByText(detail)).closest("[role=alert]")).not.toBeNull();
    expect((await input(1, /^Marcador/)).value).toBe("Ureia");
  });

  it("um laudo sem resultados não apaga o que foi digitado", async () => {
    start({ [EXAM]: json(200, typed), [READ]: json(200, { ...READING, results: [] }) });
    const open = await edit();
    await read();

    expect(await within(open).findByText(/Nenhum resultado foi encontrado/)).toBeDefined();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect((await input(1, /^Marcador/)).value).toBe("Ureia");
  });
});

const privacy = (status: object, routes: Parameters<typeof fakeApi>[0] = {}) =>
  start({ [STATUS]: json(200, status), ...routes }, "/configuracoes/privacidade");
const aiSwitch = () => screen.findByRole("switch", { name: "Usar inteligência artificial" });
const healthSwitch = () => screen.findByRole("switch", { name: "Ler laudos com IA" });

describe("/configuracoes/privacidade", () => {
  it("é alcançada pelas Configurações", async () => {
    start({}, "/configuracoes");
    await heading("Configurações");

    const link = screen.getByRole("link", { name: /^Privacidade/ });
    expect(link.getAttribute("href")).toBe("/configuracoes/privacidade");
  });

  it("liga o uso de IA e depois a leitura de laudos", async () => {
    const { api } = privacy(ON, { [CONSENTS]: json(200, { ...ON, ai_consented: true }) });
    await heading("Privacidade");
    expect((await healthSwitch()).hasAttribute("disabled")).toBe(true);
    expect(screen.getByText("Ative primeiro o uso de inteligência artificial.")).toBeDefined();

    await userEvent.click(await aiSwitch());
    await waitFor(async () => {
      expect((await aiSwitch()).getAttribute("aria-checked")).toBe("true");
    });
    expect(api.last("PUT", "/api/v1/ai/consents/")?.body).toEqual({ ai: true });

    api.on(CONSENTS, json(200, CONSENTED));
    await userEvent.click(await healthSwitch());
    await waitFor(async () => {
      expect((await healthSwitch()).getAttribute("aria-checked")).toBe("true");
    });
    expect(api.last("PUT", "/api/v1/ai/consents/")?.body).toEqual({ health_ai: true });
  });

  it("revogar o uso de IA desliga os dois na hora", async () => {
    const { api } = privacy(CONSENTED, { [CONSENTS]: json(200, ON) });
    await heading("Privacidade");

    await userEvent.click(await aiSwitch());

    await waitFor(async () => {
      expect((await healthSwitch()).getAttribute("aria-checked")).toBe("false");
    });
    expect(api.last("PUT", "/api/v1/ai/consents/")?.body).toEqual({ ai: false });
  });

  it("com o recurso desligado no servidor, explica e não deixa ligar", async () => {
    privacy(AI_OFF);
    await heading("Privacidade");

    expect((await aiSwitch()).hasAttribute("disabled")).toBe(true);
    expect((await healthSwitch()).hasAttribute("disabled")).toBe(true);
    expect(screen.getByText(/inteligência artificial está desligada neste SIGP/)).toBeDefined();
  });

  it("com o recurso desligado, o aceite dado ainda pode ser revogado", async () => {
    const off = { ...AI_OFF, ai_consented: true, health_ai_consented: true };
    const { api } = privacy(off, { [CONSENTS]: json(200, AI_OFF) });
    await heading("Privacidade");

    await userEvent.click(await healthSwitch());

    await waitFor(() => {
      expect(api.last("PUT", "/api/v1/ai/consents/")?.body).toEqual({ health_ai: false });
    });
  });

  it("se a gravação falhar, avisa", async () => {
    privacy(ON, { [CONSENTS]: refusal(500, "server_error", "Algo deu errado.") });
    await heading("Privacidade");

    await userEvent.click(await aiSwitch());

    expect((await screen.findByText("Algo deu errado.")).closest("[role=alert]")).not.toBeNull();
    expect((await aiSwitch()).getAttribute("aria-checked")).toBe("false");
  });

  it("mostra a potência média e deixa escolher alta (D-44)", async () => {
    const { api } = privacy(CONSENTED, {
      [PREFERENCES]: json(200, { ...CONSENTED, reasoning_effort: "high" }),
    });
    await heading("Privacidade");
    const select = await screen.findByLabelText<HTMLSelectElement>("Potência de raciocínio");
    expect(select.value).toBe("medium");
    expect(Array.from(select.options).map((option) => option.textContent)).toEqual([
      "Média",
      "Alta",
    ]);

    await userEvent.selectOptions(select, "high");
    await waitFor(() => {
      expect(api.last("PUT", "/api/v1/ai/preferences/")?.body).toEqual({
        reasoning_effort: "high",
      });
    });
    await waitFor(() => {
      expect(screen.getByLabelText<HTMLSelectElement>("Potência de raciocínio").value).toBe("high");
    });
  });

  it("não mostra a potência para o dono, que usa o Hermes pessoal", async () => {
    privacy({ ...CONSENTED, reasoning_effort: null, reasoning_efforts: [] });
    await heading("Privacidade");
    await aiSwitch();

    expect(screen.queryByLabelText("Potência de raciocínio")).toBeNull();
  });
});

describe("política de privacidade", () => {
  it("nomeia o Hermes, o OpenCode Go e a transferência internacional", async () => {
    fakeApi();
    renderAt("/privacidade");
    await heading("Política de privacidade");

    const section = screen.getByRole("region", { name: "Inteligência artificial" });
    for (const text of ["Hermes", "OpenCode Go", "dados de saúde", "fora do Brasil"]) {
      expect(section.textContent).toContain(text);
    }
  });
});
