import type { AllocationSlice } from "./api";
import { money, percent } from "./format";

/**
 * A divisão do valor líquido: nome, valor e participação por escrito e uma barra
 * proporcional, só de desenho. Uma cor só: o que distingue as fatias é o nome.
 */
export function Allocation({
  title,
  slices,
}: {
  title: string;
  slices: readonly AllocationSlice[];
}) {
  if (slices.length === 0) return null;
  return (
    <div className="min-w-0">
      <h3 className="mb-2 font-semibold">{title}</h3>
      <ul aria-label={title} className="flex flex-col gap-3">
        {slices.map((slice) => (
          <li key={slice.value}>
            <div className="flex flex-wrap justify-between gap-x-3">
              <span className="wrap-anywhere">{slice.label}</span>
              <span className="font-semibold">
                {money(slice.balance)} · {percent(slice.share_pct)}
              </span>
            </div>
            <svg
              viewBox="0 0 100 8"
              preserveAspectRatio="none"
              aria-hidden="true"
              className="mt-1 block h-2 w-full rounded-full"
            >
              <rect width="100" height="8" className="fill-surface-soft" />
              <rect width={Number(slice.share_pct ?? 0)} height="8" className="fill-primary" />
            </svg>
          </li>
        ))}
      </ul>
    </div>
  );
}
