import { Link } from "react-router-dom";
import { t } from "../langue.js";

/**
 * Gabarit commun, comme sur le site du SGG : bande bleue pleine largeur, puis cadre blanc sur fond arabesque.
 * `chemin` : pages entre l'accueil et celle-ci, [[adresse, nom]].
 */
export default function Page({ titre, intro, bande, chemin = [], accueil = false, children }) {
  return (
    <>
      <div className="bande">
        <div className={accueil ? "largeur" : "largeur une-ligne"}>
          <div>
            {!accueil && (
              <nav className="fil" aria-label={t("fil")}>
                <ol>
                  {[["/", t("accueil")], ...chemin].map(([adresse, nom]) => <li key={adresse}><Link to={adresse}>{nom}</Link></li>)}
                  <li aria-current="page">{titre}</li>
                </ol>
              </nav>
            )}
            <h1>{titre}</h1>
            {intro && <p>{intro}</p>}
            {bande}
          </div>
        </div>
      </div>
      <div className="largeur">
        <div className="cadre">{children}</div>
      </div>
    </>
  );
}
