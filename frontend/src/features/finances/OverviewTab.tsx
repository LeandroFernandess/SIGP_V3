import { Badge, type BadgeTone } from "../../components/Badge";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { EmptyState } from "../../components/EmptyState";
import type { DueDate, Summary, SyncState } from "./api";
import { CardPanel } from "./CardPanel";
import { day, money, moment } from "./format";
import { InvestmentsOverview } from "./InvestmentsOverview";
import { LoansOverview } from "./LoansOverview";
import { NetWorthCard } from "./NetWorthCard";

const SYNC_TONES: Record<string, BadgeTone> = { OK: "success", ERROR: "danger" };

function LastSync({ sync }: { sync: SyncState }) {
  return (
    <Card title="Última atualização">
      <div className="flex flex-col items-start gap-1">
        {sync.status && (
          <Badge tone={SYNC_TONES[sync.status] ?? "neutral"}>{sync.status_label}</Badge>
        )}
        <p>
          {sync.last_success_at
            ? `Dados de ${moment(sync.last_success_at)}`
            : "Os dados ainda não foram buscados."}
        </p>
        {sync.error_message && sync.last_attempt_at && (
          <p className="text-sm text-muted">Última tentativa em {moment(sync.last_attempt_at)}</p>
        )}
        {sync.error_message && <p className="text-danger">{sync.error_message}</p>}
      </div>
    </Card>
  );
}

function Upcoming({ dates }: { dates: readonly DueDate[] }) {
  return (
    <Card title="Próximos vencimentos">
      {dates.length === 0 ? (
        <p className="text-muted">Nenhum vencimento à frente.</p>
      ) : (
        <ul className="divide-y divide-border">
          {dates.map((item) => (
            <li
              key={`${item.kind}-${item.bill_id ?? item.account_id}-${item.due_date}`}
              className="flex flex-wrap items-center justify-between gap-2 py-2"
            >
              <span className="min-w-0 wrap-anywhere">
                <span className="font-semibold">{day(item.due_date)}</span> · {item.account_name}
                <span className="block text-sm text-muted">
                  {item.kind === "bill" ? "Fatura fechada" : "Vencimento do cartão"} · final{" "}
                  {item.number_last4}
                </span>
              </span>
              {item.amount !== null && <span className="font-semibold">{money(item.amount)}</span>}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

/** Guia Visão geral: patrimônio, saldos, cartões, posições, contratos e vencimentos. */
export function OverviewTab({
  summary,
  onRefresh,
  refreshing,
}: {
  summary: Summary;
  onRefresh: () => void;
  refreshing: boolean;
}) {
  const { sync, bank_accounts: banks, cards, investments, loans } = summary;
  const empty =
    banks.length === 0 &&
    cards.length === 0 &&
    loans.count === 0 &&
    investments.active_count + investments.withdrawn_count + investments.pending_count === 0;
  return (
    <div className="flex flex-col gap-4">
      <LastSync sync={sync} />
      {empty ? (
        <EmptyState
          illustration="finances"
          title="Nenhum dado ainda"
          description="Busque no seu banco as contas, os cartões e o extrato."
          action={
            <Button loading={refreshing} disabled={sync.status === "RUNNING"} onClick={onRefresh}>
              Atualizar
            </Button>
          }
        />
      ) : (
        <>
          <NetWorthCard worth={summary.net_worth} />
          <Card title="Saldo nas contas">
            <p className="text-2xl font-semibold">{money(summary.bank_balance_total)}</p>
            <ul className="mt-2 divide-y divide-border">
              {banks.map((account) => (
                <li key={account.id} className="flex flex-wrap justify-between gap-2 py-2">
                  <span className="min-w-0 wrap-anywhere">
                    <span>{account.name}</span>
                    <span className="block text-sm text-muted">
                      {account.subtype_label} · final {account.number_last4}
                    </span>
                  </span>
                  <span className="font-semibold">{money(account.balance, account.currency)}</span>
                </li>
              ))}
            </ul>
          </Card>
          <div className="grid gap-4 xl:grid-cols-2">
            {cards.map((card) => (
              <CardPanel key={card.id} card={card} />
            ))}
          </div>
          <InvestmentsOverview totals={investments} />
          <LoansOverview totals={loans} />
          <Upcoming dates={summary.upcoming_due} />
        </>
      )}
    </div>
  );
}
