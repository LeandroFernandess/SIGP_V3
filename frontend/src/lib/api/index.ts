import { createApiClient } from "./client";
import type { paths } from "./schema";

export { ApiError, type ApiErrorBody } from "./client";

let unauthorizedHandler: (() => void) | undefined;

/**
 * Registra o que fazer quando a API responde 401.
 *
 * @returns função que desfaz o registro
 */
export function setUnauthorizedHandler(handler: () => void): () => void {
  unauthorizedHandler = handler;
  return () => {
    if (unauthorizedHandler === handler) unauthorizedHandler = undefined;
  };
}

/** Para as chamadas que não passam pelo {@link api} (allauth headless). */
export function notifyUnauthorized(): void {
  unauthorizedHandler?.();
}

/** Único cliente HTTP do app, tipado pelo OpenAPI. */
export const api = createApiClient<paths>({ onUnauthorized: () => unauthorizedHandler?.() });
