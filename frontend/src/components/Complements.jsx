import { lienLoi } from "../api.js";
import { useOptions } from "../Cadre.jsx";
import ListeAvis from "./ListeAvis.jsx";
import { t } from "../langue.js";

/** Textes cités, texte intégral et avis similaires : communs à un avis et à un document analysé. */
export default function Complements({ avis: a }) {
  const { textes } = useOptions();
  return (
    <>
      {a.references.length > 0 && (
        <section>
          <h2>{t("textes_cites")}</h2>
          <ul>
            {a.references.map((r) => (
              <li key={r.numero}><a href={lienLoi(r.fichier)} target="_blank" rel="noreferrer">{textes[r.numero]}</a></li>
            ))}
          </ul>
        </section>
      )}
      {a.texte && (
        <details>
          <summary>{t("texte_integral")}</summary>
          <div className="texte" dir="auto">{a.texte}</div>
        </details>
      )}
      {a.similaires.length > 0 && (
        <section>
          <h2>{t("avis_similaires")}</h2>
          <ListeAvis avis={a.similaires} />
        </section>
      )}
    </>
  );
}
