import { cx } from "../../lib/cx";
import type { Transaction } from "./api";
import { movement } from "./format";

/** O valor com o sinal normalizado e a palavra: a cor nunca vem sozinha. */
export function Amount({ row }: { row: Transaction }) {
  const { label, text } = movement(row);
  return (
    <span className={cx("inline-flex flex-col", label === "Entrada" && "text-success")}>
      <span className="font-semibold whitespace-nowrap">{text}</span>
      {label && <span className="text-sm">{label}</span>}
    </span>
  );
}
