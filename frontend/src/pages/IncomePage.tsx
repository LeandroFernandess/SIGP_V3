import { useState } from "react";

import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { EmptyState } from "../components/EmptyState";
import { LoadError } from "../components/LoadError";
import { Spinner } from "../components/Spinner";
import { useToast } from "../components/toastContext";
import { IncomeForm } from "../features/income/IncomeForm";
import { useSalary } from "../features/income/api";
import { useReturnFocus } from "../features/sections/sectionData";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { money, moment } from "../lib/format";

/** Tela `/renda` (RF09): o salário mensal, um valor por pessoa. */
export function IncomePage({ label }: { label: string }) {
  useDocumentTitle(label);
  const toast = useToast();
  const salary = useSalary();
  // `true`: o formulário aberto (para alterar; sem valor, ele já é a tela).
  const [editing, setEditing] = useState(false);
  const { fallback: mainButton, ...focus } = useReturnFocus(salary.data);

  if (!salary.data) {
    return (
      <>
        <h1 className="mb-4 text-2xl font-semibold">{label}</h1>
        {salary.isError ? (
          <LoadError
            message="Não foi possível carregar a sua renda."
            onRetry={() => {
              void salary.refetch();
            }}
          />
        ) : (
          <Spinner size={24} />
        )}
      </>
    );
  }

  const hasSalary = salary.data.amount !== null;

  return (
    <>
      <h1 className="mb-4 text-2xl font-semibold">{label}</h1>
      {!hasSalary && !editing && (
        <EmptyState
          illustration="income"
          title="Nenhum salário cadastrado"
          description="Digite o salário mensal para vê-lo aqui e no Início."
        />
      )}
      {hasSalary && !editing && (
        <Card title="Salário mensal">
          <p className="text-3xl font-semibold wrap-anywhere">{money(salary.data.amount)}</p>
          <p className="mt-1 text-sm text-muted">Atualizado em {moment(salary.data.updated_at)}</p>
          <Button
            ref={mainButton}
            variant="secondary"
            className="mt-4"
            onClick={() => {
              focus.remember();
              setEditing(true);
            }}
          >
            Alterar salário
          </Button>
        </Card>
      )}
      {(editing || !hasSalary) && (
        <IncomeForm
          // Fechar o formulário e reabrir começa do valor gravado.
          key={editing ? "editar" : "novo"}
          salary={hasSalary ? salary.data : undefined}
          onCancel={
            hasSalary
              ? () => {
                  setEditing(false);
                  focus.back();
                }
              : undefined
          }
          onSaved={() => {
            toast({ tone: "success", message: "Salário salvo." });
            setEditing(false);
            focus.back();
          }}
        />
      )}
    </>
  );
}
