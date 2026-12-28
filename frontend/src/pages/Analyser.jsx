import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { analyserDocument, lienLoi } from "../api.js";
import { useOptions } from "../Cadre.jsx";
import Complements from "../components/Complements.jsx";
import Conclusion from "../components/Conclusion.jsx";
import EtiquetteSens from "../components/EtiquetteSens.jsx";
import NomTheme from "../components/NomTheme.jsx";
import Page from "../components/Page.jsx";
import { t } from "../langue.js";
import { useTitre } from "../useTitre.js";

const TAILLE_MAX = 20 * 1024 * 1024;

export default function Analyser() {
  useTitre(t("analyser"));
  const [fichier, setFichier] = useState(null);
  const [apercu, setApercu] = useState("");
  const [resultat, setResultat] = useState(null);
  const [erreur, setErreur] = useState("");
  const [enCours, setEnCours] = useState(false);
  const [survol, setSurvol] = useState(false);
  const demande = useRef(null);

  // L'aperçu lit le fichier sur l'ordinateur ; son adresse temporaire est libérée au changement de fichier.
  useEffect(() => {
    if (!fichier) return undefined;
    const adresse = URL.createObjectURL(fichier);
    setApercu(adresse);
    return () => URL.revokeObjectURL(adresse);
  }, [fichier]);
  useEffect(() => () => demande.current?.abort(), []);

  const choisir = async (f) => {
    if (!f) return;
    demande.current?.abort();
    const annulation = new AbortController();
    demande.current = annulation;
    setFichier(f);
    setResultat(null);
    setErreur("");
    if (f.size > TAILLE_MAX) {
      setEnCours(false);
      setErreur(t("trop_lourd"));
      return;
    }
    setEnCours(true);
    try {
      const r = await analyserDocument(f, annulation.signal);
      if (annulation.signal.aborted) return;
      setResultat(r);
    } catch (e) {
      if (annulation.signal.aborted) return; // un autre fichier a été choisi
      setErreur(e.message);
    }
    setEnCours(false);
  };

  const deposer = (e) => {
    e.preventDefault();
    setSurvol(false);
    choisir(e.dataTransfer.files[0]);
  };

  return (
    <Page titre={t("analyser")} intro={t("intro_analyse")}>
      <div className="analyse">
        <section
          className={survol ? "panneau survol" : "panneau"}
          onDragOver={(e) => { e.preventDefault(); setSurvol(true); }}
          onDragLeave={() => setSurvol(false)}
          onDrop={deposer}
        >
          <input
            id="fichier"
            type="file"
            className="invisible"
            aria-label={t("choisir_fichier")}
            accept="application/pdf,image/png,image/jpeg,image/webp,image/tiff,image/bmp"
            onChange={(e) => { choisir(e.target.files[0]); e.target.value = ""; }}
          />
          <div className="titre-panneau">
            <h2>{fichier ? <bdi>{fichier.name}</bdi> : t("col_document")}</h2>
            {fichier && !erreur && <label htmlFor="fichier" className="bouton">{t("autre_fichier")}</label>}
          </div>
          {fichier && !erreur ? <Apercu key={apercu} fichier={fichier} adresse={apercu} /> : (
            <label htmlFor="fichier" className="depot">
              <svg viewBox="0 0 24 24" width="44" height="44" aria-hidden="true">
                <path fill="none" stroke="currentColor" strokeWidth="1.3" d="M14 2.5H5.5v19h13V7zM14 2.5V7h4.5M12 18v-7m-3 3 3-3 3 3" />
              </svg>
              <strong>{t("deposer_ici")}</strong>
              <span>{t("ou")}</span>
              <span className="bouton">{t("choisir_fichier")}</span>
              <span className="note">{t("limites_fichier")}</span>
            </label>
          )}
        </section>

        <section className="panneau" aria-live="polite" aria-busy={enCours}>
          <h2>{t("resultat")}</h2>
          {enCours && <p className="message"><i className="attente" />{t("lecture_en_cours")}</p>}
          {erreur && <p className="message alerte" role="alert">{erreur}</p>}
          {resultat && <Resultat r={resultat} />}
          {!fichier && (
            <div className="promesse">
              <p>{t("resultat_vide")}</p>
              <ul>{["theme", "sens_avis", "textes_cites", "avis_similaires"].map((x) => <li key={x}>{t(x)}</li>)}</ul>
            </div>
          )}
        </section>
      </div>

      {/* Les textes cités sont déjà dans la fiche. */}
      {resultat && <div className="suite"><Complements avis={{ ...resultat, references: [] }} /></div>}
    </Page>
  );
}

/** Fiche du document : une ligne par information trouvée. */
function Resultat({ r }) {
  const { textes } = useOptions();
  return (
    <>
      {r.avis_connu && (
        <p className="connu">{t("deja_base")} <Link to={`/avis/${r.avis_connu.id}`}>{t("avis_numero", { n: r.avis_connu.numero })}</Link></p>
      )}
      <dl className="fiche">
        <div>
          <dt>{t("theme_trouve", { n: r.themes.length })}</dt>
          <dd>
            <ul className="themes-trouves">
              {r.themes.map((x) => (
                <li key={x}>
                  <strong><NomTheme code={x} /></strong>
                  {r.mots[x]?.length > 0 && <span className="note">{t("mots_reperes")} <bdi>{r.mots[x].join(" · ")}</bdi></span>}
                  <Link to={`/avis?theme=${x}`}>{t("voir_theme")}</Link>
                </li>
              ))}
            </ul>
            <p className={r.origine_themes === "texte" ? "alerte" : "note"}>{t("origine_" + r.origine_themes)}</p>
          </dd>
        </div>
        {r.conclusion && <div><dt>{t("sens_avis")}</dt><dd className="meta"><EtiquetteSens avis={{ ...r, pdf: true }} /></dd></div>}
        {r.objet && <div><dt>{t("objet_lu")}</dt><dd dir="auto">{r.objet}</dd></div>}
        {r.references.length > 0 && (
          <div>
            <dt>{t("textes_cites")}</dt>
            <dd className="meta">
              {r.references.map((x) => <a key={x.numero} href={lienLoi(x.fichier)} target="_blank" rel="noreferrer">{textes[x.numero]}</a>)}
            </dd>
          </div>
        )}
      </dl>
      {r.conclusion ? <Conclusion avis={r} /> : r.source_texte === "ocr" && <p className="note">{t("note_ocr")}</p>}
    </>
  );
}

function Apercu({ fichier, adresse }) {
  const [illisible, setIllisible] = useState(false); // TIFF : la plupart des navigateurs ne l'affichent pas
  if (fichier.type === "application/pdf") return <iframe src={adresse + "#view=FitH"} title={t("document_ajoute")} />;
  if (illisible) return <p className="note">{t("apercu_impossible")}</p>;
  return <img src={adresse} alt={t("document_ajoute")} onError={() => setIllisible(true)} />;
}
