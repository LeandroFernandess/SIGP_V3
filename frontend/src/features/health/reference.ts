import { decimal } from "../../lib/format";

/** A faixa do laudo por extenso: "70 a 99", "a partir de 70", "até 99" ou "—". */
export function referenceText(min: string | null | undefined, max: string | null | undefined) {
  if (min && max) return `${decimal(min)} a ${decimal(max)}`;
  if (min) return `a partir de ${decimal(min)}`;
  if (max) return `até ${decimal(max)}`;
  return "—";
}
