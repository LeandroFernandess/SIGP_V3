import { Button } from "../../components/Button";
import { Modal } from "../../components/Modal";
import { FormError } from "../../pages/auth/AuthLayout";
import { formError } from "../auth/forms";
import { useSaveConsents } from "./api";

/** Propriedades do {@link AiConsentDialog}. */
export interface AiConsentDialogProps {
  open: boolean;
  /** Os dois consentimentos foram gravados. */
  onAccepted: () => void;
  onClose: () => void;
}

/**
 * O pedido de consentimento antes da primeira leitura de um laudo (§15.9): diz o
 * que sai do SIGP e para quem, e deixa recusar e continuar digitando à mão.
 */
export function AiConsentDialog({ open, onAccepted, onClose }: AiConsentDialogProps) {
  const save = useSaveConsents();
  const close = () => {
    if (save.isPending) return;
    save.reset();
    onClose();
  };

  return (
    <Modal
      open={open}
      title="Ler o laudo com IA?"
      description="O laudo tem dados de saúde e, para ser lido, sai do SIGP."
      onClose={close}
      footer={
        <>
          <Button variant="secondary" onClick={close} disabled={save.isPending} data-autofocus="">
            Agora não
          </Button>
          <Button
            loading={save.isPending}
            onClick={() => {
              save.mutate({ ai: true, health_ai: true }, { onSuccess: onAccepted });
            }}
          >
            Aceitar e ler
          </Button>
        </>
      }
    >
      <p>
        O SIGP envia o texto ou as imagens das páginas do laudo ao Hermes, o agente de IA operado
        pelo autor no servidor do SIGP, que os repassa a um modelo do OpenCode Zen, hospedado nos
        Estados Unidos e na União Europeia.
      </p>
      <p className="text-fg-soft">
        Você confere cada valor antes de salvar. Dá para revogar em Configurações → Privacidade; os
        detalhes estão na Política de privacidade.
      </p>
      <FormError message={formError(save.error)} />
    </Modal>
  );
}
