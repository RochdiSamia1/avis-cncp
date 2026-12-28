import { Link } from "react-router-dom";
import { lienLoi, useApi } from "../api.js";
import { useOptions } from "../Cadre.jsx";
import Page from "../components/Page.jsx";
import { nAvis, t } from "../langue.js";
import { useTitre } from "../useTitre.js";

export default function Textes() {
  useTitre(t("textes_juridiques"));
  const { textes, fichiers_textes } = useOptions();
  const { donnees: stats, erreur } = useApi("/api/statistiques");
  if (erreur) return <p className="message" role="alert">{erreur}</p>;
  if (!stats) return null;

  const lignes = Object.entries(textes)
    .map(([numero, nom]) => ({ numero, nom, n: stats.texte[numero] || 0, fichier: fichiers_textes[numero] }))
    .sort((a, b) => b.n - a.n || a.nom.localeCompare(b.nom, "fr"));
  return (
    <Page titre={t("textes_juridiques")} intro={t("intro_textes")}>
      <section className="defile">
        <table className="textes">
          <thead><tr><th>{t("col_texte")}</th><th>{t("langue")}</th><th>{t("col_citations")}</th><th>{t("col_document")}</th></tr></thead>
          <tbody>
            {lignes.map((l) => (
              <tr key={l.numero}>
                <th>{l.nom}</th>
                <td>{/_ar\.pdf$/i.test(l.fichier) ? t("arabe") : t("francais")}</td>
                <td>{l.n ? <Link to={`/avis?texte=${l.numero}`}>{nAvis(l.n)}</Link> : t("aucun")}</td>
                <td><a href={lienLoi(l.fichier)} target="_blank" rel="noreferrer">{t("ouvrir_pdf")}</a></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </Page>
  );
}
