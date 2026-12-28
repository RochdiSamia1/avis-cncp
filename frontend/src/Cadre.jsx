import { useState } from "react";
import { Link, NavLink, Outlet, ScrollRestoration, useOutletContext } from "react-router-dom";
import { useApi } from "./api.js";
import { LANGUES, changerLangue, langue, t } from "./langue.js";

const PAGES = [
  ["/avis", t("rechercher_avis")],
  ["/analyser", t("analyser")],
  ["/textes", t("textes_juridiques")],
  ["/aide", t("aide")],
];
const SITES = [
  ["https://www.sgg.gov.ma/Commissionnationaledelacommandepublique.aspx", t("page_cncp")],
  ["https://www.sgg.gov.ma", t("sgg")],
];

/** Libellés, années et contrôles : chargés une fois, partagés par toutes les pages. */
export const useOptions = () => useOutletContext();

export default function Cadre() {
  const { donnees: options, erreur } = useApi("/api/options");
  const [menu, setMenu] = useState(false); // sur téléphone, le menu est replié
  const fermer = () => setMenu(false);
  return (
    <>
      <a className="evitement" href="#contenu">{t("aller_contenu")}</a>
      <header className="entete">
        <div className="largeur">
          <Link to="/"><img src={langue === "ar" ? "/logo-ar.svg" : "/logo-fr.svg"} width="354" height="70" alt={t("logo")} /></Link>
          <div className="identite">
            <div className="langues" role="group" aria-label={t("langue_site")}>
              {LANGUES.map((l) => (
                <button key={l.code} type="button" lang={l.code} aria-pressed={l.code === langue} onClick={() => l.code !== langue && changerLangue(l.code)}>{l.nom}</button>
              ))}
            </div>
            <strong>{t("site")}</strong>
            <span>{t("commission")}</span>
          </div>
        </div>
      </header>
      <nav className="menu" aria-label={t("navigation")}>
        <div className={menu ? "largeur ouvert" : "largeur"}>
          <button type="button" className="ouvrir-menu" aria-expanded={menu} onClick={() => setMenu(!menu)}>
            <i aria-hidden="true" />{t(menu ? "fermer" : "menu")}
          </button>
          <NavLink to="/" end aria-label={t("tableau_bord")} title={t("tableau_bord")} onClick={fermer}>
            <svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true">
              <path fill="currentColor" d="M12 2 1 12h3v10h6v-7h4v7h6V12h3L19 8.4V3h-3v2.6z" />
            </svg>
          </NavLink>
          {PAGES.map(([adresse, nom]) => <NavLink key={adresse} to={adresse} onClick={fermer}>{nom}</NavLink>)}
        </div>
      </nav>
      <main id="contenu" tabIndex={-1}>
        {erreur && <p className="message" role="alert">{erreur}</p>}
        {options && <Outlet context={options} />}
      </main>
      <footer className="pied">
        <div className="largeur colonnes-pied">
          <section>
            <h2>{t("site")}</h2>
            <p>{t("pied_presentation")}</p>
          </section>
          <nav aria-label={t("pied_page")}>
            <h2>{t("rubriques")}</h2>
            <ul>{[["/", t("tableau_bord")], ...PAGES].map(([adresse, nom]) => <li key={adresse}><Link to={adresse}>{nom}</Link></li>)}</ul>
          </nav>
          <section>
            <h2>{t("sites_officiels")}</h2>
            <ul>{SITES.map(([adresse, nom]) => <li key={adresse}><a href={adresse} target="_blank" rel="noreferrer">{nom}</a></li>)}</ul>
          </section>
        </div>
        <p className="copyright"><span className="largeur">{t("copyright")}</span></p>
      </footer>
      <ScrollRestoration />
    </>
  );
}
