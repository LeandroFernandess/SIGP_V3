/*
 * A barra de endereço do navegador. O app tem um só dono do histórico real: as
 * telas públicas o usam como roteador; nas guias, ele só reflete a guia ativa
 * (PRD D-24).
 *
 * Cada entrada leva a própria posição (`{sigp}`), uma a mais que a anterior. É
 * o que diz quantas entradas o navegador andou num voltar, para desfazer o
 * movimento quando a guia ativa não tem para onde ir.
 */
import { useSyncExternalStore } from "react";
import { createPath, type Navigator, type To } from "react-router";

/** Um passo no histórico da tela: voltar, nenhum ou avançar. */
export type Step = -1 | 0 | 1;

/** Quem acompanha o voltar e o avançar do navegador (as guias). */
export interface PopHandler {
  /** Se a tela tem para onde ir nesta direção. */
  canStep: (direction: -1 | 1) => boolean;
  /** O navegador está na entrada certa: escreve nela o endereço e dá o passo. */
  arrive: (step: Step) => void;
}

const listeners = new Set<() => void>();
let popHandler: PopHandler | undefined;

/** Posição da entrada em que o navegador está. */
let position = 0;
/** Movimento sendo desfeito: a entrada onde parar e o passo a dar lá. */
let pending: { target: number; step: Step } | undefined;
/** Último endereço avisado; vale enquanto um movimento é desfeito. */
let shown = "";

const positionOf = (state: unknown): number | undefined => {
  if (typeof state !== "object" || state === null || !("sigp" in state)) return undefined;
  return typeof state.sigp === "number" ? state.sigp : undefined;
};

const notify = () => {
  shown = currentPath();
  for (const listener of listeners) listener();
};

function onPopState(event: PopStateEvent) {
  const next = positionOf(event.state);
  const undoing = pending;
  pending = undefined;
  if (undoing && next !== undefined) {
    // Outro voltar antes de a correção terminar: insiste no mesmo destino.
    if (next !== undoing.target) {
      pending = undoing;
      window.history.go(undoing.target - next);
      return;
    }
    position = next;
    popHandler?.arrive(undoing.step);
  } else {
    // Sem marca, a entrada não é do app: é nova, depois da atual (âncora digitada).
    const reached = next ?? position + 1;
    const direction = next === undefined ? 0 : (Math.sign(next - position) as Step);
    const step = direction !== 0 && popHandler?.canStep(direction) ? direction : 0;
    // A tela anda no máximo um passo; o navegador tem de parar no mesmo lugar.
    const target = popHandler && next !== undefined ? position + step : reached;
    if (target !== reached) {
      // Sem avisar ninguém: a entrada alcançada não pode ser lida nem escrita.
      pending = { target, step };
      window.history.go(target - reached);
      return;
    }
    position = reached;
    popHandler?.arrive(step);
  }
  notify();
}

function subscribe(listener: () => void) {
  if (listeners.size === 0) window.addEventListener("popstate", onPopState);
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) window.removeEventListener("popstate", onPopState);
  };
}

/** Caminho, query e âncora atuais. */
export const currentPath = (): string =>
  `${window.location.pathname}${window.location.search}${window.location.hash}`;

/** Muda o endereço sem recarregar a página. */
export function setAddress(path: string, { replace = false }: { replace?: boolean } = {}): void {
  pending = undefined;
  const marked = positionOf(window.history.state);
  position = marked ?? position;
  if (replace) window.history.replaceState({ sigp: position }, "", path);
  else {
    // A entrada de partida precisa de marca para o voltar até ela ser medido.
    if (marked === undefined) window.history.replaceState({ sigp: position }, "");
    position += 1;
    window.history.pushState({ sigp: position }, "", path);
  }
  notify();
}

/**
 * Trata o voltar e o avançar do navegador.
 *
 * @returns função que desfaz o registro
 */
export function setPopHandler(handler: PopHandler): () => void {
  popHandler = handler;
  return () => {
    if (popHandler === handler) popHandler = undefined;
  };
}

const snapshot = () => (pending ? shown : currentPath());

/** O endereço atual, acompanhando as mudanças. */
export const useAddress = (): string => useSyncExternalStore(subscribe, snapshot);

const toPath = (to: To) => (typeof to === "string" ? to : createPath(to));

/** Navegador das telas de fora das guias, para o `<Router>` do React Router. */
export const browserNavigator: Navigator = {
  createHref: toPath,
  go: (delta) => {
    window.history.go(delta);
  },
  push: (to) => {
    setAddress(toPath(to));
  },
  replace: (to) => {
    setAddress(toPath(to), { replace: true });
  },
};
