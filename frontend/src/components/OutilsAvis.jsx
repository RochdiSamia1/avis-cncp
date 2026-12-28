import { useState } from "react";
import { Link } from "react-router-dom";
import { t } from "../langue.js";

/** Imprimer, copier la référence, passer à l'avis voisin. `direct` : la page n'a pas été ouverte depuis le site. */
export default function OutilsAvis({ avis: a, direct }) {
  const [copie, setCopie] = useState(false);
  const copier = async () => {
    const reference = t("reference", { n: a.numero, date: a.date, objet: a.objet });
    try {
      await navigator.clipboard.writeText(reference);
      setCopie(true);
      setTimeout(() => setCopie(false), 2500);
    } catch {
      window.prompt(t("copier_reference"), reference); // copie automatique refusée par le navigateur
    }
  };
  // `replace` : « Retour » ramène toujours à la liste, même après plusieurs avis voisins.
  const voisin = (v, cle) => v && <Link to={`/avis/${v.id}`} replace state={{ direct }} title={t("avis_numero", { n: v.numero })}>{t(cle)}</Link>;
  return (
    <div className="actions outils">
      <button type="button" className="bouton secondaire" onClick={() => window.print()}>{t("imprimer")}</button>
      <button type="button" className="bouton secondaire" onClick={copier}>{t("copier_reference")}</button>
      <span role="status" className="note">{copie && t("reference_copiee")}</span>
      <nav>{voisin(a.precedent, "avis_precedent")}{voisin(a.suivant, "avis_suivant")}</nav>
    </div>
  );
}
