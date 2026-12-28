import { Link, useNavigate } from "react-router-dom";
import { useApi } from "../api.js";
import { useOptions } from "../Cadre.jsx";
import BarreRecherche from "../components/BarreRecherche.jsx";
import Graphique from "../components/Graphique.jsx";
import ListeAvis from "../components/ListeAvis.jsx";
import { SENS } from "../sens.js";
import Page from "../components/Page.jsx";
import { nombre, t } from "../langue.js";
import { useTitre } from "../useTitre.js";

export default function Accueil() {
  useTitre("");
  const options = useOptions();
  const aller = useNavigate();
  const { donnees: stats, erreur } = useApi("/api/statistiques");
  const { donnees: graphiques, erreur: erreurGraphiques } = useApi("/api/graphiques");
  const { avis, avis_avec_pdf } = options;
  const premiere = options.annees[0], derniere = options.annees.at(-1);

  const chercher = ({ q }) => aller(q ? "/avis?" + new URLSearchParams({ q }) : "/avis");
  const somme = (v) => Object.values(v).reduce((a, b) => a + b, 0);

  const themes = Object.entries(stats?.theme || {})
    .map(([cle, valeurs]) => ({ cle, nom: options.themes[cle] || cle, valeurs }))
    .sort((a, b) => somme(b.valeurs) - somme(a.valeurs));

  return (
    <Page
      titre={t("titre_accueil", { n: avis, v: nombre(avis), a: premiere, b: derniere })}
      intro={t("intro_accueil", { v: nombre(avis_avec_pdf) })}
      accueil
      bande={(
        <>
          <BarreRecherche envoyer={chercher} avecChamp={false} />
          <div className="raccourcis">
            <Link to="/analyser" className="vers-analyse">
              <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
                <path fill="none" stroke="currentColor" strokeWidth="2" d="M14 2.5H5.5v19h13V7zM14 2.5V7h4.5M12 18v-7m-3 3 3-3 3 3" />
              </svg>
              {t("analyser")}
            </Link>
            {stats && (
              <ul aria-label={t("themes_frequents")}>
                {themes.slice(0, 4).map((x) => <li key={x.cle}><Link to={`/avis?theme=${x.cle}`}>{x.nom}</Link></li>)}
              </ul>
            )}
          </div>
        </>
      )}
    >
      {erreur && <p className="message" role="alert">{erreur}</p>}
      {stats && (
        <>
          <section className="sens-chiffres" aria-label={t("avis_par_sens")}>
            {SENS.filter((s) => s.code !== "partielle" || stats.resultat[s.code]).map((s) => (
              <Link key={s.code} to={`/avis?resultat=${s.code}`}>
                <strong>{nombre(stats.resultat[s.code] || 0)} <small>{Math.round(((stats.resultat[s.code] || 0) / avis) * 100)} %</small></strong>
                <span><i className="pastille" style={{ background: s.couleur }} />{s.nom}</span>
              </Link>
            ))}
          </section>

          {erreurGraphiques && <p className="message" role="alert">{erreurGraphiques}</p>}
          <div className="graphiques">
            {graphiques?.map((g) => <Graphique key={g.cle} graphique={g} />)}
          </div>

          <section className="panneau">
            <div className="titre-panneau">
              <h2>{t("derniers_avis")}</h2>
              <Link to="/avis?tri=recent">{t("tous_les_avis")}</Link>
            </div>
            <ListeAvis avis={stats.derniers} />
          </section>
        </>
      )}
    </Page>
  );
}
