import { useEffect, useRef } from "react";

import { ApiError } from "../../lib/api";

const UNEXPECTED = "Algo deu errado. Tente novamente em instantes.";

/** Mensagem de um campo, vinda do envelope de erro da API. */
export function fieldError(error: Error | null, name: string): string | undefined {
  return error instanceof ApiError ? error.fields[name]?.join(" ") : undefined;
}

/** Mensagem do formulário todo: só quando a API não apontou nenhum campo. */
export function formError(error: Error | null): string | undefined {
  if (!error) return undefined;
  if (!(error instanceof ApiError)) return UNEXPECTED;
  return Object.keys(error.fields).length === 0 ? error.message : undefined;
}

/** Leva o foco ao primeiro campo com erro, para teclado e leitor de tela. */
export function useFocusOnError(error: Error | null) {
  const form = useRef<HTMLFormElement>(null);
  useEffect(() => {
    if (error) form.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
  }, [error]);
  return form;
}

/** Valor de texto de um campo do formulário. */
export function textValue(data: FormData, name: string): string {
  const value = data.get(name);
  return typeof value === "string" ? value : "";
}
