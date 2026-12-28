import { t } from "../langue.js";

/** L'OCR coupe chaque ligne : on recolle les phrases, sauf avant un tiret, une puce ou un numéro de liste. */
const recoller = (texte) => texte.replace(/\n(?!\s*(?:[-–•]|\d+\s?[-–.)]))/g, " ");

/** Conclusion d'un avis, avec les avertissements sur la lecture automatique. */
export default function Conclusion({ avis: a }) {
  return (
    <section>
      <h2>{t("conclusion")}</h2>
      <p className="conclusion" dir="auto">{recoller(a.conclusion) || t("conclusion_absente")}</p>
      {a.a_verifier && (
        <p className="alerte">{t("sens_incertain")}</p>
      )}
      {a.source_texte === "ocr" && <p className="note">{t("note_ocr")}</p>}
    </section>
  );
}
