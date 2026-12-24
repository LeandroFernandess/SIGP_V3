/*
 * Estado das guias internas (RF18, D-24). Só dados serializáveis: os roteadores
 * ficam fora daqui (`routerRegistry.ts`).
 */
import { HOME_ITEM } from "../app/sections";
import { destinationOf, sectionKeyOf } from "./paths";

/** Limite de guias abertas (RF18.7). */
export const MAX_TABS = 8;

/** Uma guia: id estável e a rota em que ela está. */
export interface Tab {
  id: string;
  path: string;
}

/** As guias abertas, a ativa e quais têm formulário alterado. */
export interface TabsState {
  tabs: readonly Tab[];
  activeId: string;
  /** Número do próximo id. */
  nextId: number;
  /** Formulários alterados, por guia. */
  dirty: Readonly<Record<string, readonly string[]>>;
}

/**
 * Como abrir um destino: `active` (clique na sidebar), `new` (Ctrl/Cmd+clique
 * ou clique do meio) ou `blank` (botão "+" e Alt+T).
 */
export type OpenMode = "active" | "new" | "blank";

/** O que {@link planOpen} decidiu fazer. */
export type OpenPlan =
  | { kind: "navigate"; id: string }
  | { kind: "focus"; id: string }
  | { kind: "new" }
  | { kind: "limit" };

export type TabsAction =
  | { type: "open"; path: string; mode: OpenMode }
  | { type: "select"; id: string }
  | { type: "close"; id: string }
  | { type: "route"; id: string; path: string }
  | { type: "dirty"; id: string; form: string; dirty: boolean }
  /** `spare`: guia que fica mesmo numa seção desativada (ela explica a recusa). */
  | { type: "closeSections"; keys: readonly string[]; spare?: string };

/** O número de um id `t<n>`. */
export const idNumber = (id: string): number => Number(id.slice(1));

/** Estado inicial: uma guia no Início (RF18.1). */
export function createTabs(): TabsState {
  return { tabs: [{ id: "t1", path: HOME_ITEM.to }], activeId: "t1", nextId: 2, dirty: {} };
}

/**
 * Decide o que um pedido de abertura faz (RF18.2).
 *
 * A seção já aberta é focada em vez de duplicada. Início e Configurações não são
 * seções: o clique os foca, mas um pedido explícito de guia nova é atendido.
 */
export function planOpen(state: TabsState, path: string, mode: OpenMode): OpenPlan {
  if (mode !== "blank") {
    const destination = destinationOf(path);
    const same = (tab: Tab) => destinationOf(tab.path) === destination;
    if (mode === "active") {
      const active = state.tabs.find((tab) => tab.id === state.activeId);
      // Já está nela: o clique volta à raiz, como um link.
      if (active && same(active)) return { kind: "navigate", id: active.id };
      const open = state.tabs.find(same);
      return open ? { kind: "focus", id: open.id } : { kind: "navigate", id: state.activeId };
    }
    const open = sectionKeyOf(path) ? state.tabs.find(same) : undefined;
    if (open) return { kind: "focus", id: open.id };
  }
  return state.tabs.length < MAX_TABS ? { kind: "new" } : { kind: "limit" };
}

/** Se a guia tem formulário alterado e não salvo. */
export const isDirty = (state: TabsState, id: string): boolean => Object.hasOwn(state.dirty, id);

/** A única guia já no Início, com ou sem query, não tem o que fechar (RF18.6). */
export const canClose = (state: TabsState, id: string): boolean =>
  state.tabs.length > 1 ||
  destinationOf(state.tabs.find((tab) => tab.id === id)?.path ?? "") !== HOME_ITEM.to;

const without = <T>(record: Readonly<Record<string, T>>, ids: readonly string[]) =>
  Object.fromEntries(Object.entries(record).filter(([id]) => !ids.includes(id)));

/** Tira guias; a ativa passa à vizinha e, sem nenhuma, volta o Início. */
function remove(state: TabsState, ids: readonly string[]): TabsState {
  const tabs = state.tabs.filter((tab) => !ids.includes(tab.id));
  const dirty = without(state.dirty, ids);
  if (tabs.length === 0) {
    const id = `t${state.nextId}`;
    return { tabs: [{ id, path: HOME_ITEM.to }], activeId: id, nextId: state.nextId + 1, dirty };
  }
  let activeId = state.activeId;
  if (ids.includes(activeId)) {
    // A vizinha da direita; na ponta, a da esquerda.
    const index = state.tabs.findIndex((tab) => tab.id === activeId);
    const before = state.tabs.slice(0, index).filter((tab) => !ids.includes(tab.id)).length;
    activeId = (tabs[before] ?? tabs.at(-1) ?? { id: activeId }).id;
  }
  return { ...state, tabs, activeId, dirty };
}

const setPath = (state: TabsState, id: string, path: string): TabsState => {
  const current = state.tabs.find((tab) => tab.id === id);
  if (!current || current.path === path) return state;
  return { ...state, tabs: state.tabs.map((tab) => (tab.id === id ? { id, path } : tab)) };
};

/** Reducer das guias. Quando nada muda, devolve o mesmo objeto. */
export function tabsReducer(state: TabsState, action: TabsAction): TabsState {
  switch (action.type) {
    case "open": {
      const plan = planOpen(state, action.path, action.mode);
      if (plan.kind === "navigate") return setPath(state, plan.id, action.path);
      if (plan.kind === "focus") return tabsReducer(state, { type: "select", id: plan.id });
      if (plan.kind === "limit") return state;
      const id = `t${state.nextId}`;
      const path = action.mode === "blank" ? HOME_ITEM.to : action.path;
      return {
        ...state,
        tabs: [...state.tabs, { id, path }],
        activeId: id,
        nextId: state.nextId + 1,
      };
    }
    case "select":
      return action.id !== state.activeId && state.tabs.some((tab) => tab.id === action.id)
        ? { ...state, activeId: action.id }
        : state;
    case "close":
      return canClose(state, action.id) && state.tabs.some((tab) => tab.id === action.id)
        ? remove(state, [action.id])
        : state;
    case "route":
      return setPath(state, action.id, action.path);
    case "dirty": {
      if (!state.tabs.some((tab) => tab.id === action.id)) return state;
      const forms = state.dirty[action.id] ?? [];
      if (forms.includes(action.form) === action.dirty) return state;
      const next = action.dirty
        ? [...forms, action.form]
        : forms.filter((form) => form !== action.form);
      return {
        ...state,
        dirty:
          next.length > 0
            ? { ...state.dirty, [action.id]: next }
            : without(state.dirty, [action.id]),
      };
    }
    case "closeSections": {
      const ids = state.tabs
        .filter((tab) => {
          const key = sectionKeyOf(tab.path);
          return key !== undefined && action.keys.includes(key) && tab.id !== action.spare;
        })
        .map((tab) => tab.id);
      return ids.length > 0 ? remove(state, ids) : state;
    }
  }
}
