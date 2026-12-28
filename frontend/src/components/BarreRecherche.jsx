import { useState } from "react";
import { t } from "../langue.js";

/** Champ de recherche. `envoyer({ q, champ })` est fourni par la page. */
export default function BarreRecherche({ q = "", champ = "", envoyer, avecChamp = true }) {
  const [texte, setTexte] = useState(q);

  const valider = (e) => {
    e.preventDefault();
    envoyer({ q: texte.trim(), champ });
  };

  return (
    <form className="recherche" role="search" onSubmit={valider}>
      <input
        type="search"
        dir={texte ? "auto" : undefined}
        autoComplete="off"
        aria-label={t("rechercher_avis")}
        placeholder={t("champ_recherche")}
        value={texte}
        onChange={(e) => setTexte(e.target.value)}
      />
      {avecChamp && (
        <select aria-label={t("ou_chercher")} value={champ} onChange={(e) => envoyer({ q: texte.trim(), champ: e.target.value })}>
          <option value="">{t("tout_texte")}</option>
          <option value="objet">{t("objet_seulement")}</option>
        </select>
      )}
      <button className="bouton">{t("rechercher")}</button>
    </form>
  );
}
