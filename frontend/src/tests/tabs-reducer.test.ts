/*
 * Estado das guias internas (RF18, D-24): abrir, focar, fechar, limite de 8,
 * guia suja, seção desativada e restauração pelo `sessionStorage`.
 */
import { describe, expect, it, vi } from "vitest";

import { describePath, destinationOf, isAppPath, sectionKeyOf } from "../tabs/paths";
import {
  canClose,
  createTabs,
  isDirty,
  MAX_TABS,
  planOpen,
  tabsReducer,
  type TabsAction,
  type TabsState,
} from "../tabs/reducer";
import { clearTabs, loadTabs, restoreTabs, saveTabs, STORAGE_KEY } from "../tabs/storage";
import { CATALOG } from "./fakeApi";

const run = (state: TabsState, ...actions: TabsAction[]) => actions.reduce(tabsReducer, state);
const open = (path: string, mode: "active" | "new" | "blank" = "new"): TabsAction => ({
  type: "open",
  path,
  mode,
});
const paths = (state: TabsState) => state.tabs.map((tab) => tab.path);
const activePath = (state: TabsState) => state.tabs.find((tab) => tab.id === state.activeId)?.path;

describe("destino de um endereço", () => {
  it.each([
    ["/", "/"],
    ["/?x=1", "/"],
    ["/tarefas", "/tarefas"],
    ["/tarefas/5?pagina=2#fim", "/tarefas"],
    ["/estudos/3/ler", "/estudos"],
    ["/configuracoes", "/configuracoes"],
    ["/configuracoes/perfil", "/configuracoes"],
    ["/nao-existe", "/nao-existe"],
  ])("%s pertence a %s", (path, destination) => {
    expect(destinationOf(path)).toBe(destination);
  });

  it("sabe quais endereços são do app", () => {
    for (const path of ["/", "/tarefas", "/ia/melhorias", "/configuracoes/secoes?x=1"]) {
      expect(isAppPath(path)).toBe(true);
    }
    for (const path of ["/entrar", "/tarefasx", "/aceite", "/boas-vindas/secoes", "//evil"]) {
      expect(isAppPath(path)).toBe(false);
    }
    expect(sectionKeyOf("/senhas/3")).toBe("vault");
    expect(sectionKeyOf("/configuracoes")).toBeUndefined();
  });

  it("dá rótulo e ícone conforme a tela", () => {
    const describeAt = (path: string) => describePath(path, CATALOG.map(enabled));
    expect(describeAt("/")).toEqual({ label: "Início", icon: "home" });
    expect(describeAt("/senhas/3")).toEqual({ label: "Senhas", icon: "lock" });
    expect(describeAt("/configuracoes")).toEqual({ label: "Configurações", icon: "settings" });
    expect(describeAt("/configuracoes/perfil")).toEqual({ label: "Perfil", icon: "settings" });
    expect(describeAt("/configuracoes/secoes?desativada=vault")).toEqual({
      label: "Seções",
      icon: "settings",
    });
    expect(describeAt("/configuracoes/seguranca")).toEqual({
      label: "Segurança",
      icon: "settings",
    });
    expect(describeAt("/nao-existe")).toEqual({ label: "Página não encontrada", icon: "info" });
    // Sem o catálogo ainda, um rótulo provisório.
    expect(describePath("/senhas", undefined)).toEqual({ label: "Seção", icon: "info" });
  });
});

const enabled = (section: (typeof CATALOG)[number]) => ({ ...section, enabled: true });

describe("abrir", () => {
  it("começa com o Início (RF18.1)", () => {
    const state = createTabs();
    expect(paths(state)).toEqual(["/"]);
    expect(activePath(state)).toBe("/");
  });

  it("na guia ativa, troca a tela dela", () => {
    const state = run(createTabs(), open("/tarefas", "active"));
    expect(paths(state)).toEqual(["/tarefas"]);
  });

  it("em guia nova, acrescenta e ativa, com ids estáveis", () => {
    const state = run(createTabs(), open("/tarefas"), open("/senhas"));
    expect(paths(state)).toEqual(["/", "/tarefas", "/senhas"]);
    expect(activePath(state)).toBe("/senhas");
    expect(state.tabs.map((tab) => tab.id)).toEqual(["t1", "t2", "t3"]);
  });

  it.each(["active", "new"] as const)(
    "seção já aberta é focada em vez de duplicada (modo %s), sem mudar a tela dela",
    (mode) => {
      const before = run(createTabs(), open("/tarefas/5"), open("/senhas"));
      const state = run(before, open("/tarefas", mode));

      expect(paths(state)).toEqual(["/", "/tarefas/5", "/senhas"]);
      expect(activePath(state)).toBe("/tarefas/5");
      expect(planOpen(before, "/tarefas", mode)).toEqual({ kind: "focus", id: "t2" });
    },
  );

  it("na própria seção ativa, o clique volta à raiz dela", () => {
    const state = run(createTabs(), open("/tarefas/5"), open("/tarefas", "active"));
    expect(paths(state)).toEqual(["/", "/tarefas"]);
  });

  it("Início e Configurações focam no clique, mas aceitam guia nova (não são seções)", () => {
    const state = run(createTabs(), open("/configuracoes/perfil"), open("/senhas"));
    expect(planOpen(state, "/configuracoes", "active")).toEqual({ kind: "focus", id: "t2" });
    expect(planOpen(state, "/configuracoes", "new")).toEqual({ kind: "new" });
    expect(planOpen(state, "/", "new")).toEqual({ kind: "new" });
    expect(planOpen(state, "/", "active")).toEqual({ kind: "focus", id: "t1" });
  });

  it('o "+" sempre abre uma guia nova no Início', () => {
    const state = run(createTabs(), open("/", "blank"), open("/", "blank"));
    expect(paths(state)).toEqual(["/", "/", "/"]);
    expect(state.activeId).toBe("t3");
  });

  const full = () =>
    run(
      createTabs(),
      ...["/tarefas", "/compras", "/renda", "/exames", "/documentos", "/links", "/senhas"].map(
        (path) => open(path),
      ),
    );

  it("a 9ª guia não abre (CA-18.4)", () => {
    const state = full();
    expect(state.tabs).toHaveLength(MAX_TABS);
    for (const [path, mode] of [
      ["/desejos", "new"],
      ["/", "blank"],
      ["/configuracoes", "new"],
    ] as const) {
      expect(planOpen(state, path, mode)).toEqual({ kind: "limit" });
      expect(run(state, open(path, mode))).toBe(state);
    }
    // Focar uma seção já aberta e navegar na ativa continuam valendo.
    expect(planOpen(state, "/tarefas", "new").kind).toBe("focus");
    expect(planOpen(state, "/desejos", "active").kind).toBe("navigate");
  });
});

describe("selecionar, navegar e fechar", () => {
  const three = () => run(createTabs(), open("/tarefas"), open("/senhas"));

  it("seleciona uma guia existente e ignora um id desconhecido", () => {
    const state = three();
    expect(activePath(run(state, { type: "select", id: "t2" }))).toBe("/tarefas");
    expect(run(state, { type: "select", id: "t9" })).toBe(state);
  });

  it("acompanha a rota de cada guia e não muda nada quando é a mesma", () => {
    const state = three();
    expect(paths(run(state, { type: "route", id: "t2", path: "/tarefas/1" }))).toEqual([
      "/",
      "/tarefas/1",
      "/senhas",
    ]);
    expect(run(state, { type: "route", id: "t2", path: "/tarefas" })).toBe(state);
    expect(run(state, { type: "route", id: "t9", path: "/tarefas" })).toBe(state);
  });

  it("fechar a ativa passa para a vizinha da direita; na ponta, da esquerda", () => {
    const state = run(three(), { type: "select", id: "t2" }, { type: "close", id: "t2" });
    expect(activePath(state)).toBe("/senhas");
    expect(activePath(run(state, { type: "close", id: "t3" }))).toBe("/");
  });

  it("fechar outra guia mantém a ativa", () => {
    const state = run(three(), { type: "close", id: "t2" });
    expect(paths(state)).toEqual(["/", "/senhas"]);
    expect(activePath(state)).toBe("/senhas");
    expect(run(state, { type: "close", id: "t9" })).toBe(state);
  });

  it("a última guia não fecha: volta ao Início, com roteador novo (RF18.6)", () => {
    const only = run(createTabs(), open("/tarefas", "active"));
    expect(canClose(only, "t1")).toBe(true);

    const state = run(only, { type: "close", id: "t1" });

    expect(state.tabs).toEqual([{ id: "t2", path: "/" }]);
    expect(state.activeId).toBe("t2");
    expect(canClose(state, "t2")).toBe(false);
    expect(run(state, { type: "close", id: "t2" })).toBe(state);
  });
});

describe("formulário alterado", () => {
  const dirty = (id: string, form: string, value: boolean): TabsAction => ({
    type: "dirty",
    id,
    form,
    dirty: value,
  });

  it("a guia fica suja enquanto algum formulário dela estiver", () => {
    let state = run(createTabs(), dirty("t1", "a", true), dirty("t1", "b", true));
    expect(isDirty(state, "t1")).toBe(true);
    expect(run(state, dirty("t1", "a", true))).toBe(state);
    state = run(state, dirty("t1", "a", false));
    expect(isDirty(state, "t1")).toBe(true);
    state = run(state, dirty("t1", "b", false));
    expect(isDirty(state, "t1")).toBe(false);
    expect(run(state, dirty("t1", "b", false))).toBe(state);
    expect(run(state, dirty("t9", "b", true))).toBe(state);
  });

  it("fechar a guia esquece a sujeira dela", () => {
    const state = run(createTabs(), open("/senhas"), dirty("t2", "a", true), {
      type: "close",
      id: "t2",
    });
    expect(state.dirty).toEqual({});
  });
});

describe("seção desativada (RF18.12)", () => {
  const state = () =>
    run(createTabs(), open("/tarefas"), open("/senhas/1"), open("/configuracoes/secoes"));
  const closeSections = (keys: string[], spare?: string): TabsAction => ({
    type: "closeSections",
    keys,
    ...(spare !== undefined && { spare }),
  });

  it("fecha as guias das seções desativadas e mantém as outras", () => {
    const next = run(state(), closeSections(["todos", "vault"]));
    expect(paths(next)).toEqual(["/", "/configuracoes/secoes"]);
    expect(activePath(next)).toBe("/configuracoes/secoes");
  });

  it("se a ativa fecha, a vizinha assume", () => {
    const next = run(state(), { type: "select", id: "t2" }, closeSections(["todos"]));
    expect(activePath(next)).toBe("/senhas/1");
  });

  it("poupa a guia indicada (quem chega numa rota desativada vê a explicação)", () => {
    const before = state();
    expect(run(before, closeSections(["todos"], "t2"))).toBe(before);
  });

  it("sem guias restantes, volta ao Início", () => {
    const next = run(run(createTabs(), open("/tarefas", "active")), closeSections(["todos"]));
    expect(paths(next)).toEqual(["/"]);
  });
});

describe("restauração pelo sessionStorage (RF18.8)", () => {
  const saved = (tabs: { id: string; path: string }[], activeId: string) => ({ tabs, activeId });
  const sample = saved(
    [
      { id: "t1", path: "/" },
      { id: "t4", path: "/tarefas" },
      { id: "t6", path: "/configuracoes/perfil" },
    ],
    "t6",
  );

  it("sem nada salvo, abre o Início e a rota pedida (RF18.1)", () => {
    expect(paths(restoreTabs(null, "/"))).toEqual(["/"]);
    const state = restoreTabs(null, "/senhas?x=1");
    expect(paths(state)).toEqual(["/", "/senhas?x=1"]);
    expect(activePath(state)).toBe("/senhas?x=1");
  });

  it.each(["/?x=1", "/#abc"])("sem nada salvo, %s é o próprio Início, numa guia só", (url) => {
    const state = restoreTabs(null, url);

    expect(state.tabs).toEqual([{ id: "t1", path: url }]);
    expect(state.activeId).toBe("t1");
    // Continua sendo a única guia no Início: não há o que fechar.
    expect(canClose(state, "t1")).toBe(false);
    expect(run(state, open("/tarefas")).tabs.map((tab) => tab.id)).toEqual(["t1", "t2"]);
  });

  it("restaura ordem, rotas e a ativa, e continua a numeração", () => {
    const state = restoreTabs(sample, "/configuracoes/perfil");
    expect(paths(state)).toEqual(["/", "/tarefas", "/configuracoes/perfil"]);
    expect(state.activeId).toBe("t6");
    expect(run(state, open("/senhas")).activeId).toBe("t7");
  });

  it("o endereço manda: ativa a guia com a mesma rota", () => {
    const state = restoreTabs(sample, "/tarefas");
    expect(state.activeId).toBe("t4");
    expect(state.tabs).toHaveLength(3);
  });

  it("uma rota nova da mesma seção entra na guia dela", () => {
    const state = restoreTabs(sample, "/tarefas/8");
    expect(paths(state)).toEqual(["/", "/tarefas/8", "/configuracoes/perfil"]);
    expect(state.activeId).toBe("t4");
  });

  it("de outro lugar, entra na guia ativa", () => {
    const state = restoreTabs(sample, "/senhas");
    expect(paths(state)).toEqual(["/", "/tarefas", "/senhas"]);
    expect(state.activeId).toBe("t6");
  });

  it("grava e lê de volta, só para a mesma conta", () => {
    const state = run(createTabs(), open("/tarefas"), {
      type: "dirty",
      id: "t2",
      form: "a",
      dirty: true,
    });
    saveTabs(state, "SIGP07");

    expect(loadTabs("SIGP07")).toEqual({ tabs: state.tabs, activeId: "t2" });
    expect(loadTabs("SIGP08")).toBeNull();
    // Só a rota vai para o armazenamento, nunca o que foi digitado.
    expect(JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? "")).toEqual({
      version: 1,
      owner: "SIGP07",
      tabs: state.tabs,
      activeId: "t2",
    });
    clearTabs();
    expect(sessionStorage.getItem(STORAGE_KEY)).toBeNull();
    expect(loadTabs("SIGP07")).toBeNull();
  });

  it.each([
    ["JSON inválido", "{"],
    ["não é objeto", "3"],
    ["nulo", "null"],
    ["versão antiga", JSON.stringify({ version: 0, owner: "SIGP07", tabs: [] })],
    ["sem lista", JSON.stringify({ version: 1, owner: "SIGP07", tabs: "x" })],
    ["lista vazia", JSON.stringify({ version: 1, owner: "SIGP07", tabs: [], activeId: "t1" })],
    [
      "só rotas inválidas",
      JSON.stringify({
        version: 1,
        owner: "SIGP07",
        tabs: [null, { id: "t1", path: "/entrar" }, { id: "x", path: "/" }, { id: "t2" }],
        activeId: "t1",
      }),
    ],
  ])("começa do zero com %s", (_, raw) => {
    sessionStorage.setItem(STORAGE_KEY, raw);
    expect(loadTabs("SIGP07")).toBeNull();
  });

  it("descarta rotas desconhecidas, ids repetidos e o que passar de 8", () => {
    const tabs = [
      { id: "t1", path: "/" },
      { id: "t1", path: "/tarefas" },
      { id: "t2", path: "/nao-existe" },
      ...Array.from({ length: 10 }, (_, i) => ({ id: `t${i + 3}`, path: "/compras" })),
    ];
    sessionStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ version: 1, owner: "SIGP07", tabs, activeId: "t2" }),
    );

    const loaded = loadTabs("SIGP07");

    expect(loaded?.tabs).toHaveLength(MAX_TABS);
    expect(loaded?.tabs.slice(0, 2)).toEqual([
      { id: "t1", path: "/" },
      { id: "t3", path: "/compras" },
    ]);
    expect(loaded?.activeId).toBe("t1");
  });

  const withPath = (path: string) => {
    sessionStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        version: 1,
        owner: "SIGP07",
        tabs: [
          { id: "t1", path: "/" },
          { id: "t2", path },
        ],
        activeId: "t2",
      }),
    );
    return loadTabs("SIGP07");
  };

  it.each([
    "/configuracoes/../../entrar",
    "/configuracoes/%2e%2e/%2e%2e/entrar",
    "/configuracoes/%2E./%2E./entrar",
    String.raw`/configuracoes/\..\..\entrar`,
    "/configuracoes/./perfil",
    "/tarefas/..",
    "/tarefas/%2e",
    "/tarefas/..%2f..%2fentrar",
    "/tarefas/%5C..%5Centrar",
    "/tarefas/.\t./entrar",
    "/tarefas ",
  ])("descarta a guia cuja rota o navegador mudaria: %j", (path) => {
    expect(withPath(path)).toEqual({ tabs: [{ id: "t1", path: "/" }], activeId: "t1" });
  });

  it.each([
    "/tarefas/5",
    "/tarefas/",
    "/Tarefas",
    "/tarefas/v1.2",
    "/tarefas/...",
    "/tarefas?volta=../x&barra=%2F#a/../b",
    "/configuracoes/secoes?desativada=vault",
  ])("mantém a rota que o navegador não muda: %j", (path) => {
    expect(withPath(path)?.tabs[1]).toEqual({ id: "t2", path });
  });

  it("um armazenamento indisponível não derruba o app", () => {
    const broken = () => {
      throw new Error("negado");
    };
    vi.stubGlobal("sessionStorage", { getItem: broken, setItem: broken, removeItem: broken });

    expect(loadTabs("SIGP07")).toBeNull();
    expect(() => {
      saveTabs(createTabs(), "SIGP07");
      clearTabs();
    }).not.toThrow();
    // A limpeza entre testes usa o armazenamento de verdade.
    vi.unstubAllGlobals();
  });
});
