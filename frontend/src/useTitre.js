import { useEffect } from "react";
import { t } from "./langue.js";

/** Titre de l'onglet du navigateur. */
export function useTitre(titre) {
  useEffect(() => {
    document.title = titre ? `${titre} | ${t("site")}` : t("site");
  }, [titre]);
}
