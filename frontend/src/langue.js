import { TEXTES } from "./textes.js";

export const LANGUES = [
  { code: "fr", nom: "Français", regional: "fr-FR" },
  { code: "ar", nom: "العربية", regional: "ar-MA-u-nu-latn" }, // chiffres 0-9, comme sur le site du SGG
  { code: "en", nom: "English", regional: "en-GB" },
];
const CLE = "langue";

function langueChoisie() {
  try {
    const code = localStorage.getItem(CLE);
    return LANGUES.some((l) => l.code === code) ? code : "fr";
  } catch {
    return "fr"; // mémoire du navigateur bloquée
  }
}

/** Langue du site, fixe jusqu'au prochain chargement de la page. */
export const langue = langueChoisie();
const rang = LANGUES.findIndex((l) => l.code === langue);
export const { regional } = LANGUES[rang];
document.documentElement.lang = langue;
document.documentElement.dir = langue === "ar" ? "rtl" : "ltr";

/** Recharge la même page, avec ses filtres, dans une autre langue. */
export function changerLangue(code) {
  try {
    localStorage.setItem(CLE, code);
  } catch { /* le site reste en français */ }
  window.location.reload();
}

/** Texte de l'interface : t("rendu_le", { date }). */
export function t(cle, valeurs = {}) {
  const texte = TEXTES[cle][rang];
  return typeof texte === "function" ? texte(valeurs) : texte;
}

export const nombre = (n) => n.toLocaleString(regional);
/** « 12 avis », accordé selon la langue. */
export const nAvis = (n) => t("n_avis", { n, v: nombre(n) });
