/* Confirmação da senha atual antes de uma ação sensível (RF01.10). */
import { useMutation } from "@tanstack/react-query";
import { useId, useState } from "react";

import { Button } from "../../components/Button";
import { Input } from "../../components/Input";
import { Modal } from "../../components/Modal";
import { api } from "../../lib/api";
import { fieldError, formError, useFocusOnError } from "./forms";
import { useSession } from "./sessionContext";

/** Propriedades do {@link ReauthModal}. */
export interface ReauthModalProps {
  open: boolean;
  /** O que a ação faz, para a pessoa saber o que está confirmando. */
  description: string;
  onConfirmed: () => void;
  onCancel: () => void;
}

function ReauthDialog({ description, onConfirmed, onCancel }: Omit<ReauthModalProps, "open">) {
  const formId = useId();
  const { refresh } = useSession();
  const [password, setPassword] = useState("");
  const reauth = useMutation({
    mutationFn: (current: string) =>
      api.post("/api/v1/auth/reauth/", { body: { password: current } }),
    onSuccess: () => {
      // `session/` passa a dizer que a confirmação vale; a tela mostra o próximo passo.
      refresh();
      onConfirmed();
    },
  });
  const form = useFocusOnError(reauth.error);
  const failure = formError(reauth.error);

  return (
    <Modal
      open
      title="Confirme sua senha"
      description={description}
      onClose={() => {
        if (!reauth.isPending) onCancel();
      }}
      footer={
        <>
          <Button variant="secondary" onClick={onCancel} disabled={reauth.isPending}>
            Cancelar
          </Button>
          <Button
            type="submit"
            form={formId}
            disabled={password.length === 0}
            loading={reauth.isPending}
          >
            Confirmar
          </Button>
        </>
      }
    >
      <form
        id={formId}
        ref={form}
        noValidate
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (!reauth.isPending) reauth.mutate(password);
        }}
      >
        {failure && (
          <p role="alert" className="text-danger">
            {failure}
          </p>
        )}
        <Input
          data-autofocus=""
          label="Senha atual"
          name="password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
          error={fieldError(reauth.error, "password")}
        />
      </form>
    </Modal>
  );
}

/**
 * Pede a senha atual e grava a confirmação na sessão, válida por 5 minutos.
 * Fecha ao confirmar: quem abriu segue para a ação.
 */
export function ReauthModal({ open, ...props }: ReauthModalProps) {
  // Montado só quando aberto: a senha digitada não sobra para a próxima vez.
  return open ? <ReauthDialog {...props} /> : null;
}
