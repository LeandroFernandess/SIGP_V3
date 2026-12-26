import { useState } from "react";
import { useSearchParams } from "react-router";

import { Views } from "../components/Views";
import { CompareExams } from "../features/health/CompareExams";
import { ComparePeriods } from "../features/health/ComparePeriods";
import { ExamsView, type Editing } from "../features/health/ExamsView";
import { HistoryView } from "../features/health/HistoryView";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

const VIEWS = ["exames", "historico", "comparar", "periodos"];

/** O endereço de uma visão: a primeira não leva parâmetro. */
const addressOf = (view: string, marker?: number): Record<string, string> => {
  if (view === "exames") return {};
  return marker === undefined ? { ver: view } : { ver: view, marcador: String(marker) };
};

/** Tela `/exames` (RF10). A visão e o marcador ficam no endereço, para o voltar. */
export function HealthPage({ label }: { label: string }) {
  useDocumentTitle(label);
  const [params, setParams] = useSearchParams();
  const asked = params.get("ver") ?? "";
  const view = VIEWS.includes(asked) ? asked : "exames";
  const marker = Number(params.get("marcador")) || undefined;
  // O histórico escondido continua no mesmo marcador, com o filtro e o que foi digitado.
  const [kept, setKept] = useState(marker);
  if (view === "historico" && marker !== kept) setKept(marker);
  const [editing, setEditing] = useState<Editing>();

  const openExam = (id: number) => {
    setEditing(id);
    setParams({});
  };

  return (
    <>
      <h1 className="mb-4 text-2xl font-semibold">{label}</h1>
      <Views
        label="Visões dos exames"
        active={view}
        onSelect={(next) => {
          setParams(addressOf(next, next === "historico" ? kept : undefined), {
            replace: true,
          });
        }}
        views={[
          {
            id: "exames",
            label: "Exames",
            content: <ExamsView editing={editing} setEditing={setEditing} />,
          },
          {
            id: "historico",
            label: "Histórico",
            content: (
              <HistoryView
                markerId={view === "historico" ? marker : kept}
                onOpenExam={openExam}
                onMerged={(id) => {
                  setParams(addressOf("historico", id), { replace: true });
                }}
              />
            ),
          },
          { id: "comparar", label: "Comparar exames", content: <CompareExams /> },
          { id: "periodos", label: "Comparar períodos", content: <ComparePeriods /> },
        ]}
      />
    </>
  );
}
