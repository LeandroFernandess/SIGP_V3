/*
 * Configurações → Perfil e Seções (RF05, D-09): CA-05.2, CA-03.9 e CA-03.10.
 */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import {
  address,
  fakeApi,
  heading,
  json,
  profile,
  refusal,
  renderAt,
  sectionList,
  signedIn,
  USER,
} from "./fakeApi";

const SESSION = "GET /api/v1/auth/session/";
const LIST = "GET /api/v1/sections/";
const SAVE = "PUT /api/v1/sections/";
const ME = "GET /api/v1/me/";
const PATCH = "PATCH /api/v1/me/";
const impactUrl = (key: string) => `/api/v1/sections/${key}/impact/`;

const impact = (key: string, label: string, records = 0, files = 0, details: string[] = []) => ({
  key,
  label,
  has_data: records > 0 || files > 0,
  records,
  files,
  size_bytes: 0,
  details,
});

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

describe("/configuracoes", () => {
  it("leva a Perfil, Foto e tema, Seções, Segurança e Privacidade, com o código", async () => {
    fakeApi({ [SESSION]: json(200, signedIn) });
    renderAt("/configuracoes");

    await heading("Configurações");

    expect(within(screen.getByRole("tabpanel")).getByText("Código SIGP07")).toBeDefined();
    for (const [name, path] of [
      [/^Perfil/, "/configuracoes/perfil"],
      [/^Foto e tema/, "/configuracoes/foto-e-tema"],
      [/^Seções/, "/configuracoes/secoes"],
      [/^Segurança/, "/configuracoes/seguranca"],
      [/^Privacidade/, "/configuracoes/privacidade"],
    ] as const) {
      expect(screen.getByRole("link", { name }).getAttribute("href")).toBe(path);
    }
    expect(screen.queryByRole("switch")).toBeNull();
  });

  it.each(["/configuracoes/perfil", "/configuracoes/secoes"])(
    "%s mostra o código, sem campo para editá-lo, e volta às Configurações",
    async (path) => {
      fakeApi({ [SESSION]: json(200, signedIn) });
      renderAt(path);
      await within(await screen.findByRole("tabpanel")).findByText("Código SIGP07");
      await waitFor(() => {
        expect(screen.queryByText("Carregando")).toBeNull();
      });

      const values = [...document.querySelectorAll("input")].map((input) => input.value);
      expect(values).not.toContain("SIGP07");
      expect(screen.queryByRole("textbox", { name: /código/i })).toBeNull();
      await userEvent.click(
        within(screen.getByRole("main")).getByRole("link", { name: "Configurações" }),
      );
      expect(address()).toBe("/configuracoes");
    },
  );
});

describe("Perfil (CA-05.2)", () => {
  const open = (routes: Parameters<typeof fakeApi>[0] = {}) => {
    const api = fakeApi({ [SESSION]: json(200, signedIn), ...routes });
    renderAt("/configuracoes/perfil");
    return api;
  };
  const name = () => screen.findByLabelText<HTMLInputElement>(/^Nome completo/);
  const email = () => screen.getByLabelText<HTMLInputElement>(/^E-mail/);
  const password = () => screen.queryByLabelText(/^Senha atual/);
  const save = () => userEvent.click(screen.getByRole("button", { name: "Salvar" }));

  it("preenche nome e e-mail e mostra o código só como texto", async () => {
    open();

    expect((await name()).value).toBe("Ana Beatriz");
    expect(email().value).toBe("ana@example.com");
    expect(within(screen.getByRole("tabpanel")).getByText("Código SIGP07")).toBeDefined();
    expect(screen.queryByDisplayValue("SIGP07")).toBeNull();
    expect(password()).toBeNull();
  });

  it("salva o nome sem senha, sem enviar o código, e atualiza a sessão", async () => {
    const api = open({ [PATCH]: json(200, { ...profile, full_name: "Ana B." }) });
    await userEvent.clear(await name());
    await userEvent.type(await name(), "  Ana B.  ");
    api.on(SESSION, json(200, { ...signedIn, user: { ...USER, full_name: "Ana B." } }));

    await save();

    expect(await screen.findByText("Perfil atualizado.")).toBeDefined();
    const call = api.last("PATCH", "/api/v1/me/");
    expect(call?.body).toEqual({ full_name: "  Ana B.  ", email: "ana@example.com" });
    expect(call?.body).not.toHaveProperty("code");
    expect(call?.headers.get("X-CSRFToken")).toBe("abc123");
    expect((await name()).value).toBe("Ana B.");
    await waitFor(() => {
      expect(screen.getAllByText("Ana B.", { exact: true }).length).toBeGreaterThan(0);
    });
  });

  it("pede a senha atual quando o e-mail muda numa conta com senha", async () => {
    const api = open({ [PATCH]: json(200, { ...profile, email: "nova@example.com" }) });
    await name();
    await userEvent.clear(email());
    await userEvent.type(email(), "nova@example.com");

    await userEvent.type(screen.getByLabelText(/^Senha atual/), "minha senha");
    await save();

    expect(await screen.findByText("Perfil atualizado.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/me/")?.body).toEqual({
      full_name: "Ana Beatriz",
      email: "nova@example.com",
      current_password: "minha senha",
    });
    expect(password()).toBeNull();
    expect(email().value).toBe("nova@example.com");
  });

  it("conta sem senha troca o e-mail sem senha", async () => {
    const api = fakeApi({
      [SESSION]: json(200, { ...signedIn, has_password: false }),
      [PATCH]: json(200, { ...profile, email: "nova@example.com" }),
    });
    renderAt("/configuracoes/perfil");
    await name();
    await userEvent.clear(email());
    await userEvent.type(email(), "nova@example.com");
    expect(password()).toBeNull();

    await save();

    expect(await screen.findByText("Perfil atualizado.")).toBeDefined();
    expect(api.last("PATCH", "/api/v1/me/")?.body).toEqual({
      full_name: "Ana Beatriz",
      email: "nova@example.com",
    });
  });

  it("mostra o erro no campo e leva o foco a ele", async () => {
    open({
      [PATCH]: refusal(400, "validation_error", "Verifique os campos informados.", {
        current_password: ["Senha atual incorreta."],
      }),
    });
    await name();
    await userEvent.clear(email());
    await userEvent.type(email(), "nova@example.com");

    await save();

    expect(await screen.findByText("Senha atual incorreta.")).toBeDefined();
    const field = screen.getByLabelText(/^Senha atual/);
    expect(field.getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(field);
    expect(screen.queryByText("Perfil atualizado.")).toBeNull();
  });

  it("se a API pedir a senha mesmo sem o campo na tela, ele aparece com o erro", async () => {
    fakeApi({
      [SESSION]: json(200, { ...signedIn, has_password: false }),
      [PATCH]: refusal(400, "validation_error", "Verifique os campos informados.", {
        current_password: ["Senha atual incorreta."],
      }),
    });
    renderAt("/configuracoes/perfil");
    await name();
    await userEvent.clear(email());
    await userEvent.type(email(), "nova@example.com");

    await save();

    expect(await screen.findByText("Senha atual incorreta.")).toBeDefined();
    expect(password()).not.toBeNull();
  });

  it("mostra o erro geral", async () => {
    open({ [PATCH]: refusal(429, "too_many_attempts", "Muitas tentativas.") });
    await name();

    await save();

    expect(await screen.findByText("Muitas tentativas.")).toBeDefined();
  });

  it("se o perfil não carregar, permite tentar de novo", async () => {
    const api = open({ [ME]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    expect(screen.queryByRole("button", { name: "Salvar" })).toBeNull();

    api.on(ME, json(200, profile));
    await userEvent.click(retry);

    expect((await name()).value).toBe("Ana Beatriz");
  });
});

describe("Seções (J8, D-09)", () => {
  const open = (enabled: string[], routes: Parameters<typeof fakeApi>[0] = {}) => {
    const api = fakeApi({
      [SESSION]: json(200, signedIn),
      [LIST]: json(200, sectionList(enabled)),
      ...routes,
    });
    renderAt("/configuracoes/secoes");
    return api;
  };
  const toggle = (name: string) => screen.findByRole("switch", { name });
  const checked = async (name: string) => (await toggle(name)).getAttribute("aria-checked");
  const withTasks = {
    [`GET ${impactUrl("todos")}`]: json(
      200,
      impact("todos", "Lista de tarefas", 37, 0, ["37 tarefas"]),
    ),
  };

  it("lista as seções disponíveis com o estado de cada uma", async () => {
    open(["todos"]);

    expect(await checked("Lista de tarefas")).toBe("true");
    expect(await checked("Compras")).toBe("false");
    expect(screen.getAllByRole("switch")).toHaveLength(11);
    expect(screen.queryByRole("switch", { name: "Configurações" })).toBeNull();
  });

  it("ligar envia o conjunto completo e a sidebar acompanha", async () => {
    const api = open(["reminders"], { [SAVE]: json(200, sectionList(["shopping", "reminders"])) });

    await userEvent.click(await toggle("Compras"));

    expect(await screen.findByText("Seção Compras ativada.")).toBeDefined();
    expect(await checked("Compras")).toBe("true");
    expect(api.last("PUT", "/api/v1/sections/")?.body).toEqual({
      enabled: ["shopping", "reminders"],
    });
    expect(screen.getByRole("link", { name: "Compras", hidden: true })).toBeDefined();
  });

  it("desligar uma seção sem dados não abre modal (CA-03.10)", async () => {
    const api = open(["shopping", "todos"], {
      [`GET ${impactUrl("shopping")}`]: json(200, impact("shopping", "Compras")),
      [SAVE]: json(200, sectionList(["todos"])),
    });

    await userEvent.click(await toggle("Compras"));

    expect(await screen.findByText("Seção Compras desativada.")).toBeDefined();
    expect(screen.queryByRole("dialog", { name: /Desativar/ })).toBeNull();
    expect(api.last("PUT", "/api/v1/sections/")?.body).toEqual({ enabled: ["todos"] });
    expect(screen.queryByRole("link", { name: "Compras", hidden: true })).toBeNull();
  });

  it("com dados, mostra as contagens e só libera depois do nome (CA-03.9)", async () => {
    const api = open(["shopping", "todos"], {
      ...withTasks,
      [SAVE]: json(200, sectionList(["shopping"])),
    });

    await userEvent.click(await toggle("Lista de tarefas"));

    const dialog = await screen.findByRole("dialog", { name: "Desativar Lista de tarefas?" });
    expect(within(dialog).getByText("37 tarefas")).toBeDefined();
    expect(dialog.textContent).toContain("Não há como desfazer");
    expect(dialog.textContent).toMatch(/backup/i);
    const confirm = within(dialog).getByRole<HTMLButtonElement>("button", {
      name: "Apagar e desativar",
    });
    expect(confirm.disabled).toBe(true);
    const field = within(dialog).getByLabelText('Digite "Lista de tarefas" para confirmar');
    await userEvent.type(field, "lista de tarefas");
    expect(confirm.disabled).toBe(true);
    expect(api.last("PUT", "/api/v1/sections/")).toBeUndefined();
    await userEvent.clear(field);
    await userEvent.type(field, "Lista de tarefas");
    await userEvent.click(confirm);

    expect(await screen.findByText("Seção Lista de tarefas desativada.")).toBeDefined();
    expect(screen.queryByRole("dialog", { name: /Desativar/ })).toBeNull();
    expect(api.last("PUT", "/api/v1/sections/")?.body).toEqual({
      enabled: ["shopping"],
      confirm_delete: ["todos"],
    });
  });

  it("cancelar não envia nada e a seção continua ligada", async () => {
    const api = open(["todos"], withTasks);
    await userEvent.click(await toggle("Lista de tarefas"));
    const dialog = await screen.findByRole("dialog", { name: /Desativar/ });

    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));

    expect(screen.queryByRole("dialog", { name: /Desativar/ })).toBeNull();
    expect(api.last("PUT", "/api/v1/sections/")).toBeUndefined();
    expect(await checked("Lista de tarefas")).toBe("true");
    expect(document.activeElement).toBe(await toggle("Lista de tarefas"));
  });

  it("se a exclusão falhar, o erro aparece no modal", async () => {
    open(["todos"], { ...withTasks, [SAVE]: refusal(500, "server_error", "Erro interno.") });
    await userEvent.click(await toggle("Lista de tarefas"));
    const dialog = await screen.findByRole("dialog", { name: /Desativar/ });
    await userEvent.type(within(dialog).getByRole("textbox"), "Lista de tarefas");

    await userEvent.click(within(dialog).getByRole("button", { name: "Apagar e desativar" }));

    expect(await within(dialog).findByText("Erro interno.")).toBeDefined();
    expect(await checked("Lista de tarefas")).toBe("true");
  });

  it("se surgirem dados depois da checagem, abre o modal em vez de apagar", async () => {
    let asked = 0;
    const api = open(["todos"], {
      [`GET ${impactUrl("todos")}`]: () =>
        json(200, impact("todos", "Lista de tarefas", asked++, 0, ["1 tarefa"]))(),
      [SAVE]: refusal(400, "confirm_delete_required", "Confirme a exclusão."),
    });

    await userEvent.click(await toggle("Lista de tarefas"));

    const dialog = await screen.findByRole("dialog", { name: /Desativar/ });
    expect(within(dialog).getByText("1 tarefa")).toBeDefined();
    expect(api.last("PUT", "/api/v1/sections/")?.body).toEqual({ enabled: [] });
  });

  it("se a checagem falhar, avisa e não desliga", async () => {
    const api = open(["todos"], {
      [`GET ${impactUrl("todos")}`]: refusal(500, "server_error", "Erro interno."),
    });

    await userEvent.click(await toggle("Lista de tarefas"));

    expect(await screen.findByText("Erro interno.")).toBeDefined();
    expect(api.last("PUT", "/api/v1/sections/")).toBeUndefined();
    expect(await checked("Lista de tarefas")).toBe("true");
  });

  it("se o catálogo não carregar, permite tentar de novo", async () => {
    const api = open([], { [LIST]: refusal(500, "server_error", "Erro interno.") });
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    api.on(LIST, json(200, sectionList()));

    await userEvent.click(retry);

    expect(await toggle("Compras")).toBeDefined();
    expect(await heading("Seções")).toBeDefined();
  });
});
