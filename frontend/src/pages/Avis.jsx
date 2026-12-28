import { useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { lienPdf, useApi } from "../api.js";
import Complements from "../components/Complements.jsx";
import Conclusion from "../components/Conclusion.jsx";
import EtiquetteSens from "../components/EtiquetteSens.jsx";
import NomTheme from "../components/NomTheme.jsx";
import OutilsAvis from "../components/OutilsAvis.jsx";
import Page from "../components/Page.jsx";
import VerifierSens from "../components/VerifierSens.jsx";
import { t } from "../langue.js";
import { useTitre } from "../useTitre.js";

export default function Avis() {
  const { id } = useParams();
  const [corrige, setCorrige] = useState(null); // réponse reçue après une vérification du sens
  const { donnees, erreur } = useApi("/api/avis/" + encodeURIComponent(id));
  const a = corrige?.id === donnees?.id && corrige ? corrige : donnees;
  const aller = useNavigate();
  const lieu = useLocation();
  const venuDuSite = lieu.key !== "default" && !lieu.state?.direct; // faux si la page a été ouverte directement
  useTitre(a ? t("avis_numero", { n: a.numero }) : "");

  if (erreur) return <Page titre={t("avis_introuvable")}><p className="message" role="alert">{erreur} <Link to="/avis">{t("rechercher_avis")}</Link></p></Page>;
  if (!a) return null;
  const retour = venuDuSite
    ? <button type="button" className="lien" onClick={() => aller(-1)}>{t("retour")}</button>
    : <Link to="/avis">{t("retour_avis")}</Link>;
  return (
    <Page titre={t("avis_numero", { n: a.numero })} intro={t("rendu_le", { date: a.date })} bande={retour} chemin={[["/avis", t("rechercher_avis")]]}>
      <header className="entete-avis">
        <h2 dir="auto">{a.objet}</h2>
        <p className="meta"><EtiquetteSens avis={a} /></p>
        <ul className="themes">
          {a.themes.map((x) => <li key={x}><Link to={`/avis?theme=${x}`}><NomTheme code={x} /></Link></li>)}
        </ul>
        <OutilsAvis key={a.id} avis={a} direct={!venuDuSite} />
      </header>

      <div className={a.pdf ? "lecture" : undefined}>
        <div>
          {a.pdf ? <><Conclusion avis={a} /><VerifierSens key={a.id} avis={a} direct={!venuDuSite} changer={setCorrige} /></> : <p className="message">{t("sans_document")}</p>}
          <Complements avis={a} />
        </div>

        {a.pdf && (
          <section className="document" aria-label={t("document_original")}>
            <div className="titre-panneau">
              <h2>{t("document_original")}</h2>
              <a href={lienPdf(a.pdf)} target="_blank" rel="noreferrer">{t("plein_ecran", { n: a.pages })}</a>
            </div>
            <iframe key={a.pdf} src={lienPdf(a.pdf) + "#view=FitH"} title={t("document_original")} />
          </section>
        )}
      </div>
    </Page>
  );
}
