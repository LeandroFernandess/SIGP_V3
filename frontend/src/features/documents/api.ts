/* Documentos: `/api/v1/documents/` (RF11). */
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api";
import type { components } from "../../lib/api/schema";
import type { FileRules } from "../../lib/files";
import { useSectionWrite } from "../sections/sectionData";

/** Um documento guardado (o nome evita o `Document` do navegador). */
export type StoredDocument = components["schemas"]["Document"];
export type DocumentOptions = components["schemas"]["DocumentOptions"];
/** A família do arquivo, calculada pela API. */
export type FileKind = components["schemas"]["FileKindEnum"];

/** O que a API aceita, para avisar antes do envio (PRD §15.4, D-14). */
export const DOCUMENT_RULES: FileRules = {
  extensions: [
    "pdf",
    "jpg",
    "jpeg",
    "png",
    "webp",
    "gif",
    "avif",
    "heic",
    "heif",
    "docx",
    "xlsx",
    "xls",
    "ods",
    "csv",
  ],
  typesLabel: "PDF, imagem, DOCX, XLSX, XLS, ODS ou CSV",
  subject: "O arquivo",
  maxBytes: 10 * 1024 * 1024,
};

/** O atributo `accept`: por extensão, que é confiável também para HEIC e CSV. */
export const DOCUMENT_ACCEPT = DOCUMENT_RULES.extensions.map((item) => `.${item}`).join(",");

/** O download protegido: um endereço da mesma origem, com o cookie de sessão. */
export const downloadPath = (id: number) => `/api/v1/documents/${id}/download/`;

/** O que o formulário grava, além do arquivo. */
export interface DocumentValues {
  name: string;
  category: NonNullable<StoredDocument["category"]>;
  description: string;
}

/** O filtro da listagem; vazio é "todas". */
export type CategoryFilter = "" | DocumentValues["category"];

/** Uma página, filtrada e buscada pela API. A anterior fica na tela enquanto a nova chega. */
export function useDocuments(category: CategoryFilter, search: string, page: number) {
  const query = {
    category: category || undefined,
    search: search || undefined,
    page: page === 1 ? undefined : page,
  };
  return useQuery({
    queryKey: ["documents", "list", query],
    queryFn: ({ signal }) => api.get("/api/v1/documents/", { query, signal }),
    placeholderData: keepPreviousData,
  });
}

/** Categorias com os rótulos da API. */
export function useDocumentOptions() {
  return useQuery({
    queryKey: ["documents", "options"],
    queryFn: ({ signal }) => api.get("/api/v1/documents/options/", { signal }),
    staleTime: Infinity,
  });
}

/** Os campos e o arquivo como `multipart/form-data`. */
function multipart(values: Partial<DocumentValues>, file: File): FormData {
  const body = new FormData();
  for (const [name, value] of Object.entries(values)) body.append(name, value);
  body.append("file", file);
  return body;
}

/** O que gravar: sem `id`, um documento novo; na edição, só o que mudou. */
export interface DocumentWrite {
  id: number | undefined;
  values: Partial<DocumentValues>;
  /** Obrigatório ao criar; na edição, substitui o arquivo atual. */
  file: File | null;
}

/** Envia, edita ou substitui o arquivo. */
export function useSaveDocument() {
  return useSectionWrite("documents", ({ id, values, file }: DocumentWrite) => {
    if (id === undefined) {
      // Sem arquivo, quem recusa é a API, no campo.
      const body = file ? multipart(values, file) : (values as StoredDocument);
      return api.post("/api/v1/documents/", { body: body as FormData });
    }
    return api.patch("/api/v1/documents/{id}/", {
      path: { id },
      body: file ? multipart(values, file) : values,
    });
  });
}

export function useDeleteDocument() {
  return useSectionWrite("documents", (id: number) =>
    api.delete("/api/v1/documents/{id}/", { path: { id } }),
  );
}
