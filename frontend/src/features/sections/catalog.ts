/* Catálogo de seções vindo da API (RF03): consultas, gravação e ícones. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ICONS, type IconName } from "../../icons/registry";
import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import { SESSION_KEY, type SessionData } from "../auth/session";
import { DASHBOARD_KEY } from "../dashboard/api";

/** Uma seção do catálogo, com o que a pessoa escolheu. */
export type Section = components["schemas"]["Section"];
export type SectionList = components["schemas"]["SectionList"];
export type SectionImpact = components["schemas"]["SectionImpact"];
export type SectionsUpdate = components["schemas"]["SectionsUpdate"];

export const SECTIONS_KEY = ["sections"] as const;

/** Ícone do registro com o nome vindo da API; um nome desconhecido vira `info`. */
export function sectionIcon(name: string): IconName {
  if (Object.hasOwn(ICONS, name)) return name as IconName;
  console.warn(`Ícone de seção desconhecido no registro: ${name}`);
  return "info";
}

/** Seções que podem ser escolhidas, na ordem do catálogo (RF03.8). */
export const availableSections = (data: SectionList | undefined): Section[] =>
  data?.sections.filter((section) => section.available) ?? [];

/** Chaves das seções ativas, na ordem do catálogo. */
export const enabledKeys = (data: SectionList | undefined): string[] =>
  availableSections(data)
    .filter((section) => section.enabled)
    .map((section) => section.key);

/** `GET /api/v1/sections/`. */
export function useSections() {
  return useQuery({
    queryKey: SECTIONS_KEY,
    queryFn: ({ signal }) => api.get("/api/v1/sections/", { signal }),
  });
}

/** O que a desativação apagaria. Sempre consultado na hora. */
export const fetchImpact = (key: string) =>
  api.get("/api/v1/sections/{key}/impact/", { path: { key } });

/**
 * `PUT /api/v1/sections/` com o conjunto completo de seções ativas. A resposta já
 * atualiza o catálogo (sidebar) e o estado do onboarding na sessão.
 */
export function useSaveSections() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: SectionsUpdate) => api.put("/api/v1/sections/", { body }),
    onSuccess: async (data) => {
      await queryClient.cancelQueries({ queryKey: SECTIONS_KEY });
      queryClient.setQueryData<SectionList>(SECTIONS_KEY, data);
      // Desativar apagou os dados: o que estava em memória não vale mais. As
      // consultas de cada seção começam pela chave dela.
      for (const section of data.sections) {
        if (!section.enabled) queryClient.removeQueries({ queryKey: [section.key] });
      }
      void queryClient.invalidateQueries({ queryKey: DASHBOARD_KEY });
      queryClient.setQueryData<SessionData>(SESSION_KEY, (session) =>
        session?.user
          ? {
              ...session,
              user: { ...session.user, onboarding_completed: data.onboarding_completed },
            }
          : session,
      );
      void queryClient.invalidateQueries({ queryKey: SESSION_KEY });
    },
  });
}
