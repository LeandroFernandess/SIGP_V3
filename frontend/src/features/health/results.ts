/*
 * As linhas digitadas na tabela de resultados: o texto dos campos, a conferência
 * local (a mesma da API) e a tradução para o que ela recebe. A revisão das
 * sugestões da IA (Sprint 9C) usa o mesmo modelo.
 */
import { ApiError } from "../../lib/api";
import { decimalInput, parseDecimal } from "../../lib/format";
import type { ExamResult, ResultInput, Suggestion } from "./api";

/** Uma linha em edição: o que está escrito nos campos. */
export interface ResultDraft {
  /** Identifica a linha enquanto a tela vive; não vai para a API. */
  key: string;
  marker: string;
  value: string;
  unit: string;
  referenceMin: string;
  referenceMax: string;
  notes: string;
  /** Por que a sugestão da IA pede conferência; some quando a linha é mexida. */
  reviewReasons?: readonly string[] | undefined;
}

export type ResultField = "marker" | "value" | "unit" | "reference_min" | "reference_max" | "notes";

/** Os erros, por linha (`key`) e campo da API. */
export type ResultErrors = Record<string, Partial<Record<ResultField, string>> | undefined>;

const FIELDS: readonly ResultField[] = [
  "marker",
  "value",
  "unit",
  "reference_min",
  "reference_max",
  "notes",
];
const NOT_A_NUMBER = "Digite um número, como 92, 0,85 ou 7500 (sem ponto de milhar).";

let lastKey = 0;
const nextKey = () => `r${(lastKey += 1)}`;

export const emptyDraft = (): ResultDraft => ({
  key: nextKey(),
  marker: "",
  value: "",
  unit: "",
  referenceMin: "",
  referenceMax: "",
  notes: "",
});

export const draftsFrom = (results: readonly ExamResult[]): ResultDraft[] =>
  results.map((result) => ({
    key: nextKey(),
    marker: result.marker,
    value: decimalInput(result.value),
    unit: result.unit,
    referenceMin: decimalInput(result.reference_min),
    referenceMax: decimalInput(result.reference_max),
    notes: result.notes,
  }));

/** O número que a API devolveu; o que ela não entendeu vem como estava no laudo. */
const suggested = (value: string | null) =>
  value && /^-?\d+(\.\d+)?$/.test(value) ? decimalInput(value) : (value ?? "");

/** As sugestões da leitura por IA como linhas da tabela, para a pessoa conferir. */
export const draftsFromSuggestions = (suggestions: readonly Suggestion[]): ResultDraft[] =>
  suggestions.map((item) => ({
    key: nextKey(),
    marker: item.marker,
    value: suggested(item.value),
    unit: item.unit,
    referenceMin: suggested(item.reference_min),
    referenceMax: suggested(item.reference_max),
    notes: "",
    reviewReasons: item.needs_review ? item.review_reasons : undefined,
  }));

const texts = (draft: ResultDraft) => [
  draft.marker,
  draft.value,
  draft.unit,
  draft.referenceMin,
  draft.referenceMax,
  draft.notes,
];

/** Uma linha sem nada escrito não conta. */
export const isBlank = (draft: ResultDraft) => texts(draft).every((text) => text.trim() === "");

/** O que está escrito, para saber se algo mudou. */
export const fingerprint = (drafts: readonly ResultDraft[]) =>
  JSON.stringify(drafts.filter((draft) => !isBlank(draft)).map(texts));

/**
 * Confere as linhas preenchidas e monta o que a API recebe.
 *
 * @returns os resultados, os erros por linha e a `key` de cada item enviado, na
 *   ordem (é por ela que o erro `results.<índice>` da API volta à linha certa)
 */
export function checkDrafts(drafts: readonly ResultDraft[]) {
  const results: ResultInput[] = [];
  const keys: string[] = [];
  const errors: ResultErrors = {};

  for (const draft of drafts) {
    if (isBlank(draft)) continue;
    const found: Partial<Record<ResultField, string>> = {};
    const value = parseDecimal(draft.value);
    const min = parseDecimal(draft.referenceMin);
    const max = parseDecimal(draft.referenceMax);
    if (!draft.marker.trim()) found.marker = "Informe o marcador.";
    if (value === null) found.value = "Informe o valor.";
    if (value === undefined) found.value = NOT_A_NUMBER;
    if (!draft.unit.trim()) found.unit = "Informe a unidade.";
    if (min === undefined) found.reference_min = NOT_A_NUMBER;
    if (max === undefined) found.reference_max = NOT_A_NUMBER;
    if (min && max && Number(min) > Number(max)) {
      found.reference_max = "A referência máxima não pode ser menor que a mínima.";
    }
    if (Object.keys(found).length > 0) errors[draft.key] = found;
    keys.push(draft.key);
    results.push({
      marker: draft.marker.trim(),
      value: value ?? "",
      unit: draft.unit.trim(),
      reference_min: min ?? null,
      reference_max: max ?? null,
      notes: draft.notes.trim(),
    });
  }
  return { results, keys, errors };
}

/** Os erros `results.<índice>.<campo>` da API, levados às linhas que foram enviadas. */
export function apiResultErrors(error: Error | null, keys: readonly string[]): ResultErrors {
  if (!(error instanceof ApiError)) return {};
  const errors: ResultErrors = {};
  keys.forEach((key, index) => {
    for (const field of FIELDS) {
      const message = error.fields[`results.${index}.${field}`]?.join(" ");
      if (message) errors[key] = { ...errors[key], [field]: message };
    }
  });
  return errors;
}
