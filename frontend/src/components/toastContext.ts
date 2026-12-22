import { createContext, useContext } from "react";

/** Sentido de um aviso. */
export type ToastTone = "success" | "error" | "warning";

/** O que se pede ao mostrar um aviso. */
export interface ToastInput {
  tone: ToastTone;
  message: string;
}

export const ToastContext = createContext<((toast: ToastInput) => void) | null>(null);

/** Mostra um aviso (PRD §11.2). Exige o `ToastProvider` acima na árvore. */
export function useToast(): (toast: ToastInput) => void {
  const show = useContext(ToastContext);
  if (!show) throw new Error("useToast precisa do ToastProvider.");
  return show;
}
