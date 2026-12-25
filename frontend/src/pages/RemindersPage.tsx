import { useState } from "react";

import { Badge, type BadgeTone } from "../components/Badge";
import { Button } from "../components/Button";
import { ConfirmModal } from "../components/ConfirmModal";
import { EmptyState } from "../components/EmptyState";
import { IconButton } from "../components/IconButton";
import { List, type ListColumn } from "../components/List";
import { LoadError } from "../components/LoadError";
import { Pagination } from "../components/Pagination";
import { Spinner } from "../components/Spinner";
import { useToast } from "../components/toastContext";
import { formError } from "../features/auth/forms";
import {
  useDeleteReminder,
  useDoneReminder,
  useReminderOptions,
  useReminders,
  type Reminder,
  type ReminderStatus,
} from "../features/reminders/api";
import { ReminderForm } from "../features/reminders/ReminderForm";
import { PAGE_SIZE, usePageRecovery, useReturnFocus } from "../features/sections/sectionData";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { day } from "../lib/format";
import { FormError } from "./auth/AuthLayout";

const STATUS_TONE: Record<ReminderStatus, BadgeTone> = {
  overdue: "danger",
  upcoming: "warning",
  on_time: "success",
  done: "neutral",
};

const columns: ListColumn<Reminder>[] = [
  {
    key: "title",
    header: "Lembrete",
    className: "w-full",
    stacked: true,
    render: (reminder) => (
      <div className="min-w-0 wrap-anywhere">
        <p className="font-semibold">{reminder.title}</p>
        <p className="text-sm text-fg-soft">
          {reminder.category_label} · {reminder.interval_label}
          {reminder.done_on && ` · feito em ${day(reminder.done_on)}`}
        </p>
        {reminder.notes && (
          <p className="text-sm whitespace-pre-line text-fg-soft">{reminder.notes}</p>
        )}
      </div>
    ),
  },
  {
    key: "last",
    header: "Última vez",
    className: "whitespace-nowrap",
    render: (reminder) => (reminder.repeat === false ? "—" : day(reminder.last_done_on)),
  },
  {
    key: "next",
    header: "Próximo",
    className: "whitespace-nowrap",
    render: (reminder) => (reminder.done_on ? "—" : day(reminder.next_due_on)),
  },
  {
    key: "status",
    header: "Situação",
    render: (reminder) => (
      <Badge tone={STATUS_TONE[reminder.status]}>{reminder.status_label}</Badge>
    ),
  },
];

/** Tela `/lembretes` (RF15). */
export function RemindersPage({ label }: { label: string }) {
  useDocumentTitle(label);
  const toast = useToast();
  const [page, setPage] = useState(1);
  const list = useReminders(page);
  const optionsQuery = useReminderOptions();
  const options = optionsQuery.data;
  usePageRecovery(list, page, setPage);
  const remove = useDeleteReminder();
  const done = useDoneReminder();
  // `null`: criando; um lembrete: editando; `undefined`: sem formulário.
  const [editing, setEditing] = useState<Reminder | null>();
  const [deleting, setDeleting] = useState<Reminder>();
  const { fallback: mainButton, ...focus } = useReturnFocus(list.data);

  const openForm = (reminder: Reminder | null) => {
    focus.remember();
    setEditing(reminder);
  };
  const closeForm = () => {
    setEditing(undefined);
    focus.back();
  };

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">{label}</h1>
        <Button
          ref={mainButton}
          icon="plus"
          onClick={() => {
            openForm(null);
          }}
        >
          Novo lembrete
        </Button>
      </div>

      {editing !== undefined &&
        (options ? (
          <ReminderForm
            // Trocar de lembrete recomeça o formulário.
            key={editing?.id ?? "novo"}
            reminder={editing ?? undefined}
            options={options}
            onCancel={closeForm}
            onSaved={(created) => {
              if (created) setPage(1);
              toast({
                tone: "success",
                message: created ? "Lembrete criado." : "Lembrete salvo.",
              });
              closeForm();
            }}
          />
        ) : optionsQuery.isError ? (
          <LoadError
            message="Não foi possível carregar as opções de lembrete."
            onRetry={() => {
              void optionsQuery.refetch();
            }}
          />
        ) : (
          <Spinner size={24} />
        ))}

      {list.data?.count === 0 ? (
        <EmptyState
          illustration="reminders"
          title="Nenhum lembrete ainda"
          description="Use “Novo lembrete” para acompanhar o que se repete ou marcar algo uma vez só."
        />
      ) : list.isError && !list.data ? (
        <LoadError
          message="Não foi possível carregar os seus lembretes."
          onRetry={() => {
            void list.refetch();
          }}
        />
      ) : (
        <>
          <List
            caption={label}
            columns={columns}
            rows={list.data?.results ?? []}
            rowKey={(reminder) => reminder.id}
            loading={!list.data}
            actions={(reminder) => (
              <div className="flex flex-wrap justify-end gap-1">
                {reminder.status !== "done" && (
                  <Button
                    size="sm"
                    variant="secondary"
                    aria-label={`Feito hoje: ${reminder.title}`}
                    onClick={(event) => {
                      focus.watch(event.currentTarget);
                      done.mutate(reminder.id, {
                        onSuccess: () => {
                          toast({
                            tone: "success",
                            message:
                              reminder.repeat === false
                                ? "Lembrete concluído."
                                : "Lembrete marcado como feito hoje.",
                          });
                        },
                        onError: (error) => {
                          toast({
                            tone: "error",
                            message: formError(error) ?? error.message,
                          });
                        },
                      });
                    }}
                  >
                    Feito hoje
                  </Button>
                )}
                <IconButton
                  icon="pencil"
                  label={`Editar ${reminder.title}`}
                  onClick={() => {
                    openForm(reminder);
                  }}
                />
                <IconButton
                  icon="trash"
                  label={`Excluir ${reminder.title}`}
                  onClick={() => {
                    remove.reset();
                    setDeleting(reminder);
                  }}
                />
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

      <ConfirmModal
        open={deleting !== undefined}
        title="Excluir lembrete?"
        description={`“${deleting?.title ?? ""}” será excluído. Não há como desfazer.`}
        loading={remove.isPending}
        onConfirm={() => {
          if (!deleting) return;
          const { id } = deleting;
          remove.mutate(id, {
            onSuccess: () => {
              setDeleting(undefined);
              if (editing?.id === id) setEditing(undefined);
              toast({ tone: "success", message: "Lembrete excluído." });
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
