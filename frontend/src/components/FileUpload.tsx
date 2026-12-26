import { useId, useRef, useState, type RefObject } from "react";

import { Icon } from "../icons/Icon";
import { cx } from "../lib/cx";
import { fileProblem, type FileRules } from "../lib/files";
import { fileSize } from "../lib/format";
import { Button } from "./Button";
import { BUTTON_BASE, BUTTON_VARIANTS } from "./buttonStyles";
import { FieldError } from "./Field";

/** Propriedades do {@link FileUpload}. */
export interface FileUploadProps extends FileRules {
  /** Nome do campo, visível acima do botão. */
  title: string;
  /** Texto do botão que abre a escolha do arquivo. */
  label: string;
  /** Atributo `accept` do campo. */
  accept: string;
  hint?: string | undefined;
  required?: boolean | undefined;
  /** Arquivo já guardado, na edição: fica como está enquanto nada for escolhido. */
  current?: { name: string; size: number } | undefined;
  /** O arquivo escolhido e ainda não enviado. */
  file: File | null;
  /** Recebe o arquivo aceito, ou `null` ao descartar ou recusar. */
  onChange: (file: File | null) => void;
  /** A recusa local pendente, ou `undefined` quando não há. */
  onRefusal?: ((message: string | undefined) => void) | undefined;
  /** Recusa devolvida pela API. */
  error?: string | undefined;
  disabled?: boolean;
  /** Para levar o foco ao campo. */
  inputRef?: RefObject<HTMLInputElement | null> | undefined;
}

/**
 * Escolha de um arquivo para envio, com nome e tamanho. Avisa sobre tipo e
 * tamanho antes de enviar; quem decide de fato é a API, que confere o conteúdo.
 */
export function FileUpload({
  title,
  label,
  accept,
  extensions,
  typesLabel,
  subject,
  maxBytes,
  hint,
  required,
  current,
  file,
  onChange,
  onRefusal,
  error,
  disabled = false,
  inputRef,
}: FileUploadProps) {
  const id = useId();
  const ownRef = useRef<HTMLInputElement>(null);
  const input = inputRef ?? ownRef;
  const [refusal, setRefusal] = useState<string>();
  const message = refusal ?? error;
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = message ? `${id}-error` : undefined;

  const refuse = (next: string | undefined) => {
    setRefusal(next);
    onRefusal?.(next);
  };

  return (
    <div role="group" aria-labelledby={`${id}-title`} className="flex flex-col gap-2">
      <span id={`${id}-title`} className="text-sm font-semibold">
        {title}
        {required && (
          <span aria-hidden="true" className="text-danger">
            {" *"}
          </span>
        )}
      </span>
      {current && (
        <p className="text-sm break-all text-fg-soft">
          Arquivo atual: {current.name} ({fileSize(current.size)})
        </p>
      )}
      {file && (
        <p className="text-sm break-all">
          {current ? "Substituir por: " : ""}
          {file.name} ({fileSize(file.size)})
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        {/* O campo nativo fica fora da vista, mas no teclado; o rótulo é o botão. */}
        <input
          ref={input}
          id={id}
          type="file"
          accept={accept}
          required={required}
          disabled={disabled}
          className="peer sr-only"
          aria-invalid={message ? true : undefined}
          aria-describedby={[hintId, errorId].filter(Boolean).join(" ") || undefined}
          onChange={(event) => {
            const chosen = event.target.files?.[0];
            // Sem isto, escolher o mesmo arquivo de novo não avisaria.
            event.target.value = "";
            if (!chosen) return;
            const next = fileProblem(chosen, { extensions, typesLabel, subject, maxBytes });
            refuse(next);
            onChange(next ? null : chosen);
          }}
        />
        <label
          htmlFor={id}
          className={cx(
            BUTTON_BASE,
            BUTTON_VARIANTS.secondary,
            "cursor-pointer px-5 peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2",
            "peer-focus-visible:outline-primary peer-disabled:cursor-default peer-disabled:opacity-60",
          )}
        >
          <Icon name="upload" size={16} />
          {label}
        </label>
        {(file || refusal) && (
          <Button
            variant="ghost"
            disabled={disabled}
            onClick={() => {
              refuse(undefined);
              onChange(null);
              input.current?.focus();
            }}
          >
            Descartar
          </Button>
        )}
      </div>
      {hint && (
        <p id={hintId} className="text-sm text-muted">
          {hint}
        </p>
      )}
      {/* A região existe antes da mensagem, para o leitor de tela anunciar. */}
      <div role="alert" className="empty:-mt-2">
        {message && <FieldError id={`${id}-error`} message={message} />}
      </div>
    </div>
  );
}
