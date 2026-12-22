import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";

import { Icon } from "../icons/Icon";
import type { IconName } from "../icons/registry";
import { cx } from "../lib/cx";
import { IconButton } from "./IconButton";
import { ToastContext, type ToastInput, type ToastTone } from "./toastContext";

/** Tempo na tela dos avisos que somem sozinhos. Erros ficam até serem fechados. */
export const TOAST_DURATION_MS = 6000;

const TONES: Record<ToastTone, { icon: IconName; className: string; prefix: string }> = {
  success: { icon: "check-circle", className: "text-success", prefix: "Sucesso" },
  error: { icon: "alert-circle", className: "text-danger", prefix: "Erro" },
  warning: { icon: "alert-triangle", className: "text-warning", prefix: "Atenção" },
};

/** Propriedades do {@link Toast}. */
export interface ToastProps extends ToastInput {
  onClose: () => void;
}

/** Um aviso: ícone, texto e botão de fechar. O tempo pausa com mouse ou foco. */
export function Toast({ tone, message, onClose }: ToastProps) {
  const [paused, setPaused] = useState(false);
  const close = useRef(onClose);
  useEffect(() => {
    close.current = onClose;
  });

  useEffect(() => {
    if (tone === "error" || paused) return;
    const timer = setTimeout(() => {
      close.current();
    }, TOAST_DURATION_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [tone, paused]);

  const pause = () => {
    setPaused(true);
  };
  const resume = () => {
    setPaused(false);
  };

  return (
    <div
      onMouseEnter={pause}
      onMouseLeave={resume}
      onFocus={pause}
      onBlur={resume}
      className="status-enter pointer-events-auto flex items-start gap-2 rounded-md border border-border-strong bg-surface py-1 pr-1 pl-3 text-fg shadow-md"
    >
      <Icon name={TONES[tone].icon} className={cx("mt-3", TONES[tone].className)} />
      <p className="min-w-0 flex-1 py-2.5 break-words">
        <span className="sr-only">{TONES[tone].prefix}: </span>
        {message}
      </p>
      <IconButton icon="close" label="Fechar aviso" onClick={onClose} />
    </div>
  );
}

/** Guarda os avisos abertos e os anuncia ao leitor de tela. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<(ToastInput & { id: number })[]>([]);
  const nextId = useRef(0);
  const show = useCallback((toast: ToastInput) => {
    nextId.current += 1;
    const id = nextId.current;
    setToasts((current) => [...current, { ...toast, id }]);
  }, []);

  const region = (errors: boolean) =>
    toasts
      .filter((toast) => (toast.tone === "error") === errors)
      .map(({ id, ...toast }) => (
        <Toast
          key={id}
          {...toast}
          onClose={() => {
            setToasts((current) => current.filter((item) => item.id !== id));
          }}
        />
      ));

  return (
    <ToastContext value={show}>
      {children}
      {/* As regiões existem antes do aviso, para o leitor de tela anunciá-lo. */}
      <div className="pointer-events-none fixed inset-x-3 top-18 z-60 flex flex-col gap-2 sm:left-auto sm:w-96">
        <div role="alert" className="flex flex-col gap-2">
          {region(true)}
        </div>
        <div role="status" className="flex flex-col gap-2">
          {region(false)}
        </div>
      </div>
    </ToastContext>
  );
}
