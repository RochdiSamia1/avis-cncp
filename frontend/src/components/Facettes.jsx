import { useEffect, useRef } from "react";
import { useOptions } from "../Cadre.jsx";
import { SENS } from "../sens.js";
import { nombre, t } from "../langue.js";

const NOMS_SENS = Object.fromEntries(SENS.map((s) => [s.code, s.nom]));

/** Ligne de listes déroulantes à choix multiple. Chaque choix indique combien d'avis il donnerait. */
export default function Facettes({ comptes, filtres }) {
  const options = useOptions();
  const zone = useRef(null);
  const annees = Object.fromEntries(options.annees.map((a) => [a, a]));
  const props = { comptes, filtres };

  // Une liste ouverte se ferme avec Échap ou par un clic ailleurs.
  useEffect(() => {
    const fermer = (e) => {
      if (e.type === "keydown" ? e.key !== "Escape" : zone.current.contains(e.target)) return;
      const ouverte = zone.current.querySelector("details[open]");
      if (!ouverte) return;
      if (ouverte.contains(document.activeElement)) ouverte.querySelector("summary").focus();
      ouverte.open = false;
    };
    document.addEventListener("pointerdown", fermer);
    document.addEventListener("keydown", fermer);
    return () => {
      document.removeEventListener("pointerdown", fermer);
      document.removeEventListener("keydown", fermer);
    };
  }, []);

  return (
    <div className="filtres" ref={zone} role="group" aria-label={t("filtres")}>
      <Facette titre={t("annee")} cle="annee" noms={annees} {...props} />
      <Facette titre={t("theme")} cle="theme" noms={options.themes} {...props} />
      <Facette titre={t("sens_avis")} cle="resultat" noms={NOMS_SENS} {...props} />
      <Facette titre={t("texte_juridique")} cle="texte" noms={options.textes} {...props} />
      <Facette titre={t("langue")} cle="langue" noms={options.langues} {...props} />
      <label className="case">
        <input
          type="checkbox"
          checked={filtres.valeur("verifier") === "1"}
          onChange={(e) => filtres.poser({ verifier: e.target.checked ? "1" : "" })}
        />
        {t("a_verifier_seulement")}
      </label>
    </div>
  );
}

function Facette({ titre, cle, noms, comptes, filtres }) {
  const choisis = filtres.valeurs(cle);
  const lignes = Object.entries(noms)
    .map(([code, nom]) => ({ code, nom, n: comptes?.[cle][code] || 0 }))
    .filter((l) => l.n || choisis.includes(l.code));
  // Les années vont de la plus récente à la plus ancienne, le reste du plus au moins fréquent.
  lignes.sort((a, b) => (cle === "annee" ? b.code - a.code : b.n - a.n));
  return (
    <details className={choisis.length ? "filtre choisi" : "filtre"} name="filtre">
      <summary>{titre}{choisis.length > 0 && ` (${choisis.length})`}</summary>
      <div className="choix">
        {lignes.length === 0 && <p className="note">{t("aucun_choix")}</p>}
        {lignes.map((l) => (
          <button key={l.code} type="button" aria-pressed={choisis.includes(l.code)} onClick={() => filtres.basculer(cle, l.code)}>
            <span>{l.nom}</span>
            <span className="n">{nombre(l.n)}</span>
          </button>
        ))}
      </div>
    </details>
  );
}
