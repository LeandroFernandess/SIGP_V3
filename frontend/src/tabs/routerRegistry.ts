/*
 * Um roteador em memória por guia, criado uma vez e guardado fora do estado do
 * React (orientação do React Router para data routers, PRD D-24).
 */
import {
  createMemoryRouter,
  NavigationType,
  type RouteObject,
  type RouterState,
} from "react-router";

import type { Tab } from "./reducer";

type Router = ReturnType<typeof createMemoryRouter>;
type Listener = (id: string, state: RouterState) => void;

/** As chaves do histórico de uma guia: o roteador em memória não diz onde está. */
interface Trail {
  keys: string[];
  at: number;
}

function follow(trail: Trail, { location, historyAction }: RouterState): void {
  if (location.key === trail.keys[trail.at]) return;
  if (historyAction === NavigationType.Push) {
    trail.keys.splice(++trail.at, Infinity, location.key);
  } else if (historyAction === NavigationType.Replace) {
    trail.keys[trail.at] = location.key;
  } else {
    trail.at = Math.max(trail.keys.indexOf(location.key), 0);
  }
}

/** Os roteadores das guias abertas. */
export function createRouterRegistry(routes: RouteObject[]) {
  const routers = new Map<string, Router>();
  const trails = new Map<string, Trail>();
  let listener: Listener = () => undefined;

  return {
    /** O roteador da guia, criado na primeira vez, na rota que ela tem. */
    get(tab: Tab): Router {
      let router = routers.get(tab.id);
      if (!router) {
        router = createMemoryRouter(routes, { initialEntries: [tab.path] });
        const trail = { keys: [router.state.location.key], at: 0 };
        router.subscribe((state) => {
          follow(trail, state);
          listener(tab.id, state);
        });
        trails.set(tab.id, trail);
        routers.set(tab.id, router);
      }
      return router;
    },
    /** O roteador de uma guia já criada. */
    find: (id: string): Router | undefined => routers.get(id),
    /** Se o histórico da guia tem uma tela nessa direção. */
    canGo(id: string, delta: -1 | 1): boolean {
      const trail = trails.get(id);
      return trail?.keys[trail.at + delta] !== undefined;
    },
    /** Quem acompanha a navegação das guias. */
    listen(next: Listener): void {
      listener = next;
    },
    /** Descarta os roteadores das guias que fecharam. */
    prune(open: readonly Tab[]): void {
      for (const [id, router] of routers) {
        if (open.some((tab) => tab.id === id)) continue;
        router.dispose();
        routers.delete(id);
        trails.delete(id);
      }
    },
  };
}
