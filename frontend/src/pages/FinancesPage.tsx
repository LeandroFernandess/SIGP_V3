import { Button } from "../components/Button";
import { EmptyState } from "../components/EmptyState";
import { LoadError } from "../components/LoadError";
import { Spinner } from "../components/Spinner";
import { useToast } from "../components/toastContext";
import { NOT_CONFIGURED, useSummary, useSync } from "../features/finances/api";
import { CardsTab } from "../features/finances/CardsTab";
import { InstallmentsTab } from "../features/finances/InstallmentsTab";
import { InvestmentsTab } from "../features/finances/InvestmentsTab";
import { LoansTab } from "../features/finances/LoansTab";
import { OverviewTab } from "../features/finances/OverviewTab";
import { StatementTab } from "../features/finances/StatementTab";
import { Views } from "../features/finances/Views";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { ApiError } from "../lib/api";

/** Tela `/financas` (RF24): o espelho do Open Finance, só para o dono. */
export function FinancesPage({ label }: { label: string }) {
  useDocumentTitle(label);
  const toast = useToast();
  const summary = useSummary();
  const sync = useSync();
  const data = summary.data;

  if (summary.error instanceof ApiError && summary.error.code === NOT_CONFIGURED) {
    return (
      <EmptyState
        illustration="finances"
        headingLevel={1}
        title="Finanças não configuradas"
        description={
          "Crie o acesso em “Acesso via API” no Pluggy Passport e defina PLUGGY_CLIENT_ID, " +
          "PLUGGY_CLIENT_SECRET e PLUGGY_ITEM_ID no servidor."
        }
      />
    );
  }

  const refresh = () => {
    sync.mutate(undefined, {
      onSuccess: () => {
        toast({ tone: "success", message: "Finanças atualizadas." });
      },
      onError: (error) => {
        toast({ tone: "error", message: error.message });
      },
    });
  };

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">{label}</h1>
        <Button
          loading={sync.isPending}
          disabled={data?.sync.status === "RUNNING"}
          onClick={refresh}
        >
          Atualizar
        </Button>
      </div>
      {data ? (
        <Views
          label="Visões de Finanças"
          views={[
            {
              id: "visao-geral",
              label: "Visão geral",
              content: (
                <OverviewTab summary={data} onRefresh={refresh} refreshing={sync.isPending} />
              ),
            },
            {
              id: "extrato",
              label: "Extrato",
              content: <StatementTab accounts={[...data.bank_accounts, ...data.cards]} />,
            },
            { id: "cartoes", label: "Cartões", content: <CardsTab cards={data.cards} /> },
            { id: "parcelamentos", label: "Parcelamentos", content: <InstallmentsTab /> },
            { id: "investimentos", label: "Investimentos", content: <InvestmentsTab /> },
            { id: "emprestimos", label: "Empréstimos", content: <LoansTab /> },
          ]}
        />
      ) : summary.isError ? (
        <LoadError
          message="Não foi possível carregar as suas finanças."
          onRetry={() => {
            void summary.refetch();
          }}
        />
      ) : (
        <Spinner size={24} label="Carregando as finanças" />
      )}
    </>
  );
}
