import { sensDe } from "../sens.js";
import { t } from "../langue.js";

export default function EtiquetteSens({ avis }) {
  const s = sensDe(avis.resultat);
  return (
    <>
      <span className="etiquette"><i className="pastille" style={{ background: s.couleur }} />{s.nom}</span>
      {avis.a_verifier && avis.pdf && <span className="alerte">⚠ {t("a_verifier")}</span>}
    </>
  );
}
