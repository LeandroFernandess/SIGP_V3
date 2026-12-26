import { useId, useState, type ReactNode } from "react";

import { Button } from "./Button";
import { Input } from "./Input";
import { Modal } from "./Modal";

/** Propriedades do {@link ConfirmModal}. */
export interface ConfirmModalProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  /** Texto que a pessoa precisa digitar para liberar a confirmação. */
  confirmationText?: string;
  loading?: boolean;
  /** Detalhes do que será perdido, acima do campo de confirmação. */
  children?: ReactNode;
  onConfirm: () => void;
  onCancel: () => void;
}

function Confirmation({
  title,
  description,
  confirmLabel = "Excluir",
  confirmationText,
  loading = false,
  children,
  onConfirm,
  onCancel,
}: Omit<ConfirmModalProps, "open">) {
  const formId = useId();
  const [typed, setTyped] = useState("");
  const allowed = confirmationText === undefined || typed.trim() === confirmationText;
  // Com a ação em andamento, Esc, véu e botões não podem fingir um cancelamento.
  const cancel = () => {
    if (!loading) onCancel();
  };

  return (
    <Modal
      open
      title={title}
      description={description}
      onClose={cancel}
      footer={
        <>
          {/* Sem campo para digitar, o foco começa na opção segura. */}
          <Button
            variant="secondary"
            onClick={cancel}
            disabled={loading}
            data-autofocus={confirmationText === undefined ? "" : undefined}
          >
            Cancelar
          </Button>
          <Button
            type="submit"
            form={formId}
            variant="danger"
            disabled={!allowed}
            loading={loading}
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      {children && <div className="flex flex-col gap-2">{children}</div>}
      <form
        id={formId}
        onSubmit={(event) => {
          event.preventDefault();
          // O portal não isola o evento no React: sem isto, confirmar também enviaria o
          // formulário de onde o diálogo foi aberto.
          event.stopPropagation();
          if (allowed && !loading) onConfirm();
        }}
      >
        {confirmationText !== undefined && (
          <Input
            data-autofocus=""
            label={`Digite "${confirmationText}" para confirmar`}
            autoComplete="off"
            value={typed}
            onChange={(event) => {
              setTyped(event.target.value);
            }}
          />
        )}
      </form>
    </Modal>
  );
}

/** Confirmação de ação destrutiva, opcionalmente digitando um texto (D-09). */
export function ConfirmModal({ open, ...props }: ConfirmModalProps) {
  // Montado só quando aberto: o texto digitado não sobra para a próxima vez.
  return open ? <Confirmation {...props} /> : null;
}
