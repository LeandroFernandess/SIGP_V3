import { Card } from "../components/Card";
import { LoadError } from "../components/LoadError";
import { Select } from "../components/Select";
import { Spinner } from "../components/Spinner";
import { Switch } from "../components/Switch";
import {
  useAiStatus,
  useSaveConsents,
  useSavePreferences,
  type AiStatus,
} from "../features/ai/api";
import { formError } from "../features/auth/forms";
import { FormError, LINK_CLASS } from "./auth/AuthLayout";
import { SettingsHeader } from "./SettingsHeader";

/**
 * Os dois consentimentos da IA (§15.10.5). Com o recurso desligado no servidor não
 * dá para ligar, mas revogar um aceite já dado continua possível (LGPD, art. 8º, §5º).
 */
function AiConsents({ status }: { status: AiStatus }) {
  const save = useSaveConsents();
  const saveEffort = useSavePreferences();
  const { ai_enabled: ai, health_ai_enabled: health, ai_consented: consented } = status;
  const saving = (key: "ai" | "health_ai") => save.isPending && save.variables[key] !== undefined;
  const canChooseEffort = status.reasoning_efforts.length > 0 && status.reasoning_effort !== null;

  return (
    <Card title="Inteligência artificial">
      <div className="flex flex-col gap-3">
        {!ai && (
          <p className="text-fg-soft">
            A inteligência artificial está desligada neste SIGP. Um aceite já dado ainda pode ser
            revogado.
          </p>
        )}
        <div>
          <Switch
            label="Usar inteligência artificial"
            checked={consented}
            disabled={(!ai && !consented) || save.isPending}
            loading={saving("ai")}
            onChange={(checked) => {
              save.mutate({ ai: checked });
            }}
          />
          <p className="text-sm text-fg-soft">
            Permite que o SIGP envie o que você pedir ao Hermes, o agente de IA operado pelo autor,
            que usa modelos do OpenCode. Desligar também desliga a leitura de laudos.
          </p>
        </div>
        <div>
          <Switch
            label="Ler laudos com IA"
            checked={status.health_ai_consented}
            disabled={(!status.health_ai_consented && (!health || !consented)) || save.isPending}
            loading={saving("health_ai")}
            onChange={(checked) => {
              save.mutate({ health_ai: checked });
            }}
          />
          <p className="text-sm text-fg-soft">
            Aceite separado, porque laudos são dados de saúde: o texto ou as imagens do laudo saem
            do Brasil para ser lidos pelo OpenCode Go e pelo fornecedor do modelo (DeepSeek).
          </p>
          {ai && !health && (
            <p className="text-sm text-muted">A leitura de laudos está desligada neste SIGP.</p>
          )}
          {health && !consented && (
            <p className="text-sm text-muted">Ative primeiro o uso de inteligência artificial.</p>
          )}
        </div>
        {canChooseEffort && (
          <div>
            <Select
              label="Potência de raciocínio"
              value={status.reasoning_effort}
              options={status.reasoning_efforts}
              disabled={saveEffort.isPending}
              onChange={(event) => {
                saveEffort.mutate({
                  reasoning_effort: event.target.value as "medium" | "high",
                });
              }}
            />
            <p className="text-sm text-fg-soft">
              Média é o padrão. Alta faz a IA raciocinar mais antes de responder, o que pode demorar
              e consumir mais da cota.
            </p>
          </div>
        )}
        <FormError message={formError(save.error)} />
        <FormError message={formError(saveEffort.error)} />
        <a href="/privacidade" target="_blank" rel="noreferrer" className={LINK_CLASS}>
          Ler a Política de privacidade (abre em outra guia)
        </a>
      </div>
    </Card>
  );
}

/** Configurações → Privacidade. Exportar e excluir a conta chegam na Sprint 11. */
export function PrivacySettingsPage() {
  const status = useAiStatus();

  return (
    <>
      <SettingsHeader title="Privacidade" />
      <div className="max-w-md">
        {status.data ? (
          <AiConsents status={status.data} />
        ) : status.isError ? (
          <LoadError
            message={formError(status.error) ?? status.error.message}
            onRetry={() => void status.refetch()}
          />
        ) : (
          <Spinner />
        )}
      </div>
    </>
  );
}
