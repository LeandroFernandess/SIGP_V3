/* Como as Finanças aparecem: R$ e datas em pt-BR, no fuso de São Paulo (RNF06). */
import type { Transaction } from "./api";

/** `"1248.73"` → `R$ 1.248,73`. */
export const money = (value: string | number, currency = "BRL") =>
  new Intl.NumberFormat("pt-BR", { style: "currency", currency: currency || "BRL" }).format(
    Number(value),
  );

/** `"2026-12-24"` → `24/12/2026`. Sem `Date`: um dia não tem fuso. */
export const day = (value: string | null | undefined) =>
  value ? value.split("-").reverse().join("/") : "—";

/** Um instante da API como data e hora de São Paulo. */
export const moment = (value: string) =>
  new Date(value).toLocaleString("pt-BR", {
    timeZone: "America/Sao_Paulo",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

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
