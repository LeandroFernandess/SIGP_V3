import { useMutation } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router";

import { DISABLED_PARAM } from "../app/sections";
import { Card } from "../components/Card";
import { ConfirmModal } from "../components/ConfirmModal";
import { LoadError } from "../components/LoadError";
import { Spinner } from "../components/Spinner";
import { Switch } from "../components/Switch";
import { useToast } from "../components/toastContext";
import { formError } from "../features/auth/forms";
import {
  availableSections,
  enabledKeys,
  fetchImpact,
  sectionIcon,
  useSaveSections,
  useSections,
  type Section,
  type SectionImpact,
} from "../features/sections/catalog";
import { Icon } from "../icons/Icon";
import { ApiError } from "../lib/api";
import { FormError } from "./auth/AuthLayout";
import { SettingsHeader } from "./SettingsHeader";

/** A seção cuja exclusão a pessoa precisa confirmar. */
interface Pending {
  section: Section;
  impact: SectionImpact;
}

/** Liga e desliga cada seção, avisando antes de apagar dados (RF03.4, RF03.5). */
function SectionSwitches({ sections }: { sections: Section[] }) {
  const toast = useToast();
  const data = useSections().data;
  const enabled = enabledKeys(data);
  const save = useSaveSections();
  const [pending, setPending] = useState<Pending>();
  const list = useRef<HTMLUListElement>(null);
  const lastChanged = useRef<string>(null);

  const done = (section: Section, on: boolean) => {
    setPending(undefined);
    toast({ tone: "success", message: `Seção ${section.label} ${on ? "ativada" : "desativada"}.` });
  };

  const turnOn = (section: Section) => {
    save.mutate(
      { enabled: [...enabled, section.key].sort(byCatalog(sections)) },
      {
        onSuccess: () => {
          done(section, true);
        },
      },
    );
  };

  const without = (section: Section) => enabled.filter((key) => key !== section.key);

  // Antes de desligar, o que há na seção decide se é preciso confirmar (CA-03.10).
  const check = useMutation({
    mutationFn: (section: Section) => fetchImpact(section.key),
    onSuccess: (impact, section) => {
      if (impact.has_data) {
        setPending({ section, impact });
        return;
      }
      save.mutate(
        { enabled: without(section) },
        {
          onSuccess: () => {
            done(section, false);
          },
          onError: (error) => {
            // Surgiram dados depois da checagem: mostra o que seria apagado.
            if (error instanceof ApiError && error.code === "confirm_delete_required") {
              save.reset();
              fetchImpact(section.key).then(
                (fresh) => {
                  setPending({ section, impact: fresh });
                },
                () => {
                  toast({ tone: "error", message: error.message });
                },
              );
            }
          },
        },
      );
    },
  });

  const busy = save.isPending || check.isPending;
  // A seção que está sendo consultada ou gravada.
  const changing = check.isPending
    ? check.variables.key
    : save.isPending
      ? sections.find((item) => item.enabled !== save.variables.enabled.includes(item.key))?.key
      : undefined;
  const failure = pending ? null : (check.error ?? save.error);

  // Um botão desabilitado perde o foco: ao terminar, ele volta à chave usada.
  useEffect(() => {
    if (busy || pending || !lastChanged.current) return;
    if (document.activeElement && document.activeElement !== document.body) return;
    list.current
      ?.querySelector<HTMLElement>(`[data-section="${lastChanged.current}"] [role=switch]`)
      ?.focus();
  }, [busy, pending]);

  return (
    <>
      <FormError message={formError(failure)} />
      <ul ref={list} className="flex flex-col divide-y divide-border">
        {sections.map((section) => (
          <li key={section.key} data-section={section.key} className="flex items-center gap-3 py-1">
            <Icon name={sectionIcon(section.icon)} />
            <Switch
              className="flex-1"
              label={section.label}
              checked={section.enabled}
              disabled={busy}
              loading={changing === section.key}
              onChange={(on) => {
                lastChanged.current = section.key;
                save.reset();
                check.reset();
                if (on) turnOn(section);
                else check.mutate(section);
              }}
            />
          </li>
        ))}
      </ul>
      <ConfirmModal
        open={pending !== undefined}
        title={`Desativar ${pending?.section.label ?? ""}?`}
        description="Os dados desta seção serão apagados. Não há como desfazer."
        confirmationText={pending?.section.label ?? ""}
        confirmLabel="Apagar e desativar"
        loading={save.isPending}
        onConfirm={() => {
          if (!pending) return;
          const { section } = pending;
          save.mutate(
            { enabled: without(section), confirm_delete: [section.key] },
            {
              onSuccess: () => {
                done(section, false);
              },
            },
          );
        }}
        onCancel={() => {
          setPending(undefined);
          save.reset();
        }}
      >
        <p>Serão apagados:</p>
        <ul className="list-disc pl-5 font-semibold">
          {pending?.impact.details.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
        <p className="text-sm text-muted">
          Cópias de segurança (backup) ainda podem conter esses dados até expirarem pelo prazo de
          retenção.
        </p>
        <FormError message={formError(save.error)} />
      </ConfirmModal>
    </>
  );
}

const byCatalog = (sections: Section[]) => {
  const order = sections.map((section) => section.key);
  return (a: string, b: string) => order.indexOf(a) - order.indexOf(b);
};

/** Tela `/configuracoes/secoes`. */
export function SectionsPage() {
  const query = useSections();
  const [params] = useSearchParams();
  const sections = availableSections(query.data);
  // Só vira mensagem uma chave do catálogo que continua desativada (CA-03.4).
  const refused = sections.find(
    (section) => section.key === params.get(DISABLED_PARAM) && !section.enabled,
  );

  return (
    <div className="max-w-md">
      <SettingsHeader title="Seções" />
      {refused && (
        <p role="alert" className="status-enter mb-3 flex items-start gap-2">
          <Icon name="info" className="mt-0.5" />
          {`A seção ${refused.label} está desativada. Ative-a para acessar.`}
        </p>
      )}
      <p className="mb-3 text-fg-soft">
        Desativar uma seção apaga os dados dela. Quando há dados, pedimos a sua confirmação antes.
      </p>
      <Card>
        {query.data ? (
          <SectionSwitches sections={sections} />
        ) : query.isError ? (
          <LoadError
            message="Não foi possível carregar as suas seções."
            onRetry={() => {
              void query.refetch();
            }}
          />
        ) : (
          <Spinner size={24} />
        )}
      </Card>
    </div>
  );
}
