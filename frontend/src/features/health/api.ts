/* Exames médicos e controles: `/api/v1/health/` (RF10). */
import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import type { FileRules } from "../../lib/files";
import { useSectionWrite } from "../sections/sectionData";

export type Exam = components["schemas"]["Exam"];
export type ExamResult = components["schemas"]["ExamResult"];
export type ResultStatus = components["schemas"]["ResultStatusEnum"];
export type ResultInput = components["schemas"]["ResultInput"];
export type ExamChoice = components["schemas"]["ExamChoice"];
export type HealthOptions = components["schemas"]["HealthOptions"];
export type Marker = components["schemas"]["Marker"];
export type HistoryPoint = components["schemas"]["HistoryPoint"];
export type MarkerHistory = components["schemas"]["MarkerHistory"];
export type ExamComparison = components["schemas"]["ExamComparison"];
export type ComparisonSide = components["schemas"]["ComparisonSide"];
export type ComparisonRow = components["schemas"]["ComparisonRow"];
export type PeriodRow = components["schemas"]["PeriodRow"];
export type PeriodFigures = components["schemas"]["PeriodFigures"];
export type AiRead = components["schemas"]["AiRead"];
export type Suggestion = components["schemas"]["Suggestion"];

/** O que o laudo pode ser, para avisar antes do envio (PRD §15.4, D-14). */
export const EXAM_RULES: FileRules = {
  extensions: ["pdf", "jpg", "jpeg", "png", "webp", "gif", "avif", "heic", "heif"],
  typesLabel: "PDF ou imagem (JPEG, PNG, WebP, GIF, AVIF ou HEIC)",
  subject: "O arquivo",
  maxBytes: 10 * 1024 * 1024,
};

/** O atributo `accept`, por extensão (confiável também para HEIC). */
export const EXAM_ACCEPT = EXAM_RULES.extensions.map((item) => `.${item}`).join(",");

/** O download protegido do laudo, da mesma origem. */
export const downloadPath = (id: number) => `/api/v1/health/exams/${id}/report/`;
/** "Abrir laudo": o mesmo arquivo, `inline` e em sandbox. */
export const openPath = (id: number) => `${downloadPath(id)}?inline=1`;

/** Um intervalo de datas; vazio não limita. */
export interface Period {
  from: string;
  to: string;
}

export const NO_PERIOD: Period = { from: "", to: "" };

/** O ano de calendário inteiro. */
export const calendarYear = (year: number): Period => ({
  from: `${year}-01-01`,
  to: `${year}-12-31`,
});

/** O ano que o período cobre por inteiro, de 1º de janeiro a 31 de dezembro. */
export function wholeYear({ from, to }: Period): number | undefined {
  const year = Number(from.slice(0, 4));
  const whole = calendarYear(year);
  return from === whole.from && to === whole.to ? year : undefined;
}

/** Se o fim vem antes do começo. */
export const periodInverted = ({ from, to }: Period) => from !== "" && to !== "" && to < from;

const periodQuery = ({ from, to }: Period) => ({
  from: from || undefined,
  to: to || undefined,
});

/** Uma página da lista de exames, filtrada pela API. */
export function useExams(period: Period, specialty: string, page: number) {
  const query = {
    ...periodQuery(period),
    specialty: specialty || undefined,
    page: page === 1 ? undefined : page,
  };
  return useQuery({
    queryKey: ["health", "list", query],
    queryFn: ({ signal }) => api.get("/api/v1/health/exams/", { query, signal }),
    placeholderData: keepPreviousData,
    enabled: !periodInverted(period),
  });
}

/** Um exame para editar. Sem cache: o formulário parte sempre do que está gravado. */
export function useExam(id: number | undefined) {
  return useQuery({
    queryKey: ["health", "exam", id],
    queryFn: ({ signal }) =>
      api.get("/api/v1/health/exams/{id}/", { path: { id: id ?? 0 }, signal }),
    enabled: id !== undefined,
    staleTime: 0,
    gcTime: 0,
  });
}

/** Especialidades e exames da pessoa, para o filtro e os seletores. */
export function useHealthOptions() {
  return useQuery({
    // Muda a cada exame gravado: fica fora da chave "options", que não é revalidada.
    queryKey: ["health", "filters"],
    queryFn: ({ signal }) => api.get("/api/v1/health/options/", { signal }),
  });
}

/** A consulta de marcadores: a mesma para o autocompletar e a conferência do nome. */
export function markersQuery(search: string, page = 1) {
  const query = { search: search.trim() || undefined, page: page === 1 ? undefined : page };
  return {
    queryKey: ["health", "markers", query],
    queryFn: ({ signal }: { signal: AbortSignal }) =>
      api.get("/api/v1/health/markers/", { query, signal }),
  };
}

/** Os marcadores da pessoa (autocompletar e escolha), 20 por página. */
export function useMarkers(search: string, page = 1, enabled = true) {
  return useQuery({ ...markersQuery(search, page), placeholderData: keepPreviousData, enabled });
}

export function useMarkerHistory(id: number, period: Period) {
  const query = periodQuery(period);
  return useQuery({
    queryKey: ["health", "history", id, query],
    queryFn: ({ signal }) =>
      api.get("/api/v1/health/markers/{id}/history/", { path: { id }, query, signal }),
    // Só o período muda a tela no lugar; trocar de marcador não mostra o anterior.
    placeholderData: (previous) => (previous?.marker.id === id ? previous : undefined),
    enabled: !periodInverted(period),
  });
}

export function useExamComparison(a: string, b: string) {
  const query = { a: Number(a), b: Number(b) };
  return useQuery({
    queryKey: ["health", "compare-exams", query],
    queryFn: ({ signal }) => api.get("/api/v1/health/compare/exams/", { query, signal }),
    enabled: a !== "" && b !== "" && a !== b,
  });
}

export function usePeriodComparison(first: Period, second: Period) {
  const query = { from1: first.from, to1: first.to, from2: second.from, to2: second.to };
  const complete = Object.values(query).every((value) => value !== "");
  return useQuery({
    queryKey: ["health", "compare-periods", query],
    queryFn: ({ signal }) => api.get("/api/v1/health/compare/periods/", { query, signal }),
    enabled: complete && !periodInverted(first) && !periodInverted(second),
  });
}

/** Os campos de texto do exame. */
export interface ExamValues {
  collected_on: string;
  name: string;
  specialty: string;
  lab: string;
  doctor: string;
  notes: string;
}

/** O que gravar: sem `id`, um exame novo; na edição, só o que mudou. */
export interface ExamWrite {
  id: number | undefined;
  values: Partial<ExamValues>;
  /** Sem ele, os resultados ficam como estão. */
  results?: ResultInput[] | undefined;
  /** Obrigatório ao criar; na edição, substitui o laudo. */
  file: File | null;
}

/** Com arquivo, `multipart` (os resultados em JSON); sem ele, JSON. */
function examBody({ values, results, file }: ExamWrite) {
  if (!file) return results ? { ...values, results } : values;
  const body = new FormData();
  for (const [name, value] of Object.entries(values)) body.append(name, value);
  if (results) body.append("results", JSON.stringify(results));
  body.append("report_file", file);
  return body;
}

export function useSaveExam() {
  return useSectionWrite("health", (write: ExamWrite) => {
    const body = examBody(write) as FormData;
    // Sem arquivo num exame novo, quem recusa é a API, no campo.
    return write.id === undefined
      ? api.post("/api/v1/health/exams/", { body })
      : api.patch("/api/v1/health/exams/{id}/", { path: { id: write.id }, body });
  });
}

export function useDeleteExam() {
  return useSectionWrite("health", (id: number) =>
    api.delete("/api/v1/health/exams/{id}/", { path: { id } }),
  );
}

/** Pede à IA as sugestões de um laudo gravado. Nada é salvo (RF10.3). */
export function useAiRead() {
  return useMutation({
    mutationFn: (id: number) => api.post("/api/v1/health/exams/{id}/ai-read/", { path: { id } }),
  });
}

export function useRenameMarker() {
  return useSectionWrite("health", ({ id, name }: { id: number; name: string }) =>
    api.patch("/api/v1/health/markers/{id}/", { path: { id }, body: { name } }),
  );
}

export function useMergeMarker() {
  return useSectionWrite("health", ({ id, target }: { id: number; target: number }) =>
    api.post("/api/v1/health/markers/{id}/merge/", { path: { id }, body: { target } }),
  );
}
