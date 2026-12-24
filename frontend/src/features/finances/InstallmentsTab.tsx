import { useState } from "react";

import { Badge } from "../../components/Badge";
import { Card } from "../../components/Card";
import { EmptyState } from "../../components/EmptyState";
import { LoadError } from "../../components/LoadError";
import { Pagination } from "../../components/Pagination";
import { Spinner } from "../../components/Spinner";
import { PAGE_SIZE, usePageRecovery } from "../sections/sectionData";
import { useInstallments, type InstallmentGroup } from "./api";
import { Figures } from "./Figures";
import { day, money } from "./format";

function Group({ group }: { group: InstallmentGroup }) {
  return (
    <Card title={group.description}>
      <div className="flex flex-col items-start gap-3">
        <p className="flex flex-wrap items-center gap-2 text-sm text-fg-soft">
          <Badge icon="info">Agrupamento provável</Badge>
          <span>
            {group.account.name}
            {group.card_last4 && ` · final ${group.card_last4}`}
          </span>
        </p>
        <div className="w-full">
          <Figures
            items={[
              { label: "Pagas", value: `${group.paid} de ${group.total_installments}` },
              { label: "Restantes", value: group.remaining },
              { label: "Valor da parcela", value: money(group.amount) },
              { label: "Data da compra", value: day(group.purchase_date) },
              { label: "Próximas datas", value: group.next_dates.map(day).join(", ") || "—" },
            ]}
          />
        </div>
        <details className="w-full">
          <summary className="flex min-h-11 cursor-pointer items-center font-semibold text-primary">
            Ver parcelas encontradas ({group.found})
          </summary>
          <ul className="divide-y divide-border">
            {group.installments.map((parcel) => (
              <li key={parcel.number} className="flex flex-wrap items-center gap-2 py-2">
                <span>
                  Parcela {parcel.number} de {group.total_installments} · {day(parcel.date)} ·{" "}
                  {money(parcel.amount)} · {parcel.status_label}
                </span>
                {parcel.is_forecast && <Badge tone="warning">Prevista</Badge>}
              </li>
            ))}
          </ul>
        </details>
      </div>
    </Card>
  );
}

/** Guia Parcelamentos: compras agrupadas por semelhança (RF24.10). */
export function InstallmentsTab() {
  const [page, setPage] = useState(1);
  const list = useInstallments(page);
  usePageRecovery(list, page, setPage);

  if (!list.data) {
    return list.isError ? (
      <LoadError
        message="Não foi possível carregar os parcelamentos."
        onRetry={() => {
          void list.refetch();
        }}
      />
    ) : (
      <Spinner size={24} label="Carregando os parcelamentos" />
    );
  }
  if (list.data.results.length === 0) {
    return (
      <EmptyState
        illustration="finances"
        title="Nenhum parcelamento"
        description="Compras parceladas no cartão aparecem aqui depois de uma atualização."
      />
    );
  }
  return (
    <div className="flex flex-col gap-4">
      <p className="text-sm text-muted">
        O banco não identifica a compra: o SIGP junta as parcelas por descrição, cartão, número de
        parcelas, valor e data. Confira no app do banco.
      </p>
      {list.data.results.map((group) => (
        <Group key={group.id} group={group} />
      ))}
      <Pagination
        page={page}
        pageCount={Math.ceil(list.data.count / PAGE_SIZE)}
        onPageChange={setPage}
      />
    </div>
  );
}
