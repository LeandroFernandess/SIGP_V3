import { useEffect, useRef, useState } from "react";

import { Button } from "../../components/Button";
import { ConfirmModal } from "../../components/ConfirmModal";
import { Spinner } from "../../components/Spinner";
import { ApiError } from "../../lib/api";
import { day } from "../../lib/format";
import { FormError } from "../../pages/auth/AuthLayout";
import { AiConsentDialog } from "../ai/AiConsentDialog";
import { useAiStatus } from "../ai/api";
import { formError } from "../auth/forms";
import { ExternalLink } from "../sections/ExternalLink";
import { openPath, useAiRead, type AiRead, type Exam } from "./api";

const needsConsent = (error: Error) =>
  error instanceof ApiError && error.code === "ai_consent_required";

/** O que dizer depois que as sugestões entraram na tabela. */
function summary(reading: AiRead, exam: Exam) {
  const total = reading.results.length;
  const flagged = reading.results.filter((item) => item.needs_review).length;
  const parts = [
    total === 1 ? "1 resultado sugerido pela IA." : `${total} resultados sugeridos pela IA.`,
  ];
  if (flagged > 0) {
    parts.push(flagged === 1 ? "1 precisa de conferência." : `${flagged} precisam de conferência.`);
  }
  parts.push("Nada foi salvo: confira os valores e clique em Salvar.");
  if (reading.collected_on && reading.collected_on !== exam.collected_on) {
    parts.push(`Data da coleta no laudo: ${day(reading.collected_on)}; confira o campo acima.`);
  }
  return parts.join(" ");
}

/** Propriedades do {@link AiReading}. */
export interface AiReadingProps {
  /** O exame gravado; sem ele, ainda não há laudo para ler. */
  exam: Exam | undefined;
  /** Há um laudo novo escolhido e ainda não salvo. */
  newFile: boolean;
  /** A tabela já tem resultados, que as sugestões substituiriam. */
  hasRows: boolean;
  onSuggestions: (reading: AiRead) => void;
}

/**
 * "Ler valores com IA" (RF10.3): pede o consentimento, lê o laudo gravado e entrega
 * as sugestões para a tabela de revisão. Com o recurso desligado, não aparece.
 */
export function AiReading({ exam, newFile, hasRows, onSuggestions }: AiReadingProps) {
  const status = useAiStatus();
  const read = useAiRead();
  const [asking, setAsking] = useState(false);
  const [pending, setPending] = useState<AiRead>();
  const [notice, setNotice] = useState("");
  // A resposta demora: vale o formulário de quando ela chega, não o do clique.
  const latest = useRef({ hasRows, newFile });
  useEffect(() => {
    latest.current = { hasRows, newFile };
  });

  if (!status.data?.health_ai_enabled) return null;
  if (!exam) return <p className="text-sm text-muted">Salve o exame para ler o laudo com IA.</p>;
  if (newFile) {
    return <p className="text-sm text-muted">Salve o exame para ler o novo laudo com IA.</p>;
  }

  const apply = (reading: AiRead) => {
    setPending(undefined);
    onSuggestions(reading);
    setNotice(summary(reading, exam));
  };
  const start = () => {
    setNotice("");
    read.mutate(exam.id, {
      onSuccess: (reading) => {
        if (latest.current.newFile) return;
        if (reading.results.length === 0) {
          setNotice("Nenhum resultado foi encontrado no laudo; digite os valores manualmente.");
        } else if (latest.current.hasRows) {
          setPending(reading);
        } else {
          apply(reading);
        }
      },
      onError: (error) => {
        if (needsConsent(error)) setAsking(true);
      },
    });
  };
  const error = read.error && !needsConsent(read.error) ? read.error : null;

  return (
    <div className="flex flex-col items-start gap-2">
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="secondary"
          icon="sparkles"
          loading={read.isPending}
          onClick={() => {
            if (status.data.health_ai_consented) start();
            else setAsking(true);
          }}
        >
          Ler valores com IA
        </Button>
        <ExternalLink href={openPath(exam.id)}>Abrir laudo</ExternalLink>
      </div>
      <div role="status" className="text-sm">
        {read.isPending ? (
          <span className="flex items-center gap-2">
            <Spinner decorative size={16} />
            Lendo o laudo…
          </span>
        ) : (
          notice
        )}
      </div>
      <FormError message={formError(error)} />
      <AiConsentDialog
        open={asking}
        onAccepted={() => {
          setAsking(false);
          start();
        }}
        onClose={() => {
          setAsking(false);
        }}
      />
      <ConfirmModal
        open={pending !== undefined}
        title="Substituir os resultados?"
        description="A tabela já tem resultados. As sugestões da IA entram no lugar deles; nada é salvo até você clicar em Salvar."
        confirmLabel="Substituir"
        onConfirm={() => {
          if (pending) apply(pending);
        }}
        onCancel={() => {
          setPending(undefined);
        }}
      />
    </div>
  );
}
