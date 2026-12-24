/*
 * Guias internas com o app inteiro (RF18): sidebar, barra, atalhos, endereço,
 * formulários, sessão, seção desativada e dados entre guias.
 * CA-18.2 a CA-18.8 no jsdom; o navegador de verdade fica no E2E.
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "../lib/api";
import {
  address,
  fakeApi,
  json,
  noContent,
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
const PATCH = "PATCH /api/v1/me/";
const ME = "GET /api/v1/me/";
const LOGIN = "POST /api/v1/auth/login/";
const LOGOUT = "POST /api/v1/auth/logout/";

const ENABLED = ["shopping", "todos", "health", "vault"];

beforeEach(() => {
  document.cookie = "csrftoken=abc123";
});

function start(path = "/", routes: Parameters<typeof fakeApi>[0] = {}) {
  const fake = fakeApi({
    [SESSION]: json(200, signedIn),
    [LIST]: json(200, sectionList(ENABLED)),
    ...routes,
  });
  const view = renderAt(path);
  return { ...view, fake };
}

/** Rótulos das guias, na ordem da barra. */
const tabs = () => screen.getAllByRole("tab").map((tab) => tab.textContent);
const selected = () => screen.getByRole("tab", { selected: true }).textContent;
/** O painel visível; os outros estão `hidden`. */
const panel = () => screen.getByRole("tabpanel");
const title = (name: string | RegExp) =>
  waitFor(() => within(panel()).getByRole("heading", { level: 1, name }));

const sidebarLink = (name: string) =>
  within(screen.getByRole("navigation", { name: "Principal", hidden: true })).getByRole("link", {
    name,
    hidden: true,
  });
const loaded = () => screen.findByRole("link", { name: "Senhas", hidden: true });

const clickMenu = (name: string) => userEvent.click(sidebarLink(name));
const ctrlClick = (name: string) => {
  fireEvent.click(sidebarLink(name), { ctrlKey: true });
};
const middleClick = (name: string) => {
  fireEvent(sidebarLink(name), new MouseEvent("auxclick", { bubbles: true, button: 1 }));
};
const newTab = () => userEvent.click(screen.getByRole("button", { name: "Nova guia" }));
const selectTab = (name: string, index = 0) =>
  userEvent.click(screen.getAllByRole("tab", { name })[index] as HTMLElement);
/** Atalho como o navegador o entrega: pela posição da tecla. */
const shortcut = (code: string, extra: KeyboardEventInit = {}) =>
  fireEvent.keyDown(document.activeElement ?? document.body, { code, altKey: true, ...extra });

const nameField = () => within(panel()).getByLabelText<HTMLInputElement>(/^Nome completo/);
/** Abre Perfil na guia ativa e espera o formulário. */
async function openProfile() {
  await clickMenu("Configurações");
  await userEvent.click(await within(panel()).findByRole("link", { name: /^Perfil/ }));
  await within(panel()).findByLabelText(/^Nome completo/);
}
const confirmDialog = () => screen.queryByRole("dialog", { name: "Fechar a guia?" });

describe("barra e sidebar (RF18.1, RF18.2, RF18.13)", () => {
  it("começa no Início, com painel ligado à guia", async () => {
    start();
    await title("Olá, Ana Beatriz!");

    expect(tabs()).toEqual(["Início"]);
    const tab = screen.getByRole("tab", { name: "Início" });
    expect(tab.getAttribute("aria-controls")).toBe(panel().id);
    expect(panel().getAttribute("aria-labelledby")).toBe(tab.id);
    expect(panel().closest("main")?.id).toBe("conteudo");
    // Só o Início: não há o que fechar.
    expect(screen.queryByTestId("close-t1")).toBeNull();
  });

  it("o clique abre na guia ativa; o endereço e o título acompanham", async () => {
    start();
    await loaded();

    await clickMenu("Senhas");

    expect(await title("Senhas")).toBeDefined();
    expect(tabs()).toEqual(["Senhas"]);
    expect(address()).toBe("/senhas");
    expect(document.title).toBe("Senhas — SIGP");
    expect(sidebarLink("Senhas").getAttribute("aria-current")).toBe("page");
    expect(sidebarLink("Senhas").getAttribute("href")).toBe("/senhas");
  });

  it.each([
    ["Ctrl+clique", ctrlClick],
    ["Cmd+clique", (name: string) => fireEvent.click(sidebarLink(name), { metaKey: true })],
    ["clique do meio", middleClick],
  ])("%s abre numa guia nova", async (_, gesture) => {
    start();
    await loaded();

    act(() => {
      gesture("Senhas");
    });

    expect(await title("Senhas")).toBeDefined();
    expect(tabs()).toEqual(["Início", "Senhas"]);
    expect(address()).toBe("/senhas");
  });

  it("o navegador mantém o Shift+clique, e o botão direito não abre guia", async () => {
    start();
    await loaded();

    const shift = new MouseEvent("click", { bubbles: true, cancelable: true, shiftKey: true });
    const right = new MouseEvent("auxclick", { bubbles: true, cancelable: true, button: 2 });
    fireEvent(sidebarLink("Senhas"), right);
    // Sem impedir o padrão, o jsdom tentaria navegar de verdade.
    let prevented = true;
    const stop = (event: Event) => {
      prevented = event.defaultPrevented;
      event.preventDefault();
    };
    document.addEventListener("click", stop, { once: true });
    fireEvent(sidebarLink("Senhas"), shift);

    expect(prevented).toBe(false);
    expect(right.defaultPrevented).toBe(false);
    expect(tabs()).toEqual(["Início"]);
  });

  it("seção já aberta é focada em vez de duplicada", async () => {
    start();
    await loaded();
    ctrlClick("Senhas");
    ctrlClick("Lista de tarefas");
    expect(tabs()).toEqual(["Início", "Senhas", "Lista de tarefas"]);

    await clickMenu("Senhas");
    expect(selected()).toBe("Senhas");
    middleClick("Lista de tarefas");

    await waitFor(() => {
      expect(selected()).toBe("Lista de tarefas");
    });
    expect(tabs()).toHaveLength(3);
    expect(address()).toBe("/tarefas");
  });

  it('o "+" abre uma guia nova no Início, e a 9ª não abre, com aviso (CA-18.4)', async () => {
    start();
    await loaded();
    for (let i = 0; i < 7; i++) await newTab();
    expect(tabs()).toHaveLength(8);

    await newTab();

    expect(tabs()).toHaveLength(8);
    expect(await screen.findByText("Limite de 8 guias. Feche uma para abrir outra.")).toBeDefined();
    ctrlClick("Senhas");
    expect(tabs()).toHaveLength(8);
  });

  it("a última guia fora do Início volta ao Início ao ser fechada (RF18.6)", async () => {
    start("/");
    await loaded();
    await clickMenu("Senhas");

    await userEvent.click(screen.getByTestId("close-t1"));

    expect(await title("Olá, Ana Beatriz!")).toBeDefined();
    expect(tabs()).toEqual(["Início"]);
    expect(address()).toBe("/");
  });
});

describe("teclado (RF18.10, CA-18.8)", () => {
  it("setas mudam de guia, e Alt+W fecha a ativa com o foco na barra", async () => {
    start();
    await loaded();
    ctrlClick("Senhas");
    ctrlClick("Lista de tarefas");
    screen.getByRole("tab", { name: "Lista de tarefas" }).focus();

    await userEvent.keyboard("{ArrowLeft}");
    expect(selected()).toBe("Senhas");
    expect(address()).toBe("/senhas");
    await userEvent.keyboard("{Enter}");
    expect(selected()).toBe("Senhas");
    shortcut("KeyW");

    expect(tabs()).toEqual(["Início", "Lista de tarefas"]);
    await waitFor(() => {
      expect(document.activeElement).toBe(screen.getByRole("tab", { name: "Lista de tarefas" }));
    });
  });

  it("Alt+T abre, Alt+1…8 selecionam e Alt+W fecha", async () => {
    start();
    await loaded();
    ctrlClick("Senhas");

    shortcut("KeyT", { key: "†" });
    expect(tabs()).toEqual(["Início", "Senhas", "Início"]);
    shortcut("Digit2");
    expect(selected()).toBe("Senhas");
    shortcut("Digit8");
    expect(selected()).toBe("Senhas");
    shortcut("Digit1");
    expect(selected()).toBe("Início");
    shortcut("Digit2");
    shortcut("KeyW");
    expect(tabs()).toEqual(["Início", "Início"]);
  });

  const tab = (name: string, index = 0) =>
    screen.getAllByRole("tab", { name })[index] as HTMLElement;
  /** O foco está no botão da guia ativa, o único que o Tab alcança na barra. */
  const expectFocusOnActive = (name: string, index = 0) => {
    const button = tab(name, index);
    expect(document.activeElement).toBe(button);
    expect(button.getAttribute("aria-selected")).toBe("true");
    expect(button.getAttribute("tabindex")).toBe("0");
  };

  it("com o foco na barra, o atalho o leva à guia ativada, e Enter não volta atrás", async () => {
    start();
    await loaded();
    ctrlClick("Lista de tarefas");
    tab("Lista de tarefas").focus();

    shortcut("Digit1");

    expectFocusOnActive("Início");
    await userEvent.keyboard("{Enter}");
    expect(selected()).toBe("Início");
  });

  it("com o foco num campo da guia, o atalho não o deixa no body", async () => {
    start();
    await loaded();
    ctrlClick("Senhas");
    await openProfile();
    nameField().focus();

    shortcut("Digit1");
    expectFocusOnActive("Início");

    shortcut("Digit2");
    expectFocusOnActive("Perfil");

    nameField().focus();
    shortcut("KeyT");
    expectFocusOnActive("Início", 1);
  });

  it.each([
    ["sem alterações", ""],
    ["com confirmação", "!"],
  ])("Alt+W num campo, %s, leva o foco à guia que ficou", async (_, typed) => {
    start();
    await loaded();
    ctrlClick("Senhas");
    await openProfile();
    if (typed) await userEvent.type(nameField(), typed);
    nameField().focus();

    shortcut("KeyW");
    if (typed) await userEvent.click(screen.getByRole("button", { name: "Fechar mesmo assim" }));

    expectFocusOnActive("Início");
  });

  it("um atalho que não muda de guia deixa o foco onde está", async () => {
    start();
    await loaded();
    await openProfile();
    const field = nameField();
    field.focus();

    shortcut("Digit1");
    shortcut("Digit5");

    expect(document.activeElement).toBe(field);
  });

  it("não captura Ctrl/Cmd+T e W, AltGr, repetição nem teclas sem Alt", async () => {
    start();
    await loaded();
    const events: KeyboardEventInit[] = [
      { code: "KeyT", ctrlKey: true },
      { code: "KeyW", metaKey: true },
      { code: "KeyT", altKey: true, ctrlKey: true },
      { code: "KeyT", altKey: true, metaKey: true },
      { code: "KeyT", altKey: true, shiftKey: true },
      { code: "KeyT", altKey: true, repeat: true },
      { code: "KeyT", altKey: true, modifierAltGraph: true },
      { code: "KeyT" },
      { code: "Digit9", altKey: true },
      { code: "KeyQ", altKey: true },
    ];

    for (const init of events) {
      expect(fireEvent.keyDown(document.body, init)).toBe(true);
    }

    expect(tabs()).toEqual(["Início"]);
    expect(shortcut("KeyT")).toBe(false);
  });

  it("com um diálogo aberto, os atalhos não agem", async () => {
    start();
    await loaded();
    await openProfile();
    await userEvent.type(nameField(), "!");
    shortcut("KeyW");
    expect(confirmDialog()).not.toBeNull();

    shortcut("KeyT");

    expect(tabs()).toEqual(["Perfil"]);
  });
});

describe("cada guia guarda o seu estado (RF18.3)", () => {
  it("o que foi digitado continua lá depois de trocar de guia (CA-18.2)", async () => {
    start();
    await loaded();
    await openProfile();
    await userEvent.type(nameField(), " Souza");

    ctrlClick("Senhas");
    await title("Senhas");
    await selectTab("Perfil");

    expect(nameField().value).toBe("Ana Beatriz Souza");
    expect(document.title).toBe("Perfil — SIGP");
  });

  it("cada guia tem a própria rolagem", async () => {
    let y = 0;
    vi.spyOn(window, "scrollY", "get").mockImplementation(() => y);
    const scrollTo = vi.spyOn(window, "scrollTo").mockImplementation((_: unknown, top?: number) => {
      y = top ?? 0;
    });
    start();
    await loaded();
    const scroll = (to: number) => {
      y = to;
      fireEvent.scroll(window);
    };

    scroll(120);
    ctrlClick("Senhas");
    expect(scrollTo).toHaveBeenLastCalledWith(0, 0);
    scroll(40);
    await selectTab("Início");
    expect(scrollTo).toHaveBeenLastCalledWith(0, 120);
    await selectTab("Senhas");
    expect(scrollTo).toHaveBeenLastCalledWith(0, 40);
  });

  it("uma guia oculta não troca o título do navegador", async () => {
    start("/", { [ME]: json(200, profile) });
    await loaded();
    await openProfile();
    ctrlClick("Senhas");
    await title("Senhas");

    // O perfil de outra guia recarrega enquanto ela está oculta.
    await act(async () => {
      await Promise.resolve();
    });

    expect(document.title).toBe("Senhas — SIGP");
  });
});

describe("formulário alterado (RF18.6, CA-18.3)", () => {
  async function dirtyProfile() {
    const view = start();
    await loaded();
    ctrlClick("Configurações");
    await userEvent.click(await within(panel()).findByRole("link", { name: /^Perfil/ }));
    await within(panel()).findByLabelText(/^Nome completo/);
    await userEvent.type(nameField(), " Souza");
    return view;
  }

  it.each([
    ["o X da guia", () => userEvent.click(screen.getByTestId("close-t2"))],
    [
      "Delete",
      async () => {
        screen.getByRole("tab", { name: "Perfil" }).focus();
        await userEvent.keyboard("{Delete}");
      },
    ],
    [
      "Alt+W",
      () => {
        shortcut("KeyW");
        return Promise.resolve();
      },
    ],
    [
      "o botão do celular",
      () => userEvent.click(screen.getByRole("button", { name: "Fechar guia Perfil" })),
    ],
  ])("%s pede confirmação; Cancelar mantém a guia", async (_, close) => {
    await dirtyProfile();

    await close();

    const dialog = await screen.findByRole("dialog", { name: "Fechar a guia?" });
    expect(dialog.textContent).toContain("Perfil");
    await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));
    expect(confirmDialog()).toBeNull();
    expect(tabs()).toEqual(["Início", "Perfil"]);
    expect(nameField().value).toBe("Ana Beatriz Souza");
  });

  it('"Fechar mesmo assim" fecha e leva o foco à guia que ficou', async () => {
    await dirtyProfile();
    screen.getByRole("tab", { name: "Perfil" }).focus();
    await userEvent.keyboard("{Delete}");

    await userEvent.click(screen.getByRole("button", { name: "Fechar mesmo assim" }));

    expect(tabs()).toEqual(["Início"]);
    expect(document.activeElement).toBe(screen.getByRole("tab", { name: "Início" }));
    expect(address()).toBe("/");
  });

  it("a confirmação fala da guia pedida, mesmo sem ser a ativa", async () => {
    await dirtyProfile();
    await selectTab("Início");

    await userEvent.click(screen.getByTestId("close-t2"));
    await userEvent.click(screen.getByRole("button", { name: "Fechar mesmo assim" }));

    expect(tabs()).toEqual(["Início"]);
  });

  it("voltar o valor carregado deixa de estar alterado", async () => {
    await dirtyProfile();
    await userEvent.type(nameField(), "{Backspace>6}");

    await userEvent.click(screen.getByTestId("close-t2"));

    expect(confirmDialog()).toBeNull();
    expect(tabs()).toEqual(["Início"]);
  });

  it("salvar deixa de estar alterado", async () => {
    const { fake } = await dirtyProfile();
    const saved = { ...profile, full_name: "Ana Beatriz Souza" };
    fake.on(PATCH, json(200, saved));
    fake.on(ME, json(200, saved));

    await userEvent.click(within(panel()).getByRole("button", { name: "Salvar" }));
    await within(panel()).findByText("Perfil atualizado.");
    await userEvent.click(screen.getByTestId("close-t2"));

    expect(confirmDialog()).toBeNull();
    expect(tabs()).toEqual(["Início"]);
  });

  it("a senha digitada em Segurança também pede confirmação", async () => {
    start("/configuracoes/seguranca", {
      [SESSION]: json(200, { ...signedIn, has_password: false, reauth_recent: true }),
      "GET /_allauth/browser/v1/account/providers": json(200, { data: [] }),
    });
    const field = await screen.findByLabelText(/^Nova senha/);
    await userEvent.click(screen.getByTestId("close-t2"));
    expect(confirmDialog()).toBeNull();
    ctrlClick("Configurações");
    await userEvent.click(await within(panel()).findByRole("link", { name: /^Segurança/ }));
    expect(field).not.toBeNull();

    await userEvent.type(await within(panel()).findByLabelText(/^Nova senha/), "abc");
    shortcut("KeyW");

    expect(confirmDialog()).not.toBeNull();
  });
});

describe("endereço e histórico (RF18.4, RF18.8)", () => {
  it("voltar e avançar do navegador valem só para a guia ativa (CA-18.5)", async () => {
    start();
    await loaded();
    await openProfile();
    ctrlClick("Configurações");
    await userEvent.click(await within(panel()).findByRole("link", { name: /^Seções/ }));
    await title("Seções");
    expect(tabs()).toEqual(["Perfil", "Seções"]);

    act(() => {
      window.history.back();
    });

    expect(await title("Configurações")).toBeDefined();
    expect(tabs()).toEqual(["Perfil", "Configurações"]);
    await waitFor(() => {
      expect(address()).toBe("/configuracoes");
    });

    act(() => {
      window.history.forward();
    });
    expect(await title("Seções")).toBeDefined();
    expect(tabs()).toEqual(["Perfil", "Seções"]);
  });

  it("sem histórico na guia ativa, voltar não mexe em nenhuma", async () => {
    start();
    await loaded();
    await openProfile();
    ctrlClick("Senhas");
    await title("Senhas");

    act(() => {
      window.history.back();
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });

    expect(tabs()).toEqual(["Perfil", "Senhas"]);
    expect(selected()).toBe("Senhas");
    expect(address()).toBe("/senhas");
  });

  /** Anda no histórico do navegador e espera as travessias (e a que o desfaz). */
  const traverse = async (delta: number) => {
    act(() => {
      window.history.go(delta);
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 50));
    });
  };
  const browserEntry = () => [address(), window.history.state as unknown];

  /** Guia Senhas que navegou para Configurações, ao lado da guia Início. */
  async function historyInSecondTab() {
    start();
    await loaded();
    ctrlClick("Senhas");
    await title("Senhas");
    await clickMenu("Configurações");
    await title("Configurações");
  }

  it("voltar numa guia sem histórico não consome a entrada de outra", async () => {
    await historyInSecondTab();
    await selectTab("Início");
    const before = browserEntry();

    await traverse(-1);

    expect(selected()).toBe("Início");
    expect(browserEntry()).toEqual(before);
    await selectTab("Configurações");
    await traverse(-1);
    expect(await title("Senhas")).toBeDefined();
    expect(address()).toBe("/senhas");
  });

  it("avançar numa guia sem passo à frente também não consome", async () => {
    await historyInSecondTab();
    await traverse(-1);
    await title("Senhas");
    await selectTab("Início");
    const before = browserEntry();

    await traverse(1);

    expect(selected()).toBe("Início");
    expect(browserEntry()).toEqual(before);
    await selectTab("Senhas");
    await traverse(1);
    expect(await title("Configurações")).toBeDefined();
    expect(address()).toBe("/configuracoes");
  });

  it("um salto de várias entradas anda um passo na guia e no navegador", async () => {
    await historyInSecondTab();
    await userEvent.click(within(panel()).getByRole("link", { name: /^Perfil/ }));
    await title("Perfil");
    const { sigp } = window.history.state as { sigp: number };

    await traverse(-2);

    expect(await title("Configurações")).toBeDefined();
    // Sobrou exatamente um passo, para a guia e para o navegador.
    expect(window.history.state).toEqual({ sigp: sigp - 1 });
    await traverse(-1);
    expect(await title("Senhas")).toBeDefined();
    await traverse(2);
    expect(await title("Configurações")).toBeDefined();
  });

  it("um segundo voltar antes da correção também é desfeito", async () => {
    await historyInSecondTab();
    await userEvent.click(within(panel()).getByRole("link", { name: /^Perfil/ }));
    await title("Perfil");
    await selectTab("Início");
    const before = browserEntry();

    // Na fase de captura, o segundo entra na fila antes da correção do primeiro.
    const again = () => {
      window.history.back();
    };
    window.addEventListener("popstate", again, { capture: true, once: true });

    await traverse(-1);

    expect(browserEntry()).toEqual(before);
    expect(selected()).toBe("Início");
    await selectTab("Perfil");
    await traverse(-1);
    expect(await title("Configurações")).toBeDefined();
  });

  it("voltar para uma entrada anterior às guias não sai delas", async () => {
    window.history.replaceState(null, "", "/entrar");
    window.history.pushState(null, "", "/x");
    start();
    await loaded();

    act(() => {
      window.history.back();
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });

    expect(screen.getByRole("tablist")).toBeDefined();
    expect(address()).toBe("/");
  });

  it("depois de entrar de novo, voltar continua voltando na guia", async () => {
    const { fake } = start();
    await loaded();
    // Três entradas no histórico antes de a sessão acabar.
    await openProfile();
    fake.on(SESSION, json(200, { ...signedIn, user: null }));
    fake.on("GET /api/v1/qualquer/", refusal(401, "not_authenticated", "x"));
    await act(async () => {
      await api.get("/api/v1/qualquer/" as never).catch(() => undefined);
    });
    fake.on(LOGIN, json(200, signedIn));
    fake.on(SESSION, json(200, signedIn));
    await userEvent.type(await screen.findByLabelText(/^Usuário/), "sigp07");
    await userEvent.type(screen.getByLabelText(/^Senha/), "uma-senha");
    await userEvent.click(screen.getByRole("button", { name: "Entrar" }));
    await title("Perfil");
    // Uma tela nova na guia, depois do novo login.
    await userEvent.click(within(panel()).getByRole("link", { name: "Configurações" }));
    await title("Configurações");

    act(() => {
      window.history.back();
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });
    // A guia restaurada começa sem histórico próprio além da tela nova.
    expect(await title("Perfil")).toBeDefined();

    // Mais um passo cai numa entrada de antes do login: nada anda para a frente.
    act(() => {
      window.history.back();
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });

    expect(within(panel()).getByRole("heading", { level: 1 }).textContent).toBe("Perfil");
    expect(address()).toBe("/configuracoes/perfil");
  });

  it("o endereço de uma tela privada sem guias salvas abre o Início e ela (RF18.1)", async () => {
    start("/tarefas");

    await title("Lista de tarefas");

    expect(tabs()).toEqual(["Início", "Lista de tarefas"]);
    expect(selected()).toBe("Lista de tarefas");
    expect(address()).toBe("/tarefas");
  });

  it("recarregar restaura as guias, a ordem e a ativa", async () => {
    const first = start();
    await loaded();
    ctrlClick("Senhas");
    ctrlClick("Lista de tarefas");
    await selectTab("Senhas");
    first.unmount();

    renderAt(address());

    await title("Senhas");
    await loaded();
    expect(tabs()).toEqual(["Início", "Senhas", "Lista de tarefas"]);
    expect(selected()).toBe("Senhas");
  });

  it.each([
    "/configuracoes/../../entrar",
    "/configuracoes/%2e%2e/%2e%2e/entrar",
    String.raw`/configuracoes/\..\..\entrar`,
  ])("uma guia salva em %j não leva para fora do app", async (path) => {
    sessionStorage.setItem(
      "sigp_tabs_v1",
      JSON.stringify({
        version: 1,
        owner: USER.code,
        tabs: [
          { id: "t1", path: "/" },
          { id: "t2", path: "/senhas" },
          { id: "t3", path },
        ],
        activeId: "t2",
      }),
    );

    start("/senhas");
    await title("Senhas");
    await loaded();

    expect(tabs()).toEqual(["Início", "Senhas"]);
    for (const tab of screen.getAllByRole("tab")) await userEvent.click(tab);
    expect(screen.getByRole("tablist")).toBeDefined();
    expect(address()).toBe("/senhas");
  });

  it.each(["/Tarefas", "/TAREFAS/"])("%s é a mesma tela, como no roteador", async (path) => {
    start(path);

    await title("Lista de tarefas");

    expect(tabs()).toEqual(["Início", "Lista de tarefas"]);
  });

  it("telas públicas digitadas no endereço ficam fora das guias", async () => {
    start("/privacidade");
    expect(await screen.findByRole("heading", { name: "Política de privacidade" })).toBeDefined();
    expect(screen.queryByRole("tablist")).toBeNull();
  });

  it("um endereço desconhecido continua sendo o 404 fora das guias", async () => {
    start("/nao-existe");
    expect(await screen.findByRole("heading", { name: "Página não encontrada" })).toBeDefined();
    expect(screen.queryByRole("tablist")).toBeNull();
  });
});

describe("sessão (RF18.9)", () => {
  async function threeTabs() {
    const view = start();
    await loaded();
    ctrlClick("Senhas");
    ctrlClick("Lista de tarefas");
    await title("Lista de tarefas");
    return view;
  }

  async function fillLogin() {
    await userEvent.type(await screen.findByLabelText(/^Usuário/), "sigp07");
    await userEvent.type(screen.getByLabelText(/^Senha/), "uma-senha");
    await userEvent.click(screen.getByRole("button", { name: "Entrar" }));
  }

  it("expirada, a próxima ação leva ao login e as guias voltam depois (CA-18.6)", async () => {
    const { fake } = await threeTabs();
    fake.on(SESSION, json(200, { ...signedIn, user: null }));
    fake.on("GET /api/v1/qualquer/", refusal(401, "not_authenticated", "x"));

    await act(async () => {
      await api.get("/api/v1/qualquer/" as never).catch(() => undefined);
    });
    expect(await screen.findByRole("heading", { level: 1, name: "Entrar" })).toBeDefined();
    expect(address()).toBe("/entrar?next=%2Ftarefas");
    fake.on(LOGIN, json(200, signedIn));
    fake.on(SESSION, json(200, signedIn));
    await fillLogin();

    await title("Lista de tarefas");
    await loaded();
    expect(tabs()).toEqual(["Início", "Senhas", "Lista de tarefas"]);
    expect(selected()).toBe("Lista de tarefas");
  });

  it("Sair esquece as guias", async () => {
    const { fake } = await threeTabs();
    fake.on(LOGOUT, noContent);

    await userEvent.click(screen.getByRole("button", { name: "Sair" }));

    await screen.findByRole("heading", { level: 1, name: "Entrar" });
    expect(sessionStorage.getItem("sigp_tabs_v1")).toBeNull();
    fake.on(LOGIN, json(200, signedIn));
    await fillLogin();
    await title("Olá, Ana Beatriz!");
    expect(tabs()).toEqual(["Início"]);
  });

  it("outra conta não vê as guias da anterior", async () => {
    const { fake } = await threeTabs();
    const other = { ...signedIn, user: { ...USER, code: "SIGP08", full_name: "Bruno" } };
    fake.on(SESSION, json(200, { ...signedIn, user: null }));
    fake.on("GET /api/v1/qualquer/", refusal(401, "not_authenticated", "x"));
    await act(async () => {
      await api.get("/api/v1/qualquer/" as never).catch(() => undefined);
    });
    fake.on(LOGIN, json(200, other));
    fake.on(SESSION, json(200, other));

    await fillLogin();

    await title("Lista de tarefas");
    expect(tabs()).toEqual(["Início", "Lista de tarefas"]);
    expect(sessionStorage.getItem("sigp_tabs_v1")).toContain("SIGP08");
  });
});

describe("seção desativada (RF18.12)", () => {
  it("fecha as guias dela e mostra a mensagem", async () => {
    const { fake } = start();
    await loaded();
    ctrlClick("Senhas");
    ctrlClick("Lista de tarefas");
    ctrlClick("Configurações");
    await userEvent.click(await within(panel()).findByRole("link", { name: /^Seções/ }));
    const without = ENABLED.filter((key) => key !== "vault");
    fake.on("GET /api/v1/sections/vault/impact/", json(200, { has_data: false, details: [] }));
    fake.on(SAVE, json(200, sectionList(without)));

    await userEvent.click(within(panel()).getByRole("switch", { name: "Senhas" }));

    expect(
      await screen.findByText("A seção Senhas foi desativada; a guia dela foi fechada."),
    ).toBeDefined();
    expect(tabs()).toEqual(["Início", "Lista de tarefas", "Seções"]);
    expect(selected()).toBe("Seções");
    expect(address()).toBe("/configuracoes/secoes");
  });

  it("desativada em outra aba do navegador: a guia ativa dela fecha ao atualizar", async () => {
    const { fake, queryClient } = start();
    await loaded();
    ctrlClick("Senhas");
    await title("Senhas");
    fake.on(LIST, json(200, sectionList(ENABLED.filter((key) => key !== "vault"))));

    await act(() => queryClient.invalidateQueries({ queryKey: ["sections"] }));

    expect(await screen.findByText(/A seção Senhas foi desativada/)).toBeDefined();
    expect(tabs()).toEqual(["Início"]);
    expect(address()).toBe("/");
  });

  it("guia restaurada de uma seção desativada fecha; a rota pedida explica (CA-03.4)", async () => {
    sessionStorage.setItem(
      "sigp_tabs_v1",
      JSON.stringify({
        version: 1,
        owner: USER.code,
        tabs: [
          { id: "t1", path: "/" },
          { id: "t2", path: "/estudos" },
          { id: "t3", path: "/ia" },
        ],
        activeId: "t3",
      }),
    );

    start("/ia");

    await title("Seções");
    expect(address()).toBe("/configuracoes/secoes?desativada=ai");
    expect(within(panel()).getByText(/A seção IA está desativada/)).toBeDefined();
    expect(tabs()).toEqual(["Início", "Seções"]);
    expect(await screen.findByText(/A seção Estudos foi desativada/)).toBeDefined();
  });
});

describe("seção desativada com diálogo e histórico", () => {
  it("um diálogo pedido por uma guia oculta espera ela voltar", async () => {
    const { fake } = start();
    await loaded();
    ctrlClick("Configurações");
    await userEvent.click(await within(panel()).findByRole("link", { name: /^Seções/ }));
    const impact = { key: "vault", label: "Senhas", has_data: true, details: ["2 senhas"] };
    fake.on("GET /api/v1/sections/vault/impact/", json(200, impact));

    // A troca de guia acontece antes de a resposta chegar.
    fireEvent.click(within(panel()).getByRole("switch", { name: "Senhas" }));
    shortcut("Digit1");
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });

    expect(screen.queryByRole("dialog", { name: "Desativar Senhas?" })).toBeNull();
    await selectTab("Seções");
    expect(screen.getByRole("dialog", { name: "Desativar Senhas?" })).toBeDefined();
  });

  it("voltar até a rota de uma seção desativada explica, sem fechar a guia (CA-03.4)", async () => {
    const { fake } = start();
    await loaded();
    await clickMenu("Senhas");
    await title("Senhas");
    await clickMenu("Configurações");
    await userEvent.click(await within(panel()).findByRole("link", { name: /^Seções/ }));
    fake.on("GET /api/v1/sections/vault/impact/", json(200, { has_data: false, details: [] }));
    const without = sectionList(ENABLED.filter((key) => key !== "vault"));
    fake.on(SAVE, json(200, without));
    fake.on(LIST, json(200, without));
    await userEvent.click(within(panel()).getByRole("switch", { name: "Senhas" }));
    await screen.findByText("Seção Senhas desativada.");

    for (let step = 0; step < 2; step++) {
      act(() => {
        window.history.back();
      });
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 20));
      });
    }

    await waitFor(() => {
      expect(address()).toBe("/configuracoes/secoes?desativada=vault");
    });
    expect(within(panel()).getByText(/A seção Senhas está desativada/)).toBeDefined();
    expect(screen.queryByText(/a guia dela foi fechada/)).toBeNull();
  });
});

describe("várias cópias da mesma tela (ids)", () => {
  /** Ids do documento inteiro, também os das guias ocultas, que seguem montadas. */
  const allIds = () => [...document.querySelectorAll("[id]")].map((element) => element.id);
  const repeated = () => allIds().filter((id, index, ids) => ids.indexOf(id) !== index);
  /** Referências de acessibilidade que não encontram o elemento. */
  const broken = () =>
    ["aria-describedby", "aria-labelledby", "aria-controls"].flatMap((attribute) =>
      [...document.querySelectorAll(`[${attribute}]`)].flatMap((element) =>
        (element.getAttribute(attribute) ?? "")
          .split(" ")
          .filter((id) => id !== "" && !document.getElementById(id)),
      ),
    );

  async function openSettings(page: "Perfil" | "Seções" | "Segurança") {
    ctrlClick("Configurações");
    await userEvent.click(
      await within(panel()).findByRole("link", { name: new RegExp(`^${page}`) }),
    );
    await title(page);
  }

  it("duas guias com erro de formulário têm ids distintos", async () => {
    const { fake } = start();
    await loaded();
    fake.on(PATCH, refusal(500, "server_error", "Não foi possível salvar."));
    for (let copy = 0; copy < 2; copy++) {
      await openSettings("Perfil");
      await userEvent.type(await within(panel()).findByLabelText(/^Nome completo/), "!");
      await userEvent.click(within(panel()).getByRole("button", { name: "Salvar" }));
      await within(panel()).findByText("Não foi possível salvar.");
    }

    expect(screen.getAllByText("Não foi possível salvar.")).toHaveLength(2);
    expect(repeated()).toEqual([]);
    expect(broken()).toEqual([]);
  });

  it("Seções e Segurança em duplicata não repetem ids", async () => {
    start("/", {
      "GET /_allauth/browser/v1/account/providers": json(200, { data: [] }),
    });
    await loaded();
    for (let copy = 0; copy < 2; copy++) {
      await openSettings("Seções");
      await within(panel()).findByRole("switch", { name: "IA" });
      await openSettings("Segurança");
      await within(panel()).findByRole("heading", { level: 2, name: /Google/ });
    }

    expect(repeated()).toEqual([]);
    expect(broken()).toEqual([]);
  });
});

describe("dados entre guias (RF18.5, CA-18.7)", () => {
  it("ativar uma seção numa guia aparece na outra, sem recarregar", async () => {
    const { fake } = start();
    await loaded();
    const openSections = async () => {
      ctrlClick("Configurações");
      await userEvent.click(await within(panel()).findByRole("link", { name: /^Seções/ }));
      await within(panel()).findByRole("switch", { name: "IA" });
    };
    await openSections();
    await openSections();
    const lists = () => fake.calls.filter((call) => call.path === "/api/v1/sections/").length;
    fake.on(SAVE, json(200, sectionList([...ENABLED, "ai"])));

    await userEvent.click(within(panel()).getByRole("switch", { name: "IA" }));
    await screen.findByText("Seção IA ativada.");
    const before = lists();
    await selectTab("Seções", 0);

    expect(within(panel()).getByRole("switch", { name: "IA" }).getAttribute("aria-checked")).toBe(
      "true",
    );
    expect(lists()).toBe(before);
  });

  it("mudar o nome numa guia atualiza o Início e o Perfil das outras", async () => {
    const { fake } = start();
    await loaded();
    const profileTab = async () => {
      ctrlClick("Configurações");
      await userEvent.click(await within(panel()).findByRole("link", { name: /^Perfil/ }));
      await within(panel()).findByLabelText(/^Nome completo/);
    };
    await profileTab();
    await profileTab();
    const saved = { ...profile, full_name: "Outra Pessoa" };
    fake.on(PATCH, json(200, saved));
    fake.on(ME, json(200, saved));
    fake.on(SESSION, json(200, { ...signedIn, user: { ...USER, full_name: "Outra Pessoa" } }));

    await userEvent.clear(nameField());
    await userEvent.type(nameField(), "Outra Pessoa");
    await userEvent.click(within(panel()).getByRole("button", { name: "Salvar" }));
    await within(panel()).findByText("Perfil atualizado.");

    await selectTab("Perfil", 0);
    expect(nameField().value).toBe("Outra Pessoa");
    await selectTab("Início");
    expect(await title("Olá, Outra Pessoa!")).toBeDefined();
    // A guia que só mostrava o valor antigo não ficou "alterada".
    await userEvent.click(screen.getByTestId("close-t2"));
    expect(confirmDialog()).toBeNull();
  });
});
