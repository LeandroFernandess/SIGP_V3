/*
 * Gráfico do histórico de um marcador (RF10.6): escala, faixa sombreada, pontos fora
 * da faixa, tabela equivalente e acessibilidade. O jsdom não mede SVG: as
 * coordenadas são calculadas pelo componente, com `viewBox`.
 */
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { HealthTrendChart } from "../features/health/HealthTrendChart";
import { trendScale } from "../features/health/trend";
import { historyPoint, nth } from "./fakeApi";

const points = [
  historyPoint(1, "2025-01-01", "90", { status: "in_range", status_label: "Dentro" }),
  historyPoint(2, "2025-07-01", "120", { status: "high", status_label: "Acima" }),
  historyPoint(3, "2026-01-01", "60", { status: "low", status_label: "Abaixo" }),
];

const chart = (props: Partial<Parameters<typeof HealthTrendChart>[0]> = {}) => {
  const onOpen = vi.fn();
  const view = render(
    <HealthTrendChart
      marker="Glicose"
      unit="mg/dL"
      points={points}
      referenceMin="70.0000"
      referenceMax="99.0000"
      onOpen={onOpen}
      {...props}
    />,
  );
  return { ...view, onOpen };
};

const graphic = () => screen.getByRole("img", { name: /^Gráfico de Glicose/ });
const marks = () => [...graphic().querySelectorAll("[data-shape]")];
const numbers = (markup: string) => [...markup.matchAll(/(?:x|y|cx|cy|width|height)="([^"]*)"/g)];

describe("escala", () => {
  const scale = trendScale(points, "70", "99", 640);

  it("o eixo x segue as datas e o y, os valores (para cima)", () => {
    const [first, second, third] = points.map((point) => scale.x(point.collected_on));
    expect(first).toBeLessThan(second ?? 0);
    expect(second).toBeLessThan(third ?? 0);
    // As pontas do período ficam nas pontas da área do gráfico.
    expect(first).toBe(scale.plot.left);
    expect(third).toBe(scale.plot.right);
    expect(scale.y(120)).toBeLessThan(scale.y(90));
    expect(scale.y(90)).toBeLessThan(scale.y(60));
  });

  it("o domínio inclui os limites da faixa e sobra uma folga", () => {
    const narrow = trendScale([nth(points, 0)], "10", "200", 640);

    expect(narrow.domain[0]).toBeLessThan(10);
    expect(narrow.domain[1]).toBeGreaterThan(200);
  });

  it("a faixa vai do máximo ao mínimo", () => {
    expect(scale.band).toEqual({ y: scale.y(99), height: scale.y(70) - scale.y(99) });
    expect(trendScale(points, "70", null, 640).band).toBeUndefined();
    expect(trendScale(points, null, null, 640).band).toBeUndefined();
  });

  it("um só ponto fica no meio, sem divisão por zero", () => {
    const single = trendScale([nth(points, 0)], null, null, 640);

    expect(single.x("2025-01-01")).toBe((single.plot.left + single.plot.right) / 2);
    expect(Number.isFinite(single.y(90))).toBe(true);
    expect(single.domain[0]).toBeLessThan(90);
    expect(single.domain[1]).toBeGreaterThan(90);
  });

  it.each([
    ["valores iguais", ["5", "5"]],
    ["tudo zero", ["0", "0"]],
    ["valores negativos", ["-3", "2"]],
    ["valores minúsculos", ["0.0001", "0.0002"]],
    ["valores enormes", ["9999999999", "1"]],
  ])("%s não quebra a escala", (_, values) => {
    const uneven = trendScale(
      values.map((value, index) => historyPoint(index + 1, "2025-01-01", value)),
      null,
      null,
      640,
    );

    for (const value of values) expect(Number.isFinite(uneven.y(Number(value)))).toBe(true);
    expect(uneven.yTicks.length).toBeGreaterThanOrEqual(2);
    expect(uneven.yTicks.length).toBeLessThanOrEqual(7);
    expect(uneven.domain[1]).toBeGreaterThan(uneven.domain[0]);
  });

  it("um valor não negativo nunca puxa o eixo para baixo de zero", () => {
    expect(trendScale([historyPoint(1, "2025-01-01", "0.2")], "0", "1", 640).domain[0]).toBe(0);
  });

  it("a margem do eixo y cresce com o tamanho dos rótulos, para não cortá-los", () => {
    const big = trendScale(
      [historyPoint(1, "2025-01-01", "9999999999"), historyPoint(2, "2025-02-01", "1")],
      null,
      null,
      320,
    );

    // "10.000.000.000" tem 14 caracteres, de uns 7 px cada.
    expect(big.plot.left).toBeGreaterThanOrEqual(14 * 7);
    expect(big.plot.right).toBeGreaterThan(big.plot.left);
    expect(scale.plot.left).toBeLessThanOrEqual(64);
  });

  it("um período estreito não repete o mesmo rótulo no eixo x", () => {
    const same = trendScale([nth(points, 0), nth(points, 0)], null, null, 640);

    expect(same.xTicks).toEqual(["2025-01-01"]);
    expect(trendScale(points, null, null, 640).xTicks).toEqual([
      "2025-01-01",
      "2025-07-01",
      "2026-01-01",
    ]);
    // Na tela estreita, só as pontas cabem.
    expect(trendScale(points, null, null, 320).xTicks).toEqual(["2025-01-01", "2026-01-01"]);
  });
});

describe("gráfico", () => {
  it("é uma imagem com nome que resume os dados", () => {
    chart();

    expect(graphic().getAttribute("viewBox")).toMatch(/^0 0 \d+ \d+$/);
    expect(graphic().querySelector("title")?.textContent).toBe(
      "Gráfico de Glicose em mg/dL: 3 medições de 01/01/2025 a 01/01/2026, 2 fora da faixa.",
    );
  });

  it("sombreia a faixa de referência só quando há os dois limites", () => {
    const view = chart();
    expect(graphic().querySelector("[data-part=faixa]")).not.toBeNull();
    view.unmount();

    const single = chart({ referenceMax: null });
    expect(graphic().querySelector("[data-part=faixa]")).toBeNull();
    expect(graphic().querySelectorAll("[data-part=limite]")).toHaveLength(1);
    single.unmount();

    chart({ referenceMin: null, referenceMax: null });
    expect(graphic().querySelector("[data-part=faixa]")).toBeNull();
    expect(graphic().querySelector("[data-part=limite]")).toBeNull();
  });

  it("os pontos fora da faixa têm outra forma, não só outra cor", () => {
    chart();

    expect(marks().map((mark) => mark.getAttribute("data-shape"))).toEqual([
      "circle",
      "diamond",
      "diamond",
    ]);
    expect(screen.getByText("Fora da faixa")).toBeDefined();
    expect(screen.getByText("Faixa de referência do resultado mais recente")).toBeDefined();
  });

  it("passar o mouse num ponto diz a data, o valor e a situação", () => {
    chart();

    expect(marks()[1]?.parentElement?.querySelector("title")?.textContent).toBe(
      "01/07/2025: 120 mg/dL (Acima)",
    );
  });

  it("clicar num ponto abre o exame de origem", async () => {
    const { onOpen } = chart();

    await userEvent.click(nth(marks(), 1));

    expect(onOpen).toHaveBeenCalledExactlyOnceWith(2);
  });

  it.each([
    ["um ponto", points.slice(0, 1)],
    ["dois pontos", points.slice(0, 2)],
  ])("com %s não há coordenada inválida", (_, few) => {
    const { container } = chart({ points: few, referenceMin: null, referenceMax: null });

    const found = numbers(container.innerHTML);
    expect(found.length).toBeGreaterThan(0);
    for (const [, value] of found) expect(value).not.toMatch(/NaN|Infinity/);
  });

  it("a tabela tem os mesmos dados e abre o exame pelo teclado", async () => {
    const { onOpen } = chart();

    const table = screen.getByRole("table", { name: "Valores de Glicose em mg/dL" });
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows).toHaveLength(3);
    expect(rows[1]?.textContent).toContain("01/07/2025");
    expect(rows[1]?.textContent).toContain("Exame 2");
    expect(rows[1]?.textContent).toContain("120 mg/dL");
    expect(rows[1]?.textContent).toContain("70 a 99");
    expect(rows[1]?.textContent).toContain("Acima");

    await userEvent.click(
      within(nth(rows, 2)).getByRole("button", { name: /^Abrir exame de 01\/01\/2026/ }),
    );
    expect(onOpen).toHaveBeenCalledExactlyOnceWith(3);
  });
});
