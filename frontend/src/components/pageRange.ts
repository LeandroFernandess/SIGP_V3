/**
 * Páginas mostradas pela paginação: a primeira, a última e as vizinhas da
 * atual; `null` marca o trecho omitido.
 *
 * @param page - página atual, a partir de 1
 * @param pageCount - total de páginas
 */
export function pageRange(page: number, pageCount: number): (number | null)[] {
  const wanted = [1, page - 1, page, page + 1, pageCount];
  const pages = [...new Set(wanted)]
    .filter((item) => item >= 1 && item <= pageCount)
    .sort((a, b) => a - b);

  return pages.flatMap((item, index) => {
    const previous = pages[index - 1];
    if (previous === undefined || item - previous === 1) return [item];
    // Um número só no vão ocupa o mesmo espaço das reticências.
    return item - previous === 2 ? [item - 1, item] : [null, item];
  });
}
