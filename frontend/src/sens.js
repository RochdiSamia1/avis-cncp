import { t } from "./langue.js";

/** Sens d'un avis : ordre, libellé court et couleur, identiques sur toutes les pages. */
export const SENS = [
  { code: "consultatif", nom: t("sens_consultatif"), couleur: "var(--sens-1)" },
  { code: "non_fondee", nom: t("sens_non_fondee"), couleur: "var(--sens-2)" },
  { code: "partielle", nom: t("sens_partielle"), couleur: "var(--sens-6)" },
  { code: "fondee", nom: t("sens_fondee"), couleur: "var(--sens-3)" },
  { code: "irrecevable", nom: t("sens_irrecevable"), couleur: "var(--sens-4)" },
  { code: "non_determine", nom: t("sens_non_determine"), couleur: "var(--sens-5)" },
];
export const sensDe = (code) => SENS.find((s) => s.code === code) || SENS.at(-1);
