import { t } from "../langue.js";

/** Première page, dernière page et voisines de la page courante. 0 représente « … ». */
function numeros(page, pages) {
  const visibles = [...new Set([1, page - 1, page, page + 1, pages])].filter((n) => n >= 1 && n <= pages);
  return visibles.flatMap((n, i) => (i && n - visibles[i - 1] > 1 ? [0, n] : [n]));
}

export default function Pagination({ page, pages, allerPage }) {
  if (pages < 2) return null;
  return (
    <nav className="pagination" aria-label={t("pages_resultats")}>
      <button type="button" disabled={page <= 1} onClick={() => allerPage(page - 1)}>{t("precedent")}</button>
      {numeros(page, pages).map((n, i) => (n ? (
        <button key={n} type="button" aria-label={t("page_n", { n })} aria-current={n === page ? "page" : undefined} onClick={() => allerPage(n)}>{n}</button>
      ) : <span key={`vide-${i}`}>…</span>))}
      <button type="button" disabled={page >= pages} onClick={() => allerPage(page + 1)}>{t("suivant")}</button>
    </nav>
  );
}
