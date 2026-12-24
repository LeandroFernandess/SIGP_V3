import { useCallback, useId, useRef, useState, type RefObject } from "react";

import { Icon } from "../icons/Icon";
import { cx } from "../lib/cx";
import { Button } from "./Button";
import { BUTTON_BASE, BUTTON_VARIANTS } from "./buttonStyles";
import { FieldError } from "./Field";

const MEGABYTE = 1024 * 1024;

/** Propriedades do {@link ImageUpload}. */
export interface ImageUploadProps {
  /** Texto do botão que abre a escolha do arquivo. */
  label: string;
  /** Extensões aceitas, em minúsculas e sem ponto. */
  extensions: readonly string[];
  /** Atributo `accept` do campo (tipos MIME). */
  accept: string;
  /** Os tipos aceitos, para a mensagem de recusa: "JPEG, PNG ou WebP". */
  typesLabel: string;
  /** Começa a mensagem de tamanho: "A foto". */
  subject: string;
  /** Limite em bytes. */
  maxBytes: number;
  previewAlt: string;
  hint?: string | undefined;
  /** O arquivo escolhido e ainda não enviado. */
  file: File | null;
  /** Recebe o arquivo aceito, ou `null` ao descartar ou recusar. */
  onChange: (file: File | null) => void;
  /** Recusa devolvida pela API. */
  error?: string | undefined;
  disabled?: boolean;
  /** Para devolver o foco ao campo depois de salvar. */
  inputRef?: RefObject<HTMLInputElement | null> | undefined;
}

const formatNumber = (value: number) => value.toLocaleString("pt-BR", { maximumFractionDigits: 1 });

function formatSize(bytes: number): string {
  if (bytes >= MEGABYTE) return `${formatNumber(bytes / MEGABYTE)} MB`;
  return `${formatNumber(Math.max(1, Math.round(bytes / 1024)))} KB`;
}

/** A imagem escolhida, antes do envio. */
function Preview({ file, alt }: { file: File; alt: string }) {
  const [broken, setBroken] = useState(false);
  // O endereço temporário vive enquanto a imagem está na tela.
  const attach = useCallback(
    (image: HTMLImageElement) => {
      const url = URL.createObjectURL(file);
      image.src = url;
      return () => {
        URL.revokeObjectURL(url);
      };
    },
    [file],
  );

  if (broken) return <p className="text-sm text-muted">Não foi possível mostrar a prévia.</p>;
  return (
    <img
      ref={attach}
      alt={alt}
      onError={() => {
        setBroken(true);
      }}
      className="size-24 shrink-0 rounded-full border border-border object-cover"
    />
  );
}

/**
 * Escolha de uma imagem para envio, com prévia. Avisa sobre tipo e tamanho antes
 * de enviar; quem decide de fato é a API, que confere o conteúdo.
 */
export function ImageUpload({
  label,
  extensions,
  accept,
  typesLabel,
  subject,
  maxBytes,
  previewAlt,
  hint,
  file,
  onChange,
  error,
  disabled = false,
  inputRef,
}: ImageUploadProps) {
  const id = useId();
  const ownRef = useRef<HTMLInputElement>(null);
  const input = inputRef ?? ownRef;
  const [refusal, setRefusal] = useState<string>();
  // Cada escolha é uma prévia nova, mesmo que o nome se repita.
  const [choice, setChoice] = useState(0);
  const message = refusal ?? error;
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = message ? `${id}-error` : undefined;

  const problem = (chosen: File): string | undefined => {
    const dot = chosen.name.lastIndexOf(".");
    const extension = dot < 0 ? "" : chosen.name.slice(dot + 1).toLowerCase();
    if (!extensions.includes(extension)) return `Tipo de arquivo não aceito. Envie ${typesLabel}.`;
    if (chosen.size === 0) return "O arquivo está vazio.";
    if (chosen.size > maxBytes) {
      return `${subject} deve ter no máximo ${formatNumber(maxBytes / MEGABYTE)} MB.`;
    }
    return undefined;
  };

  return (
    <div className="flex flex-col gap-3">
      {file && (
        <div className="flex items-center gap-3">
          <Preview key={choice} file={file} alt={previewAlt} />
          <p className="min-w-0 text-sm break-all text-fg-soft">
            {file.name} ({formatSize(file.size)})
          </p>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-3">
        {/* O campo nativo fica fora da vista, mas no teclado; o rótulo é o botão. */}
        <input
          ref={input}
          id={id}
          type="file"
          accept={accept}
          disabled={disabled}
          className="peer sr-only"
          aria-invalid={message ? true : undefined}
          aria-describedby={[hintId, errorId].filter(Boolean).join(" ") || undefined}
          onChange={(event) => {
            const chosen = event.target.files?.[0];
            // Sem isto, escolher o mesmo arquivo de novo não avisaria.
            event.target.value = "";
            if (!chosen) return;
            const next = problem(chosen);
            setRefusal(next);
            setChoice((count) => count + 1);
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
        {file && (
          <Button
            variant="ghost"
            disabled={disabled}
            onClick={() => {
              setRefusal(undefined);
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
      <div role="alert" className="empty:-mt-3">
        {message && <FieldError id={`${id}-error`} message={message} />}
      </div>
    </div>
  );
}
