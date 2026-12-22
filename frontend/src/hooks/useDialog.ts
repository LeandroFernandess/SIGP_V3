import { useEffect, useRef, type RefObject } from "react";

const FOCUSABLE =
  'a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])';

// Camadas abertas, da mais antiga à mais nova: só a do topo responde ao teclado.
const layers: HTMLElement[] = [];

function focusable(container: HTMLElement): HTMLElement[] {
  return [...container.querySelectorAll<HTMLElement>(FOCUSABLE)].filter(
    // checkVisibility descarta o que o CSS escondeu; o jsdom não o implementa.
    (element) => (element as Partial<HTMLElement>).checkVisibility?.() ?? true,
  );
}

/**
 * Comportamento de camada modal (WAI-ARIA dialog): leva o foco para dentro,
 * prende o Tab, fecha com Esc e devolve o foco a quem abriu.
 *
 * O foco inicial vai para o elemento com `data-autofocus`, se houver.
 *
 * @param ref - contêiner da camada
 * @param open - se a camada está aberta
 * @param onClose - chamada no Esc
 */
export function useDialog(
  ref: RefObject<HTMLElement | null>,
  open: boolean,
  onClose: () => void,
): void {
  const close = useRef(onClose);
  useEffect(() => {
    close.current = onClose;
  });

  useEffect(() => {
    const container = ref.current;
    if (!open || !container) return;
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    layers.push(container);
    const initial =
      container.querySelector<HTMLElement>("[data-autofocus]") ??
      focusable(container)[0] ??
      container;
    initial.focus();

    const onKeyDown = (event: KeyboardEvent) => {
      if (layers.at(-1) !== container) return;
      if (event.key === "Escape") {
        event.preventDefault();
        close.current();
        return;
      }
      if (event.key !== "Tab") return;
      const items = focusable(container);
      const first = items[0];
      const last = items.at(-1);
      if (!first || !last) {
        event.preventDefault();
        return;
      }
      const active = document.activeElement;
      const outside = !container.contains(active);
      if (event.shiftKey && (active === first || active === container || outside)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (active === last || outside)) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown);

    return () => {
      document.removeEventListener("keydown", onKeyDown);
      layers.splice(layers.indexOf(container), 1);
      opener?.focus();
    };
  }, [ref, open]);
}
