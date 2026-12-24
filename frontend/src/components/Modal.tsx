import { useId, useRef, type ReactNode, type Ref } from "react";
import { createPortal } from "react-dom";

import { useDialog } from "../hooks/useDialog";
import { useTabActive } from "../tabs/context";
import { IconButton } from "./IconButton";

/** Conteúdo de um diálogo. */
export interface ModalContentProps {
  title: string;
  description?: string | undefined;
  onClose: () => void;
  footer?: ReactNode;
  children?: ReactNode;
}

/** A caixa do diálogo, sem véu nem comportamento (ver {@link Modal}). */
export function ModalPanel({
  title,
  description,
  onClose,
  footer,
  children,
  ref,
}: ModalContentProps & { ref?: Ref<HTMLDivElement> }) {
  const titleId = useId();
  const descriptionId = useId();

  return (
    <div
      ref={ref}
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      aria-describedby={description ? descriptionId : undefined}
      tabIndex={-1}
      className="modal-enter flex max-h-full w-full max-w-lg flex-col gap-4 overflow-y-auto rounded-md border border-border bg-surface p-5 text-fg shadow-lg"
    >
      <div className="flex items-start justify-between gap-3">
        <h2 id={titleId} className="pt-1.5 text-xl font-semibold">
          {title}
        </h2>
        <IconButton icon="close" label="Fechar" onClick={onClose} />
      </div>
      {description && (
        <p id={descriptionId} className="text-fg-soft">
          {description}
        </p>
      )}
      {children}
      {footer && <div className="flex flex-wrap justify-end gap-2">{footer}</div>}
    </div>
  );
}

/** Propriedades do {@link Modal}. */
export interface ModalProps extends ModalContentProps {
  open: boolean;
}

function OpenModal(props: ModalContentProps) {
  const ref = useRef<HTMLDivElement>(null);
  useDialog(ref, true, props.onClose);

  return (
    <div
      data-scroll-lock=""
      className="fixed inset-0 z-50 flex items-end justify-center p-3 sm:items-center"
    >
      {/* Clicar fora fecha; pelo teclado, Esc e o botão "Fechar" fazem o mesmo. */}
      <div
        aria-hidden="true"
        className="fade-enter absolute inset-0 bg-scrim"
        onClick={props.onClose}
      />
      {/* Só a caixa recebe o ponteiro: ao lado dela o clique chega ao véu. */}
      <div className="pointer-events-none relative flex max-h-full w-full justify-center *:pointer-events-auto">
        <ModalPanel {...props} ref={ref} />
      </div>
    </div>
  );
}

/**
 * Diálogo modal: foco preso, Esc fecha e o foco volta a quem abriu. Numa guia
 * oculta ele espera: senão prenderia o teclado sem aparecer.
 */
export function Modal({ open, ...props }: ModalProps) {
  const active = useTabActive();
  return open && active ? createPortal(<OpenModal {...props} />, document.body) : null;
}
