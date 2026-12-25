/*
 * Como as Finanças mostram um lançamento. Moeda e datas vêm de `lib/format`,
 * reexportadas aqui para as telas da seção.
 */
import { money } from "../../lib/format";
import type { Transaction } from "./api";

export { day, money, moment, percent, quantity } from "../../lib/format";

/** O sentido de um lançamento para quem lê. */
export interface Movement {
  /** Vazio quando o valor é zero. */
  label: "Entrada" | "Saída" | "";
  text: string;
}

/**
 * Normaliza o sinal (RF24.9). No cartão o banco manda a compra positiva e o
 * pagamento ou estorno negativo; na conta, a saída já vem negativa.
 */
export function movement({ amount, account }: Pick<Transaction, "amount" | "account">): Movement {
  const value = Number(amount);
  if (value === 0) return { label: "", text: money(0) };
  const incoming = account.account_type === "CREDIT" ? value < 0 : value > 0;
  return {
    label: incoming ? "Entrada" : "Saída",
    text: `${incoming ? "+" : "−"}${money(Math.abs(value))}`,
  };
}
