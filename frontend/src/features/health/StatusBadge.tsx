import { Badge, type BadgeTone } from "../../components/Badge";
import type { IconName } from "../../icons/registry";
import type { ResultStatus } from "./api";

/** Ícone e tom de cada situação (RF10.5: nunca só a cor). O texto vem da API. */
const LOOK: Record<ResultStatus, { tone: BadgeTone; icon: IconName }> = {
  low: { tone: "warning", icon: "arrow-down" },
  high: { tone: "warning", icon: "arrow-up" },
  in_range: { tone: "success", icon: "check-circle" },
  no_reference: { tone: "neutral", icon: "info" },
};

/** A situação de um resultado em relação à faixa de referência. */
export function StatusBadge({ status, label }: { status: ResultStatus; label: string }) {
  return <Badge {...LOOK[status]}>{label}</Badge>;
}
