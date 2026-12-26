/* Regras de um envio conferidas antes de chamar a API (PRD §15.4). Quem decide é ela. */
import { fileSize } from "./format";

/** O que um envio aceita. */
export interface FileRules {
  /** Extensões aceitas, em minúsculas e sem ponto. */
  extensions: readonly string[];
  /** Os tipos aceitos, para a mensagem de recusa: "JPEG, PNG ou WebP". */
  typesLabel: string;
  /** Começa a mensagem de tamanho: "A foto". */
  subject: string;
  /** Limite em bytes. */
  maxBytes: number;
}

/** Por que o arquivo não pode ser enviado, ou `undefined` quando pode. */
export function fileProblem(file: File, rules: FileRules): string | undefined {
  const dot = file.name.lastIndexOf(".");
  const extension = dot < 0 ? "" : file.name.slice(dot + 1).toLowerCase();
  if (!rules.extensions.includes(extension)) {
    return `Tipo de arquivo não aceito. Envie ${rules.typesLabel}.`;
  }
  if (file.size === 0) return "O arquivo está vazio.";
  if (file.size > rules.maxBytes) {
    return `${rules.subject} deve ter no máximo ${fileSize(rules.maxBytes)}.`;
  }
  return undefined;
}
