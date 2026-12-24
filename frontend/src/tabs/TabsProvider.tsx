import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useReducer,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { createPath, NavigationType, type Navigator, type To } from "react-router";

import { currentPath, setAddress, setPopHandler } from "../app/address";
import { useToast } from "../components/toastContext";
import { useSections } from "../features/sections/catalog";
import { TabsContext, type TabsApi } from "./context";
import { describePath, sectionKeyOf } from "./paths";
import { canClose, isDirty, MAX_TABS, planOpen, tabsReducer, type OpenMode } from "./reducer";
import { createRouterRegistry } from "./routerRegistry";
import { TAB_ROUTES } from "./routes";
import { loadTabs, restoreTabs, saveTabs } from "./storage";
import { useTabShortcuts } from "./useTabShortcuts";

/** Posição da entrada no histórico do navegador, para saber se ele voltou ou avançou. */
const position = (state: unknown): number | undefined => {
  if (typeof state !== "object" || state === null || !("sigp" in state)) return undefined;
  return typeof state.sigp === "number" ? state.sigp : undefined;
};

/*
 * Só cresce enquanto o documento vive: as guias remontam depois de um novo login
 * e uma entrada antiga não pode parecer mais nova que as delas.
 */
let lastPosition = 0;

/** A posição da entrada atual; uma entrada sem marca recebe a próxima. */
function currentPosition(): number {
  const known = position(window.history.state);
  lastPosition = Math.max(lastPosition, known ?? lastPosition + 1);
  return known ?? lastPosition;
}

const toPath = (to: To) => (typeof to === "string" ? to : createPath(to));

/**
 * Estado central das guias (RF18, D-24): o reducer, os roteadores e o que liga a
 * guia ativa ao navegador (endereço, voltar, título, rolagem e atalhos).
 *
 * @param owner - código da conta; as guias salvas são só dela
 */
export function TabsProvider({ owner, children }: { owner: string; children: ReactNode }) {
  const toast = useToast();
  const sections = useSections();
  const [state, dispatch] = useReducer(tabsReducer, owner, (code) =>
    restoreTabs(loadTabs(code), currentPath()),
  );
  const [registry] = useState(() => createRouterRegistry(TAB_ROUTES));
  const [closingId, setClosingId] = useState<string>();
  const { tabs, activeId } = state;
  const activeIdRef = useRef(activeId);
  const [initialEntry] = useState(currentPosition);
  const entry = useRef(initialEntry);

  /** Reflete a guia ativa no endereço; `push` só para uma tela nova dela. */
  const reflect = useCallback((path: string, push: boolean) => {
    const added = push && path !== currentPath();
    if (added) entry.current = ++lastPosition;
    setAddress(path, { replace: !added, state: { sigp: entry.current } });
  }, []);

  useLayoutEffect(() => {
    activeIdRef.current = activeId;
    registry.listen((id, router) => {
      const path = createPath(router.location);
      dispatch({ type: "route", id, path });
      // Só a guia ativa mexe no endereço. O voltar do navegador (POP) já mudou a entrada.
      if (id === activeIdRef.current && path !== currentPath()) {
        reflect(path, router.historyAction === NavigationType.Push);
      }
    });
  }, [activeId, registry, reflect]);

  // Trocar de guia substitui a entrada atual: o voltar não passeia entre guias.
  useEffect(() => {
    const router = registry.find(activeId);
    if (router) reflect(createPath(router.state.location), false);
  }, [activeId, registry, reflect]);

  // Voltar e avançar do navegador agem no histórico da guia ativa (CA-18.5).
  useEffect(
    () =>
      setPopHandler((popped) => {
        const next = position(popped);
        const delta = next !== undefined && next > entry.current ? 1 : -1;
        if (next !== undefined) entry.current = next;
        const router = registry.find(activeIdRef.current);
        if (!router) return;
        reflect(createPath(router.state.location), false);
        void router.navigate(delta);
      }),
    [registry, reflect],
  );

  useEffect(() => {
    saveTabs(state, owner);
  }, [state, owner]);

  useEffect(() => {
    registry.prune(tabs);
  }, [tabs, registry]);

  // Cada guia tem a sua rolagem: a da janela é guardada e devolvida na troca.
  const scroll = useRef(new Map<string, number>());
  const scrolled = useRef(activeId);
  useEffect(() => {
    const remember = () => {
      scroll.current.set(activeIdRef.current, window.scrollY);
    };
    window.addEventListener("scroll", remember, { passive: true });
    return () => {
      window.removeEventListener("scroll", remember);
    };
  }, []);
  useLayoutEffect(() => {
    if (scrolled.current === activeId) return;
    scrolled.current = activeId;
    const target = scroll.current.get(activeId) ?? 0;
    if (window.scrollY !== target) window.scrollTo(0, target);
  }, [activeId]);

  // O título segue a guia ativa mesmo enquanto a tela dela carrega; depois, a tela o define.
  const activePath = tabs.find((tab) => tab.id === activeId)?.path ?? "/";
  const { label } = describePath(activePath, sections.data?.sections);
  useLayoutEffect(() => {
    document.title = `${label} — SIGP`;
  }, [activeId, label]);

  // Seção desativada: as guias dela fecham, com aviso (RF18.12).
  const wasEnabled = useRef<ReadonlySet<string>>(new Set());
  useEffect(() => {
    const list = sections.data?.sections;
    if (!list) return;
    const off = list.filter((section) => section.available && !section.enabled);
    const activeKey = sectionKeyOf(tabs.find((tab) => tab.id === activeId)?.path ?? "/");
    // Quem chega agora na rota de uma seção desativada vê a explicação (CA-03.4).
    const spare = activeKey && !wasEnabled.current.has(activeKey) ? activeId : undefined;
    wasEnabled.current = new Set(list.filter((item) => item.enabled).map((item) => item.key));
    for (const section of off) {
      const closed = tabs.filter(
        (tab) => tab.id !== spare && sectionKeyOf(tab.path) === section.key,
      ).length;
      if (closed === 0) continue;
      const what = closed === 1 ? "a guia dela foi fechada" : "as guias dela foram fechadas";
      toast({ tone: "warning", message: `A seção ${section.label} foi desativada; ${what}.` });
    }
    dispatch({
      type: "closeSections",
      keys: off.map((section) => section.key),
      ...(spare !== undefined && { spare }),
    });
  }, [sections.data, tabs, activeId, toast]);

  const open = useCallback(
    (path: string, mode: OpenMode) => {
      const plan = planOpen(state, path, mode);
      if (plan.kind === "limit") {
        toast({
          tone: "warning",
          message: `Limite de ${MAX_TABS} guias. Feche uma para abrir outra.`,
        });
        return;
      }
      dispatch({ type: "open", path, mode });
      if (plan.kind !== "navigate") return;
      const router = registry.find(plan.id);
      if (router) {
        void router.navigate(path, { replace: path === createPath(router.state.location) });
      }
    },
    [state, registry, toast],
  );

  const requestClose = useCallback(
    (id: string) => {
      if (isDirty(state, id)) setClosingId(id);
      else dispatch({ type: "close", id });
    },
    [state],
  );

  const setDirty = useCallback((id: string, form: string, dirty: boolean) => {
    dispatch({ type: "dirty", id, form, dirty });
  }, []);

  useTabShortcuts({ tabs, activeId, open, requestClose, dispatch });

  const navigator = useMemo<Navigator>(
    () => ({
      createHref: toPath,
      go: (delta) => {
        void registry.find(activeIdRef.current)?.navigate(delta);
      },
      push: (to) => {
        open(toPath(to), "active");
      },
      // O link para a rota atual vira `replace`; para as guias é o mesmo clique.
      replace: (to) => {
        open(toPath(to), "active");
      },
    }),
    [open, registry],
  );

  const value: TabsApi = {
    tabs,
    activeId,
    open,
    select: (id) => {
      dispatch({ type: "select", id });
    },
    requestClose,
    canClose: (id) => canClose(state, id),
    closing: tabs.find((tab) => tab.id === closingId),
    confirmClose: () => {
      if (closingId !== undefined) dispatch({ type: "close", id: closingId });
      setClosingId(undefined);
    },
    cancelClose: () => {
      setClosingId(undefined);
    },
    routerFor: (tab) => registry.get(tab),
    navigator,
    setDirty,
  };

  return <TabsContext value={value}>{children}</TabsContext>;
}
