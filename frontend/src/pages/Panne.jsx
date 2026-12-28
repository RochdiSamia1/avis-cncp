import { t } from "../langue.js";

/** Affichée à la place d'une page blanche si l'interface rencontre une erreur imprévue. */
export default function Panne() {
  return (
    <main className="message" role="alert">
      <h1>{t("panne")}</h1>
      <p>{t("panne_texte")}</p>
      <p><button type="button" className="bouton" onClick={() => window.location.reload()}>{t("recharger")}</button> <a href="/">{t("introuvable_lien")}</a></p>
    </main>
  );
}
