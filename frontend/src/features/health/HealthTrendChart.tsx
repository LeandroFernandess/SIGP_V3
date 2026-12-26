import { useId, type ReactNode } from "react";

import { Button } from "../../components/Button";
import { List, type ListColumn } from "../../components/List";
import { useElementWidth } from "../../hooks/useElementWidth";
import { day, decimal } from "../../lib/format";
import type { HistoryPoint } from "./api";
import { referenceText } from "./reference";
import { StatusBadge } from "./StatusBadge";
import { trendScale } from "./trend";

const outOfRange = (point: HistoryPoint) => point.status === "low" || point.status === "high";

/** O losango dos pontos fora da faixa, centrado em `x`, `y`. */
const diamond = (x: number, y: number, size: number) =>
  `M ${x} ${y - size} L ${x + size} ${y} L ${x} ${y + size} L ${x - size} ${y} Z`;

/** Propriedades do {@link HealthTrendChart}. */
export interface HealthTrendChartProps {
  marker: string;
  unit: string;
  /** Em ordem de data, todos da mesma unidade. */
  points: readonly HistoryPoint[];
  /** A faixa do resultado mais recente. */
  referenceMin: string | null;
  referenceMax: string | null;
  /** Abre o exame de origem de um ponto. */
  onOpen: (examId: number) => void;
}

/**
 * O histórico de um marcador numa unidade (RF10.6): gráfico de linha em SVG com a
 * faixa de referência sombreada, os pontos fora da faixa em losango e a tabela com
 * os mesmos dados, que é o caminho do teclado e do leitor de tela.
 */
export function HealthTrendChart({
  marker,
  unit,
  points,
  referenceMin,
  referenceMax,
  onOpen,
}: HealthTrendChartProps) {
  const titleId = useId();
  const [container, width] = useElementWidth<HTMLDivElement>(640);
  const scale = trendScale(points, referenceMin, referenceMax, width);
  const { plot, x, y, band } = scale;
  const outside = points.filter(outOfRange).length;
  const first = day(points[0]?.collected_on);
  const last = day(points.at(-1)?.collected_on);
  const period = points.length === 1 ? `em ${first}` : `de ${first} a ${last}`;
  const count = points.length === 1 ? "1 medição" : `${points.length} medições`;
  const limit = band ? null : (referenceMin ?? referenceMax);

  const columns: ListColumn<HistoryPoint>[] = [
    { key: "date", header: "Data", render: (point) => day(point.collected_on) },
    {
      key: "exam",
      header: "Exame",
      render: (point) => <span className="wrap-anywhere">{point.exam_name}</span>,
    },
    { key: "value", header: "Valor", render: (point) => `${decimal(point.value)} ${unit}` },
    {
      key: "reference",
      header: "Referência",
      render: (point) => referenceText(point.reference_min, point.reference_max),
    },
    {
      key: "status",
      header: "Situação",
      render: (point) => <StatusBadge status={point.status} label={point.status_label} />,
    },
  ];

  return (
    <div className="flex flex-col gap-3">
      <div ref={container} className="min-w-0 rounded-md border border-border bg-surface">
        <svg
          role="img"
          aria-labelledby={titleId}
          viewBox={`0 0 ${scale.width} ${scale.height}`}
          className="block h-auto w-full text-xs"
        >
          <title id={titleId}>
            {`Gráfico de ${marker} em ${unit}: ${count} ${period}, ${outside} fora da faixa.`}
          </title>
          {band && (
            <rect
              data-part="faixa"
              className="fill-success/15"
              x={plot.left}
              y={band.y}
              width={plot.right - plot.left}
              height={Math.max(band.height, 1)}
            />
          )}
          {scale.yTicks.map((tick) => (
            <g key={tick}>
              <line
                className="stroke-border"
                x1={plot.left}
                x2={plot.right}
                y1={y(tick)}
                y2={y(tick)}
              />
              <text className="fill-muted" x={plot.left - 6} y={y(tick) + 4} textAnchor="end">
                {decimal(String(tick), 10)}
              </text>
            </g>
          ))}
          {limit !== null && (
            <line
              data-part="limite"
              className="stroke-success"
              strokeWidth={2}
              strokeDasharray="6 4"
              x1={plot.left}
              x2={plot.right}
              y1={y(Number(limit))}
              y2={y(Number(limit))}
            />
          )}
          {scale.xTicks.map((date, index) => (
            <text
              key={date}
              className="fill-muted"
              x={x(date)}
              y={scale.height - 8}
              textAnchor={
                scale.xTicks.length === 1 || (index > 0 && index < scale.xTicks.length - 1)
                  ? "middle"
                  : index === 0
                    ? "start"
                    : "end"
              }
            >
              {day(date)}
            </text>
          ))}
          <polyline
            className="fill-none stroke-primary"
            strokeWidth={2}
            points={points
              .map((point) => `${x(point.collected_on)},${y(Number(point.value))}`)
              .join(" ")}
          />
          {points.map((point) => {
            const left = x(point.collected_on);
            const top = y(Number(point.value));
            return (
              <g
                key={point.result_id}
                className="cursor-pointer"
                onClick={() => {
                  onOpen(point.exam_id);
                }}
              >
                <title>
                  {`${day(point.collected_on)}: ${decimal(point.value)} ${unit} (${point.status_label})`}
                </title>
                {/* Área de clique maior que o desenho. */}
                <circle cx={left} cy={top} r={16} className="fill-transparent" />
                {outOfRange(point) ? (
                  <path
                    data-shape="diamond"
                    className="fill-danger stroke-surface"
                    strokeWidth={2}
                    d={diamond(left, top, 8)}
                  />
                ) : (
                  <circle
                    data-shape="circle"
                    className="fill-primary stroke-surface"
                    strokeWidth={2}
                    cx={left}
                    cy={top}
                    r={5}
                  />
                )}
              </g>
            );
          })}
        </svg>
      </div>
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-fg-soft">
        <Legend text="Dentro da faixa ou sem referência">
          <circle cx={8} cy={8} r={5} className="fill-primary" />
        </Legend>
        <Legend text="Fora da faixa">
          <path d={diamond(8, 8, 7)} className="fill-danger" />
        </Legend>
        {band && (
          <Legend text="Faixa de referência do resultado mais recente">
            <rect x={1} y={3} width={14} height={10} className="fill-success/15 stroke-success" />
          </Legend>
        )}
        {limit !== null && (
          <Legend text="Limite de referência do resultado mais recente">
            <line x1={0} x2={16} y1={8} y2={8} strokeDasharray="4 3" className="stroke-success" />
          </Legend>
        )}
      </ul>
      <List
        caption={`Valores de ${marker} em ${unit}`}
        columns={columns}
        rows={points}
        rowKey={(point) => point.result_id}
        actions={(point) => (
          <Button
            variant="ghost"
            size="sm"
            icon="file-text"
            aria-label={`Abrir o exame de ${day(point.collected_on)} (${point.exam_name})`}
            onClick={() => {
              onOpen(point.exam_id);
            }}
          >
            Abrir exame
          </Button>
        )}
      />
    </div>
  );
}

function Legend({ text, children }: { text: string; children: ReactNode }) {
  return (
    <li className="flex items-center gap-1.5">
      <svg viewBox="0 0 16 16" width={16} height={16} aria-hidden="true" focusable="false">
        {children}
      </svg>
      {text}
    </li>
  );
}
