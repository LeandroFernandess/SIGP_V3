import { useEffect, useRef, useState } from "react";

/**
 * A largura do elemento, acompanhando as mudanças. Sem `ResizeObserver` (testes) ou
 * escondido numa guia, fica a última conhecida, ou `fallback`.
 */
export function useElementWidth<Element extends HTMLElement>(fallback: number) {
  const ref = useRef<Element>(null);
  const [width, setWidth] = useState(fallback);

  useEffect(() => {
    const element = ref.current;
    if (!element || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(([entry]) => {
      const next = Math.floor(entry?.contentRect.width ?? 0);
      if (next > 0) setWidth(next);
    });
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, []);

  return [ref, width] as const;
}
