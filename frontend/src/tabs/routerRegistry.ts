/*
 * Um roteador em memória por guia, criado uma vez e guardado fora do estado do
 * React (orientação do React Router para data routers, PRD D-24).
 */
import { createMemoryRouter, type RouteObject, type RouterState } from "react-router";

import type { Tab } from "./reducer";

type Router = ReturnType<typeof createMemoryRouter>;
type Listener = (id: string, state: RouterState) => void;

/** Os roteadores das guias abertas. */
export function createRouterRegistry(routes: RouteObject[]) {
  const routers = new Map<string, Router>();
  let listener: Listener = () => undefined;

  return {
    /** O roteador da guia, criado na primeira vez, na rota que ela tem. */
    get(tab: Tab): Router {
      let router = routers.get(tab.id);
      if (!router) {
        router = createMemoryRouter(routes, { initialEntries: [tab.path] });
        router.subscribe((state) => {
          listener(tab.id, state);
        });
        routers.set(tab.id, router);
      }
      return router;
    },
    /** O roteador de uma guia já criada. */
    find: (id: string): Router | undefined => routers.get(id),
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
      }
    },
  };
}
