/*
 * Guias lembradas no `sessionStorage` (RF18.8): a ordem, a rota de cada uma e a
 * ativa. Nada do que foi digitado é guardado, e nada vai para o banco.
 */
import { HOME_ITEM } from "../app/sections";
import { destinationOf, isAppPath, isStablePath } from "./paths";
import { createTabs, idNumber, MAX_TABS, type Tab, type TabsState } from "./reducer";

/** Chave versionada: um formato novo ganha outra versão. */
export const STORAGE_KEY = "sigp_tabs_v1";
const VERSION = 1;

/** O que volta do armazenamento. */
export interface SavedTabs {
  tabs: readonly Tab[];
  activeId: string;
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;

function toTab(value: unknown): Tab | undefined {
  if (!isRecord(value)) return undefined;
  const { id, path } = value;
  if (typeof id !== "string" || !/^t\d+$/.test(id)) return undefined;
  // Só o que o navegador mantém igual: `isAppPath` compara o texto, sem normalizar.
  if (typeof path !== "string" || !isStablePath(path) || !isAppPath(path)) return undefined;
  return { id, path };
}

/**
 * Guarda as guias da conta. Sem armazenamento (bloqueado ou cheio), só não lembra.
 *
 * @param state - guias atuais
 * @param owner - código da conta dona delas
 */
export function saveTabs({ tabs, activeId }: TabsState, owner: string): void {
  try {
    sessionStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ version: VERSION, owner, tabs, activeId }),
    );
  } catch {
    // Só a memória das guias se perde.
  }
}

/** Esquece as guias (ao sair da conta). */
export function clearTabs(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    // Sem armazenamento, não há o que esquecer.
  }
}

/**
 * Lê as guias desta conta. JSON inválido, versão antiga, outra conta ou nenhuma
 * rota válida: `null`, e o app começa do zero.
 *
 * @param owner - código da conta logada
 */
export function loadTabs(owner: string): SavedTabs | null {
  let data: unknown;
  try {
    data = JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? "null");
  } catch {
    return null;
  }
  if (!isRecord(data) || data.version !== VERSION || data.owner !== owner) return null;
  if (!Array.isArray(data.tabs)) return null;
  const tabs: Tab[] = [];
  for (const item of data.tabs) {
    const tab = toTab(item);
    if (tab && !tabs.some((other) => other.id === tab.id)) tabs.push(tab);
  }
  const kept = tabs.slice(0, MAX_TABS);
  const [first] = kept;
  if (!first) return null;
  const activeId = kept.find((tab) => tab.id === data.activeId)?.id ?? first.id;
  return { tabs: kept, activeId };
}

/** A guia que deve mostrar o endereço: a que já o mostra, a ativa ou a do mesmo destino. */
function targetFor(saved: SavedTabs, url: string): string {
  const destination = destinationOf(url);
  const active = saved.tabs.find((tab) => tab.id === saved.activeId);
  const exact = active?.path === url ? active : saved.tabs.find((tab) => tab.path === url);
  if (exact) return exact.id;
  if (active && destinationOf(active.path) === destination) return active.id;
  return saved.tabs.find((tab) => destinationOf(tab.path) === destination)?.id ?? saved.activeId;
}

/**
 * Estado inicial das guias: o que estava salvo, com o endereço do navegador na
 * guia ativa. Sem nada salvo, o Início e, se for outro, o endereço pedido; a raiz
 * com query ou âncora ainda é o Início, numa guia só.
 *
 * @param saved - resultado de {@link loadTabs}
 * @param url - rota do app na barra de endereço
 */
export function restoreTabs(saved: SavedTabs | null, url: string): TabsState {
  if (!saved) {
    const initial = createTabs();
    if (destinationOf(url) === HOME_ITEM.to) {
      return { ...initial, tabs: [{ id: "t1", path: url }] };
    }
    return {
      ...initial,
      tabs: [...initial.tabs, { id: "t2", path: url }],
      activeId: "t2",
      nextId: 3,
    };
  }
  const target = targetFor(saved, url);
  return {
    tabs: saved.tabs.map((tab) => (tab.id === target ? { id: target, path: url } : tab)),
    activeId: target,
    nextId: Math.max(...saved.tabs.map((tab) => idNumber(tab.id))) + 1,
    dirty: {},
  };
}
