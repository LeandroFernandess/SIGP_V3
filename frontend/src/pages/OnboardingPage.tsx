import { useMutation } from "@tanstack/react-query";
import { useId, useState } from "react";
import { Navigate } from "react-router";

import { Button } from "../components/Button";
import { LoadError } from "../components/LoadError";
import { Spinner } from "../components/Spinner";
import { formError } from "../features/auth/forms";
import { useSession } from "../features/auth/sessionContext";
import {
  availableSections,
  enabledKeys,
  sectionIcon,
  useSaveSections,
  useSections,
  type Section,
} from "../features/sections/catalog";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { Icon } from "../icons/Icon";
import { cx } from "../lib/cx";
import { FormError } from "./auth/AuthLayout";
import { PublicLayout } from "./PublicLayout";

/** Cartão selecionável de uma seção (padrão Evernote, PRD §5.4). */
function SectionCard({
  section,
  selected,
  onToggle,
}: {
  section: Section;
  selected: boolean;
  onToggle: () => void;
}) {
  return (
    // O nome acessível é o próprio texto do cartão, rótulo e descrição (WCAG 2.5.3).
    <button
      type="button"
      aria-pressed={selected}
      onClick={onToggle}
      className={cx(
        "flex h-full w-full items-start gap-3 rounded-md border-2 bg-surface p-3 text-left shadow-sm",
        "transition-colors duration-(--duration-hover)",
        selected ? "border-primary" : "border-border hover:border-border-strong",
      )}
    >
      <Icon name={sectionIcon(section.icon)} size={24} className="mt-0.5 text-primary" />
      <span className="min-w-0 flex-1">
        <span className="block font-semibold">{section.label}</span>{" "}
        <span className="block text-sm text-fg-soft">{section.description}</span>
      </span>
      {/* Além da borda, um ícone: a seleção não depende só da cor. */}
      <Icon name="check-circle" className={cx("mt-0.5 text-primary", !selected && "invisible")} />
    </button>
  );
}

function selectionSummary(count: number): string {
  if (count === 0) return "Nenhuma seção selecionada";
  return count === 1 ? "1 seção selecionada" : `${count} seções selecionadas`;
}

function Choice({ sections, initial }: { sections: Section[]; initial: string[] }) {
  const [selected, setSelected] = useState<ReadonlySet<string>>(() => new Set(initial));
  const save = useSaveSections();
  const titleId = useId();

  const toggle = (key: string) => {
    setSelected((current) => {
      const next = new Set(current);
      if (!next.delete(key)) next.add(key);
      return next;
    });
  };

  return (
    <form
      className="flex flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault();
        save.mutate({
          enabled: sections.filter((item) => selected.has(item.key)).map((item) => item.key),
        });
      }}
    >
      <h2 id={titleId} className="sr-only">
        Seções disponíveis
      </h2>
      <ul aria-labelledby={titleId} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {sections.map((section) => (
          <li key={section.key}>
            <SectionCard
              section={section}
              selected={selected.has(section.key)}
              onToggle={() => {
                toggle(section.key);
              }}
            />
          </li>
        ))}
      </ul>
      <FormError message={formError(save.error)} />
      <p role="status" className="text-center text-muted">
        {selectionSummary(selected.size)}
      </p>
      <Button type="submit" loading={save.isPending} className="self-center">
        Concluir
      </Button>
    </form>
  );
}

/**
 * `/boas-vindas/secoes`: a escolha das seções antes do primeiro uso (RF03.3, J2).
 * Sem a navegação do app; aceita concluir sem escolher nenhuma.
 */
export function OnboardingPage() {
  useDocumentTitle("Escolha suas seções");
  const { session, signOut } = useSession();
  const sections = useSections();
  const leave = useMutation({ mutationFn: signOut });

  // A rota já é privada (`RequireSession`). Ao concluir, a sessão muda e leva ao Início.
  if (session.status !== "authenticated") return null;
  if (session.account.onboardingCompleted) return <Navigate to="/" replace />;

  return (
    <PublicLayout>
      <div className="flex w-full max-w-4xl flex-col gap-4">
        <h1 className="text-3xl font-semibold">Escolha suas seções</h1>
        <p className="text-fg-soft">
          Marque o que você quer usar. Dá para mudar depois em Configurações.
        </p>
        <div className="text-left">
          {sections.data ? (
            <Choice
              sections={availableSections(sections.data)}
              initial={enabledKeys(sections.data)}
            />
          ) : sections.isError ? (
            <LoadError
              message="Não foi possível carregar as seções."
              onRetry={() => {
                void sections.refetch();
              }}
            />
          ) : (
            <Spinner size={24} />
          )}
        </div>
        <FormError message={formError(leave.error)} />
        <Button
          variant="ghost"
          icon="logout"
          className="self-center"
          loading={leave.isPending}
          onClick={() => {
            leave.mutate();
          }}
        >
          Sair
        </Button>
      </div>
    </PublicLayout>
  );
}
