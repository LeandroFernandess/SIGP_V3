import { useState, type Dispatch, type SetStateAction } from "react";
import { Link } from "react-router";

import { Badge } from "../../components/Badge";
import { Button } from "../../components/Button";
import { BUTTON_BASE, BUTTON_VARIANTS } from "../../components/buttonStyles";
import { ConfirmModal } from "../../components/ConfirmModal";
import { EmptyState } from "../../components/EmptyState";
import { IconButton } from "../../components/IconButton";
import { List, type ListColumn } from "../../components/List";
import { LoadError } from "../../components/LoadError";
import { Pagination } from "../../components/Pagination";
import { Select } from "../../components/Select";
import { Spinner } from "../../components/Spinner";
import { useToast } from "../../components/toastContext";
import { Icon } from "../../icons/Icon";
import { cx } from "../../lib/cx";
import { day, decimal } from "../../lib/format";
import { FormError } from "../../pages/auth/AuthLayout";
import { formError } from "../auth/forms";
import { PAGE_SIZE, usePageRecovery, useReturnFocus } from "../sections/sectionData";
import {
  downloadPath,
  NO_PERIOD,
  openPath,
  useDeleteExam,
  useExam,
  useExams,
  useHealthOptions,
  type Exam,
  type ExamResult,
  type Period,
} from "./api";
import { ExamForm } from "./ExamForm";
import { markerAddress } from "./links";
import { PeriodFilter } from "./PeriodFilter";
import { referenceText } from "./reference";
import { StatusBadge } from "./StatusBadge";

/** O que o formulário está fazendo: um exame novo, um `id` em edição ou nada. */
export type Editing = number | "new" | undefined;

const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`;

function ResultItem({ result }: { result: ExamResult }) {
  return (
    <li className="flex flex-col gap-1 border-t border-border py-2 first:border-t-0">
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <Link
          to={markerAddress(result.marker_id)}
          className="inline-flex min-h-11 min-w-11 items-center font-semibold text-primary underline"
        >
          {result.marker}
        </Link>
        <span>
          {decimal(result.value)} {result.unit}
        </span>
        <StatusBadge status={result.status} label={result.status_label} />
      </div>
      <p className="text-sm text-muted">
        Referência: {referenceText(result.reference_min, result.reference_max)}
      </p>
      {result.notes && <p className="text-sm text-fg-soft">{result.notes}</p>}
    </li>
  );
}

const columns: ListColumn<Exam>[] = [
  {
    key: "date",
    header: "Coleta",
    className: "whitespace-nowrap align-top",
    render: (exam) => day(exam.collected_on),
  },
  {
    key: "name",
    header: "Exame",
    className: "w-full align-top",
    stacked: true,
    render: (exam) => (
      <div className="min-w-0 wrap-anywhere">
        <p className="font-semibold">{exam.name}</p>
        {(exam.specialty || exam.lab) && (
          <p className="text-sm text-muted">
            {[exam.specialty, exam.lab].filter(Boolean).join(" · ")}
          </p>
        )}
        {exam.results.length > 0 && (
          <details>
            <summary className="min-h-11 cursor-pointer py-2.5 text-sm font-semibold">
              Ver resultados de {exam.name}
            </summary>
            <ul className="flex flex-col">
              {exam.results.map((result) => (
                <ResultItem key={result.id} result={result} />
              ))}
            </ul>
          </details>
        )}
      </div>
    ),
  },
  {
    key: "results",
    header: "Resultados",
    className: "whitespace-nowrap align-top",
    render: (exam) => (
      <div className="flex flex-col items-end gap-1 md:items-start">
        <span>
          {exam.results_count === 0
            ? "Nenhum resultado"
            : plural(exam.results_count, "resultado", "resultados")}
        </span>
        {exam.out_of_range_count > 0 && (
          <Badge tone="warning">{exam.out_of_range_count} fora da faixa</Badge>
        )}
      </div>
    ),
  },
];

/** A visão "Exames": o formulário, os filtros e a lista (RF10.1-10.5). */
export function ExamsView({
  editing,
  setEditing,
}: {
  editing: Editing;
  setEditing: Dispatch<SetStateAction<Editing>>;
}) {
  const toast = useToast();
  const [period, setPeriod] = useState<Period>(NO_PERIOD);
  const [specialty, setSpecialty] = useState("");
  const [page, setPage] = useState(1);
  const options = useHealthOptions().data;
  // A especialidade escolhida pode sumir (exame excluído ou editado). Sem a opção, o
  // seletor mostraria "Todas" enquanto a consulta continuaria filtrando.
  if (specialty && options && !options.specialties.some((item) => item.value === specialty)) {
    setSpecialty("");
    setPage(1);
  }
  const list = useExams(period, specialty, page);
  usePageRecovery(list, page, setPage);
  const stored = useExam(typeof editing === "number" ? editing : undefined);
  const remove = useDeleteExam();
  const [deleting, setDeleting] = useState<Exam>();
  const { fallback: mainButton, ...focus } = useReturnFocus(list.data);

  const openForm = (next: Editing) => {
    focus.remember();
    setEditing(next);
  };
  const closeForm = () => {
    setEditing(undefined);
    focus.back();
  };
  const saved = (created: boolean) => {
    if (created) setPage(1);
    toast({ tone: "success", message: created ? "Exame registrado." : "Exame salvo." });
    closeForm();
  };

  const filtered = period.from !== "" || period.to !== "" || specialty !== "";
  // Só sem filtro dá para dizer que não há exame algum.
  const none = !filtered && !list.isPlaceholderData && list.data?.count === 0;
  const newButton = (
    <Button
      icon="plus"
      onClick={() => {
        openForm("new");
      }}
    >
      Novo exame
    </Button>
  );

  return (
    <>
      <div className="mb-4 flex justify-end">
        <Button
          ref={mainButton}
          icon="plus"
          onClick={() => {
            openForm("new");
          }}
        >
          Novo exame
        </Button>
      </div>

      {editing === "new" && <ExamForm key="novo" onSaved={saved} onCancel={closeForm} />}
      {typeof editing === "number" &&
        (stored.data ? (
          <ExamForm
            // Trocar de exame recomeça o formulário.
            key={stored.data.id}
            exam={stored.data}
            onSaved={saved}
            onCancel={closeForm}
          />
        ) : stored.isError ? (
          <LoadError
            message="Não foi possível carregar o exame."
            onRetry={() => {
              void stored.refetch();
            }}
          />
        ) : (
          <Spinner size={24} />
        ))}

      {none ? (
        <EmptyState
          illustration="health"
          title="Nenhum exame ainda"
          description="Guarde o laudo e anote os resultados para acompanhar cada marcador."
          action={newButton}
        />
      ) : (
        <>
          <div className="mb-4 flex flex-col gap-3 lg:flex-row lg:items-start">
            <PeriodFilter
              value={period}
              years={options?.years}
              onChange={(next) => {
                setPeriod(next);
                setPage(1);
              }}
            />
            <div className="lg:w-56">
              <Select
                label="Especialidade"
                placeholder="Todas"
                options={options?.specialties ?? []}
                value={specialty}
                onChange={(event) => {
                  setSpecialty(event.target.value);
                  setPage(1);
                }}
              />
            </div>
          </div>

          {list.isError && !list.data ? (
            <LoadError
              message="Não foi possível carregar os seus exames."
              onRetry={() => {
                void list.refetch();
              }}
            />
          ) : (
            <>
              <List
                caption="Exames"
                columns={columns}
                rows={list.data?.results ?? []}
                rowKey={(exam) => exam.id}
                loading={list.isLoading}
                empty={<p className="py-6 text-muted">Nenhum exame neste filtro.</p>}
                actions={(exam) => (
                  <div className="flex flex-wrap items-center justify-end gap-1 lg:flex-nowrap">
                    <a
                      href={openPath(exam.id)}
                      target="_blank"
                      rel="noopener"
                      aria-label={`Abrir laudo de ${exam.name}`}
                      className={cx(
                        BUTTON_BASE,
                        BUTTON_VARIANTS.secondary,
                        "px-3 text-sm whitespace-nowrap",
                      )}
                    >
                      <Icon name="external-link" size={16} />
                      Abrir laudo
                    </a>
                    <a
                      href={downloadPath(exam.id)}
                      download={exam.original_filename}
                      aria-label={`Baixar ${exam.name}`}
                      className={cx(
                        BUTTON_BASE,
                        BUTTON_VARIANTS.secondary,
                        "px-3 text-sm whitespace-nowrap",
                      )}
                    >
                      <Icon name="download" size={16} />
                      Baixar
                    </a>
                    <div className="flex gap-1">
                      <IconButton
                        icon="pencil"
                        label={`Editar ${exam.name}`}
                        onClick={() => {
                          openForm(exam.id);
                        }}
                      />
                      <IconButton
                        icon="trash"
                        label={`Excluir ${exam.name}`}
                        onClick={() => {
                          remove.reset();
                          setDeleting(exam);
                        }}
                      />
                    </div>
                  </div>
                )}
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
      )}

      <ConfirmModal
        open={deleting !== undefined}
        title="Excluir exame?"
        description={`“${deleting?.name ?? ""}” de ${day(deleting?.collected_on)}, os resultados e o laudo serão apagados. Não há como desfazer.`}
        loading={remove.isPending}
        onConfirm={() => {
          if (!deleting) return;
          const { id } = deleting;
          remove.mutate(id, {
            onSuccess: () => {
              setDeleting(undefined);
              if (editing === id) setEditing(undefined);
              toast({ tone: "success", message: "Exame excluído." });
              focus.toMain();
            },
          });
        }}
        onCancel={() => {
          setDeleting(undefined);
        }}
      >
        <FormError message={formError(remove.error)} />
      </ConfirmModal>
    </>
  );
}
