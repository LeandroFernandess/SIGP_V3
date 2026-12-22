import type { components } from "../../lib/api/schema";

/** Resposta de `GET /api/v1/auth/session/`. */
export type SessionData = components["schemas"]["Session"];

/** Chave da sessão no cache do TanStack Query. */
export const SESSION_KEY = ["session"] as const;
