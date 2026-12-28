import { useOptions } from "../Cadre.jsx";
import { sensDe } from "../sens.js";
import { t } from "../langue.js";

export default function FiltresActifs({ filtres }) {
  const options = useOptions();
  const nommer = {
    annee: (v) => v,
    resultat: (v) => sensDe(v).nom,
    theme: (v) => options.themes[v] || v,
    langue: (v) => options.langues[v] || v,
    texte: (v) => options.textes[v] || v,
  };
  const puces = Object.entries(nommer).flatMap(([cle, nom]) =>
    filtres.valeurs(cle).map((v) => ({ cle: cle + v, nom: nom(v), retirer: () => filtres.basculer(cle, v) })));
  const q = filtres.valeur("q");
  if (q) puces.unshift({ cle: "q", nom: q, retirer: () => filtres.poser({ q: "" }) });
  if (filtres.valeur("verifier")) puces.push({ cle: "verifier", nom: t("a_verifier"), retirer: () => filtres.poser({ verifier: "" }) });

  if (!puces.length) return null;
  return (
    <div className="actifs">
      {puces.map((p) => (
        <button key={p.cle} type="button" aria-label={t("retirer_filtre", { nom: p.nom })} onClick={p.retirer}>
          <bdi>{p.nom}</bdi> ×
        </button>
      ))}
      {puces.length > 1 && <button type="button" className="lien" onClick={filtres.effacer}>{t("tout_effacer")}</button>}
    </div>
  );
}
