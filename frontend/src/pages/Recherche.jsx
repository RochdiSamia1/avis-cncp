import { avecLangue, useApi } from "../api.js";
import BarreRecherche from "../components/BarreRecherche.jsx";
import Facettes from "../components/Facettes.jsx";
import FiltresActifs from "../components/FiltresActifs.jsx";
import ListeAvis from "../components/ListeAvis.jsx";
import Page from "../components/Page.jsx";
import Pagination from "../components/Pagination.jsx";
import { useFiltres } from "../useFiltres.js";
import { nAvis, nombre, t } from "../langue.js";
import { useTitre } from "../useTitre.js";

export default function Recherche() {
  useTitre(t("rechercher_avis"));
  const filtres = useFiltres();
  const { donnees: d, erreur, chargement } = useApi("/api/avis?" + filtres.requete);
  const q = filtres.valeur("q"), champ = filtres.valeur("champ");
  const premier = d ? (d.page - 1) * d.par + 1 : 0;

  return (
    <Page titre={t("rechercher_avis")}>
      <div className="criteres">
        <BarreRecherche key={q} q={q} champ={champ} envoyer={filtres.poser} />
        <Facettes comptes={d?.comptes} filtres={filtres} />
      </div>
      <FiltresActifs filtres={filtres} />

      <div className={chargement ? "resultats chargement" : "resultats"} aria-busy={chargement}>
        {erreur && <p className="message" role="alert">{erreur}</p>}
        {d && (
          <>
            <div className="titre-panneau">
              <p aria-live="polite">
                <strong className="total">{nAvis(d.total)}</strong>
                {d.avis.length > 0 && <span className="note"> · {t("affichage", { a: nombre(premier), b: nombre(premier + d.avis.length - 1) })}</span>}
              </p>
              <div className="actions">
                <label>
                  {t("afficher")}{" "}
                  <select value={d.par} onChange={(e) => filtres.poser({ par: e.target.value })}>
                    {[10, 20, 50].map((n) => <option key={n}>{n}</option>)}
                  </select>
                </label>
                <select aria-label={t("trier")} value={filtres.valeur("tri")} onChange={(e) => filtres.poser({ tri: e.target.value })}>
                  <option value="">{t(q ? "pertinents" : "recents")}</option>
                  {q && <option value="recent">{t("recents")}</option>}
                  <option value="ancien">{t("anciens")}</option>
                </select>
                <a className="bouton" href={avecLangue("/api/export.xlsx?" + filtres.requete)} download>{t("exporter_excel")}</a>
                <a className="bouton secondaire" href={avecLangue("/api/export.csv?" + filtres.requete)} download>{t("exporter_csv")}</a>
              </div>
            </div>
            {d.avis.length ? <ListeAvis avis={d.avis} avecThemes /> : (
              <p className="message">{t("aucun_resultat")}</p>
            )}
            <Pagination page={d.page} pages={d.pages} allerPage={filtres.allerPage} />
          </>
        )}
      </div>
    </Page>
  );
}
