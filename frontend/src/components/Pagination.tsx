import { cx } from "../lib/cx";
import { IconButton } from "./IconButton";
import { pageRange } from "./pageRange";

/** Propriedades do {@link Pagination}. */
export interface PaginationProps {
  /** Página atual, a partir de 1. */
  page: number;
  pageCount: number;
  onPageChange: (page: number) => void;
  label?: string;
}

/** Navegação entre páginas de uma lista. No celular mostra só "Página x de y". */
export function Pagination({
  page,
  pageCount,
  onPageChange,
  label = "Paginação",
}: PaginationProps) {
  if (pageCount <= 1) return null;

  return (
    <nav aria-label={label} className="flex items-center justify-center gap-1">
      <IconButton
        icon="chevron-left"
        label="Página anterior"
        disabled={page <= 1}
        onClick={() => {
          onPageChange(page - 1);
        }}
      />
      <span className="px-2 text-sm md:sr-only">
        Página {page} de {pageCount}
      </span>
      <ul className="hidden items-center gap-1 md:flex">
        {pageRange(page, pageCount).map((item, index) =>
          item === null ? (
            <li key={`gap-${index}`} aria-hidden="true" className="px-1 text-muted">
              …
            </li>
          ) : (
            <li key={item}>
              <button
                type="button"
                aria-current={item === page ? "page" : undefined}
                aria-label={`Página ${item}`}
                onClick={() => {
                  onPageChange(item);
                }}
                className={cx(
                  "size-11 rounded-sm font-semibold transition-colors duration-(--duration-hover)",
                  item === page ? "bg-primary text-on-primary" : "hover:bg-surface-soft",
                )}
              >
                {item}
              </button>
            </li>
          ),
        )}
      </ul>
      <IconButton
        icon="chevron-right"
        label="Próxima página"
        disabled={page >= pageCount}
        onClick={() => {
          onPageChange(page + 1);
        }}
      />
    </nav>
  );
}
