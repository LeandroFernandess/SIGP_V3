import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";

import { Button } from "../../components/Button";
import { ConfirmModal } from "../../components/ConfirmModal";
import { Input } from "../../components/Input";
import { List, type ListColumn } from "../../components/List";
import { LoadError } from "../../components/LoadError";
import { Pagination } from "../../components/Pagination";
import { Spinner } from "../../components/Spinner";
import { useToast } from "../../components/toastContext";
import { useDebounced } from "../../hooks/useDebounced";
import { Icon } from "../../icons/Icon";
import { FormError } from "../../pages/auth/AuthLayout";
import { useDirtyForm } from "../../tabs/useDirtyForm";
import { fieldError, formError } from "../auth/forms";
import { PAGE_SIZE, usePageRecovery } from "../sections/sectionData";
import {
  markersQuery,
  NO_PERIOD,
  useHealthOptions,
  useMarkerHistory,
  useMarkers,
  useMergeMarker,
  useRenameMarker,
  type Marker,
  type Period,
} from "./api";
import { HealthTrendChart } from "./HealthTrendChart";
import { markerAddress } from "./links";
import { MarkerInput } from "./MarkerInput";
import { PeriodFilter } from "./PeriodFilter";

const LINK = "inline-flex min-h-11 min-w-11 items-center gap-1 text-primary underline";

const markerColumns: ListColumn<Marker>[] = [
  {
    key: "name",
    header: "Marcador",
    className: "w-full",
    stacked: true,
    render: (marker) => (
      <Link to={markerAddress(marker.id)} className={`${LINK} font-semibold wrap-anywhere`}>
        {marker.name}
      </Link>
    ),
  },
  {
    key: "count",
    header: "Resultados",
    className: "whitespace-nowrap",
    render: (marker) => marker.results_count,
  },
];

/** Todos os marcadores, inclusive os que ficaram sem resultado (dá para juntá-los). */
function MarkerList() {
  const [term, setTerm] = useState("");
  const [page, setPage] = useState(1);
  const search = useDebounced(term.trim());
  const list = useMarkers(search, page);
  usePageRecovery(list, page, setPage);

  return (
    <>
      <div className="mb-4 sm:max-w-sm">
        <Input
          type="search"
          label="Buscar marcador"
          maxLength={120}
          autoComplete="off"
          value={term}
          onChange={(event) => {
            setTerm(event.target.value);
            setPage(1);
          }}
        />
      </div>
      {list.isError && !list.data ? (
        <LoadError
          message="Não foi possível carregar os seus marcadores."
          onRetry={() => {
            void list.refetch();
          }}
        />
      ) : (
        <>
          <List
            caption="Marcadores"
            columns={markerColumns}
            rows={list.data?.results ?? []}
            rowKey={(marker) => marker.id}
            loading={list.isLoading}
            empty={
              <p className="py-6 text-muted">
                {search
                  ? "Nenhum marcador com esse nome."
                  : "Os marcadores aparecem aqui quando você anota os resultados de um exame."}
              </p>
            }
          />
          <div className="mt-4">
            <Pagination
              page={page}
              pageCount={Math.ceil((list.data?.count ?? 0) / PAGE_SIZE)}
              onPageChange={setPage}
            />
          </div>
        </>
      )}
    </>
  );
}

function RenameForm({ marker }: { marker: Marker }) {
  const toast = useToast();
  const [name, setName] = useState(marker.name);
  const rename = useRenameMarker();
  useDirtyForm(name !== marker.name);

  return (
    <form
      aria-label="Renomear marcador"
      noValidate
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault();
        if (rename.isPending) return;
        rename.mutate(
          { id: marker.id, name },
          {
            onSuccess: () => {
              toast({ tone: "success", message: "Marcador renomeado." });
            },
          },
        );
      }}
    >
      <FormError message={formError(rename.error)} />
      <Input
        label="Nome do marcador"
        required
        maxLength={120}
        autoComplete="off"
        value={name}
        onChange={(event) => {
          setName(event.target.value);
        }}
        error={fieldError(rename.error, "name")}
      />
      <div>
        <Button type="submit" variant="secondary" loading={rename.isPending}>
          Renomear
        </Button>
      </div>
    </form>
  );
}

/** Compara nomes como a API: sem acento, sem caixa e sem espaço sobrando. */
const sameName = (one: string, other: string) => {
  const fold = (text: string) =>
    text.normalize("NFKD").replace(/\p{M}/gu, "").replace(/\s+/g, " ").trim().toLowerCase();
  return fold(one) === fold(other);
};

function MergeForm({ marker, onMerged }: { marker: Marker; onMerged: (id: number) => void }) {
  const toast = useToast();
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [problem, setProblem] = useState<string>();
  const [target, setTarget] = useState<Marker>();
  const merge = useMergeMarker();

  const choose = async () => {
    const typed = name.trim();
    try {
      const found = typed ? await queryClient.query(markersQuery(typed)) : undefined;
      const match = found?.results.find((item) => sameName(item.name, typed));
      if (!match || match.id === marker.id) {
        setProblem("Escolha outro marcador da lista.");
        return;
      }
      merge.reset();
      setTarget(match);
    } catch {
      setProblem("Não foi possível buscar os marcadores. Tente de novo.");
    }
  };

  return (
    <>
      <form
        aria-label="Juntar marcadores"
        noValidate
        className="flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          void choose();
        }}
      >
        <MarkerInput
          label="Juntar este marcador a"
          hint="Os resultados passam para o marcador escolhido e este é apagado."
          value={name}
          onChange={(event) => {
            setName(event.target.value);
            setProblem(undefined);
          }}
          error={problem}
        />
        <div>
          <Button type="submit" variant="secondary">
            Juntar
          </Button>
        </div>
      </form>
      <ConfirmModal
        open={target !== undefined}
        title="Juntar marcadores?"
        description={`Os resultados de “${marker.name}” passam para “${target?.name ?? ""}”, e “${marker.name}” é apagado. Não há como desfazer.`}
        confirmLabel="Juntar"
        loading={merge.isPending}
        onConfirm={() => {
          if (!target) return;
          merge.mutate(
            { id: marker.id, target: target.id },
            {
              onSuccess: () => {
                setTarget(undefined);
                toast({ tone: "success", message: "Marcadores juntados." });
                onMerged(target.id);
              },
            },
          );
        }}
        onCancel={() => {
          setTarget(undefined);
        }}
      >
        <FormError message={fieldError(merge.error, "target") ?? formError(merge.error)} />
      </ConfirmModal>
    </>
  );
}

/** O histórico de um marcador: gráfico e tabela por unidade (RF10.6). */
function MarkerDetail({
  id,
  onOpenExam,
  onMerged,
}: {
  id: number;
  onOpenExam: (examId: number) => void;
  onMerged: (markerId: number) => void;
}) {
  const [period, setPeriod] = useState<Period>(NO_PERIOD);
  const history = useMarkerHistory(id, period);
  const years = useHealthOptions().data?.years;
  const data = history.data;
  const filtered = period.from !== "" || period.to !== "";

  return (
    <div className="flex flex-col gap-4">
      <div>
        <Link to="?ver=historico" className={LINK}>
          <Icon name="chevron-left" size={16} />
          Todos os marcadores
        </Link>
        {data && <h2 className="text-xl font-semibold wrap-anywhere">{data.marker.name}</h2>}
      </div>
      <PeriodFilter value={period} onChange={setPeriod} years={years} />
      {history.isError && !data ? (
        <LoadError
          message="Não foi possível carregar o histórico."
          onRetry={() => {
            void history.refetch();
          }}
        />
      ) : !data ? (
        history.isLoading && <Spinner size={24} />
      ) : (
        <>
          {data.warning && (
            <p className="flex items-start gap-2 rounded-md border border-warning p-3">
              <Icon name="alert-triangle" size={20} className="shrink-0 text-warning" />
              {data.warning}
            </p>
          )}
          {data.series.length === 0 && (
            <p className="text-muted">
              {filtered
                ? "Nenhum resultado neste período."
                : "Este marcador ainda não tem resultados."}
            </p>
          )}
          {data.series.map((series) => (
            <section key={series.unit} aria-label={`Em ${series.unit}`} className="min-w-0">
              <h3 className="mb-2 text-lg font-semibold wrap-anywhere">Em {series.unit}</h3>
              <HealthTrendChart
                marker={data.marker.name}
                unit={series.unit}
                points={series.points}
                referenceMin={series.reference_min}
                referenceMax={series.reference_max}
                onOpen={onOpenExam}
              />
            </section>
          ))}
          <div className="grid gap-4 border-t border-border pt-4 md:grid-cols-2">
            <RenameForm key={data.marker.name} marker={data.marker} />
            <MergeForm marker={data.marker} onMerged={onMerged} />
          </div>
        </>
      )}
    </div>
  );
}

/** A visão "Histórico": a lista de marcadores ou o de um deles. */
export function HistoryView({
  markerId,
  onOpenExam,
  onMerged,
}: {
  markerId: number | undefined;
  onOpenExam: (examId: number) => void;
  onMerged: (markerId: number) => void;
}) {
  return markerId === undefined ? (
    <MarkerList />
  ) : (
    <MarkerDetail key={markerId} id={markerId} onOpenExam={onOpenExam} onMerged={onMerged} />
  );
}
