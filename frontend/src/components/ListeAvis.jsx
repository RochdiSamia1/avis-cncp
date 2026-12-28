import { Link } from "react-router-dom";
import { useOptions } from "../Cadre.jsx";
import EtiquetteSens from "./EtiquetteSens.jsx";
import Surligne from "./Surligne.jsx";
import { langue, t } from "../langue.js";

/** Tableau d'avis à en-tête bleu. La page de recherche ajoute les thèmes et, pour une recherche par mot, le passage trouvé. */
export default function ListeAvis({ avis, avecThemes = false }) {
  const { themes } = useOptions();
  return (
    <div className={avecThemes ? "liste large" : "liste"}>
      <div className="liste-entete" aria-hidden="true">
        <span>{t("col_numero")}</span><span>{t("col_date")}</span><span>{t("col_objet")}</span>{avecThemes && <span>{t("col_themes")}</span>}<span>{t("col_sens")}</span>
      </div>
      <ol>
        {avis.map((a) => (
          <li key={a.id}>
            <Link to={`/avis/${a.id}`}>
              <strong>{a.numero}</strong>
              <time>{a.date}</time>
              <span className="corps">
                <span className="objet" dir="auto">{a.objet_trouve ? <Surligne morceaux={a.objet_trouve} /> : a.objet}</span>
                {a.passage && <span className="extrait" dir="auto"><Surligne morceaux={a.passage} /></span>}
              </span>
              {avecThemes && <span className="colonne-themes">{a.themes.map((x) => themes[x]).join(langue === "ar" ? "، " : ", ")}</span>}
              <span className="sens"><EtiquetteSens avis={a} /></span>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  );
}
