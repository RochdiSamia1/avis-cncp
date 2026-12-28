import { useState } from "react";
import { Link } from "react-router-dom";
import { corrigerSens } from "../api.js";
import { nombre, regional, t } from "../langue.js";
import { SENS, sensDe } from "../sens.js";

/** Confirmer ou corriger le sens d'un avis. Ouvert d'office si l'avis est à vérifier ou déjà vérifié. */
export default function VerifierSens({ avis: a, direct, changer }) {
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState("");
  const [ouvert, setOuvert] = useState(a.a_verifier || Boolean(a.verifie_le));
  const envoyer = async (resultat) => {
    setEnvoi(true);
    setErreur("");
    try {
      changer(await corrigerSens(a.id, resultat));
      setOuvert(true);
    } catch (e) {
      setErreur(e.message);
    }
    setEnvoi(false);
  };
  const { prochain, restants } = a.a_relire;
  return (
    <details className="verifier" open={ouvert} onToggle={(e) => setOuvert(e.currentTarget.open)}>
      <summary>{t("verifier_sens")}</summary>
      <div role="status">
        {a.verifie_le && (
          <p>
            <strong>{t("verifie_le", { date: new Date(a.verifie_le + "T12:00").toLocaleDateString(regional) })}</strong>{" "}
            {t("lecture_auto", { sens: sensDe(a.resultat_auto).nom })}{" "}
            <button type="button" className="lien" disabled={envoi} onClick={() => envoyer(null)}>{t("annuler_verification")}</button>
          </p>
        )}
      </div>
      {!a.verifie_le && <p>{t("verifier_consigne")}</p>}
      <div className="choix-sens" role="group" aria-label={t("sens_avis")}>
        {SENS.map((s) => (
          <button key={s.code} type="button" disabled={envoi} aria-pressed={Boolean(a.verifie_le) && s.code === a.resultat} onClick={() => envoyer(s.code)}>
            <i className="pastille" style={{ background: s.couleur }} />{s.nom}
          </button>
        ))}
      </div>
      {erreur && <p className="alerte" role="alert">{erreur}</p>}
      {prochain && <p><Link to={`/avis/${prochain.id}`} replace state={{ direct }}>{t("prochain_a_verifier", { n: nombre(restants) })}</Link></p>}
    </details>
  );
}
