/* Moeda e datas em pt-BR (CA-RNF.4) e o preço digitado virando texto decimal. */
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  date,
  day,
  fileSize,
  money,
  moneyInput,
  moment,
  parseMoney,
  percent,
  today,
} from "../lib/format";

/** O Intl separa "R$" do número com um espaço sem quebra. */
const brl = (text: string) => text.replace("R$ ", "R$\u00a0");

describe("money", () => {
  it.each([
    ["1234.56", "R$ 1.234,56"],
    ["0.00", "R$ 0,00"],
    ["0", "R$ 0,00"],
    ["0.5", "R$ 0,50"],
    ["1234567.8", "R$ 1.234.567,80"],
    ["9999999999.99", "R$ 9.999.999.999,99"],
    [1234.56, "R$ 1.234,56"],
  ])("%s vira %s (CA-RNF.4)", (value, expected) => {
    expect(money(value)).toBe(brl(expected));
  });

  it("mostra o sinal de um valor negativo", () => {
    expect(money("-10")).toBe(brl("-R$ 10,00"));
  });

  it("zero negativo é zero, sem sinal", () => {
    expect(money("-0.00")).toBe(brl("R$ 0,00"));
    expect(money(-0)).toBe(brl("R$ 0,00"));
  });

  it("respeita outra moeda, e sem moeda usa o real", () => {
    expect(money("1", "USD")).toBe("US$\u00a01,00");
    expect(money("1", "")).toBe(brl("R$ 1,00"));
  });

  it.each([null, undefined, "", "   ", "abc", Number.NaN, Number.POSITIVE_INFINITY])(
    "sem valor (%s) mostra um travessão, nunca NaN",
    (value) => {
      expect(money(value)).toBe("—");
    },
  );
});

describe("day", () => {
  it("um dia da API vira dd/mm/aaaa, sem fuso (CA-RNF.4)", () => {
    expect(day("2026-12-24")).toBe("24/12/2026");
    expect(day("2027-01-01")).toBe("01/01/2027");
  });

  it.each([
    null,
    undefined,
    "",
    "abc",
    "24/12/2026",
    "2026-12-24T10:00:00Z",
    "2026-02-31",
    "2026-13-01",
    "2026-00-10",
    "2025-02-29",
  ])("o que não é um dia (%s) mostra um travessão", (value) => {
    expect(day(value)).toBe("—");
  });

  it("aceita o 29 de fevereiro de um ano bissexto", () => {
    expect(day("2024-02-29")).toBe("29/02/2024");
  });
});

describe("date e moment", () => {
  it("usam o fuso de São Paulo, não o de quem roda", () => {
    // 02:00 em UTC ainda é o dia anterior em São Paulo.
    expect(date("2026-12-24T02:00:00Z")).toBe("23/12/2026");
    expect(date("2027-01-01T02:59:59Z")).toBe("31/12/2026");
    expect(date("2027-01-01T03:00:00Z")).toBe("01/01/2027");
    expect(moment("2026-12-24T12:30:00Z")).toBe("24/12/2026, 09:30");
  });

  it.each([null, undefined, "", "abc", "2026-02-30T12:00:00Z", "2026-04-31T12:00:00Z"])(
    "sem instante válido (%s), um travessão",
    (value) => {
      expect(date(value)).toBe("—");
      expect(moment(value)).toBe("—");
    },
  );

  it("uma data sem hora é o próprio dia, sem voltar por causa do fuso", () => {
    expect(date("2026-12-24")).toBe("24/12/2026");
    expect(moment("2026-12-24")).toBe("24/12/2026");
    expect(date("2026-02-31")).toBe("—");
  });
});

describe("parseMoney", () => {
  it.each([
    ["1.234,56", "1234.56"],
    ["1234,56", "1234.56"],
    ["1.234", "1234.00"],
    ["1234", "1234.00"],
    ["0,00", "0.00"],
    ["0", "0.00"],
    ["0,5", "0.50"],
    ["007,1", "7.10"],
    ["  12,00  ", "12.00"],
    ["R$ 1.234,56", "1234.56"],
    ["R$\u00a01.234,56", "1234.56"],
    ["r$10", "10.00"],
    ["1.234.567,89", "1234567.89"],
    // Quem recusa o negativo é a API, com a mensagem dela no campo.
    ["-5", "-5.00"],
    ["12345678901", "12345678901.00"],
  ])("%j vira %j", (text, expected) => {
    expect(parseMoney(text)).toBe(expected);
  });

  it("zero negativo é zero", () => {
    expect(parseMoney("-0,00")).toBe("0.00");
    expect(parseMoney("-0")).toBe("0.00");
  });

  it.each(["", "   "])("vazio (%j) é sem preço", (text) => {
    expect(parseMoney(text)).toBeNull();
  });

  it.each([
    "abc",
    "1.5",
    "12.50",
    "1.23.456",
    "1,234",
    "1,2,3",
    "1.000.00",
    "12.34,0",
    "1234.567",
    "1e3",
    "NaN",
    "Infinity",
    "R$",
    ",",
    ",5",
    "5,",
    "1 000",
    "--1",
  ])("o que não é um valor em pt-BR (%j) é recusado, sem adivinhar", (text) => {
    expect(parseMoney(text)).toBeUndefined();
  });
});

describe("moneyInput", () => {
  it("prepara o texto do campo a partir do decimal da API", () => {
    expect(moneyInput("1234.50")).toBe("1.234,50");
    expect(moneyInput("0.00")).toBe("0,00");
    expect(moneyInput("9999999999.99")).toBe("9.999.999.999,99");
    expect(moneyInput("-5.00")).toBe("-5,00");
    expect(moneyInput(null)).toBe("");
    expect(moneyInput(undefined)).toBe("");
  });

  it("o que não é um número fica vazio, nunca NaN", () => {
    expect(moneyInput("abc")).toBe("");
    expect(moneyInput("Infinity")).toBe("");
  });

  it("o que sai volta igual pelo parseMoney", () => {
    for (const value of ["0.00", "7.10", "1234.56", "1234567.89"]) {
      expect(parseMoney(moneyInput(value))).toBe(value);
    }
  });
});

describe("today", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("é o dia em São Paulo mesmo quando em UTC já é o dia seguinte", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-26T02:00:00Z"));

    expect(today()).toBe("2026-12-25");
  });

  it("sai no formato do campo de data", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-25T12:00:00-03:00"));

    expect(today()).toBe("2026-12-25");
  });
});

describe("percent", () => {
  it("escreve o percentual da API em pt-BR com duas casas", () => {
    expect(percent("5.14")).toBe("5,14%");
    expect(percent("100.00")).toBe("100,00%");
    expect(percent("-1234.5")).toBe("-1.234,50%");
    expect(percent("-0.00")).toBe("0,00%");
  });

  it("sem valor, mostra o travessão, nunca NaN", () => {
    for (const value of [null, undefined, "", "abc"]) {
      expect(percent(value)).toBe("—");
    }
  });
});

describe("fileSize", () => {
  it.each([
    [0, "0 KB"],
    [1, "1 KB"],
    [512, "1 KB"],
    [1023, "1 KB"],
    [1024, "1 KB"],
    [1536, "2 KB"],
    [300 * 1024, "300 KB"],
    [1024 * 1024 - 1, "1 MB"],
    [1024 * 1024, "1 MB"],
    [1.5 * 1024 * 1024, "1,5 MB"],
    [10 * 1024 * 1024, "10 MB"],
    [1234.5 * 1024 * 1024, "1.234,5 MB"],
  ])("%s bytes vira %s", (bytes, expected) => {
    expect(fileSize(bytes)).toBe(expected);
  });

  it.each([null, undefined, -1, Number.NaN, Number.POSITIVE_INFINITY])(
    "sem um tamanho válido (%s), mostra o traço",
    (value) => {
      expect(fileSize(value)).toBe("—");
    },
  );
});
