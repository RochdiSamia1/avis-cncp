import { useEffect, useState } from "react";
import { langue, t } from "./langue.js";

const chemin = (fichier) => fichier.split("/").map(encodeURIComponent).join("/");
export const lienPdf = (fichier) => "/api/pdf/" + chemin(fichier);
export const lienLoi = (fichier) => "/api/loi/" + chemin(fichier);
/** Demande à l'API ses libellés dans la langue du site. */
export const avecLangue = (url) => `${url}${url.includes("?") ? "&" : "?"}l=${langue}`;

/** Envoie un PDF ou une image à analyser. */
export async function analyserDocument(fichier, signal) {
  const envoi = new FormData();
  envoi.append("fichier", fichier);
  const r = await fetch(avecLangue("/api/analyse"), { method: "POST", body: envoi, signal }).catch(() => {
    throw new Error(t("serveur_muet"));
  });
  const corps = await r.json().catch(() => null);
  if (!r.ok || !corps) throw new Error(corps?.erreur || t("serveur_erreur", { n: r.status }));
  return corps;
}

/** Enregistre le sens vérifié par une personne (null : retour à la lecture automatique). Renvoie l'avis à jour. */
export async function corrigerSens(id, resultat) {
  const url = "/api/avis/" + encodeURIComponent(id);
  const r = await fetch(avecLangue(url + "/sens"), {
    method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ resultat }),
  }).catch(() => {
    throw new Error(t("serveur_muet"));
  });
  const corps = await r.json().catch(() => null);
  if (!r.ok || !corps) throw new Error(corps?.erreur || t("serveur_erreur", { n: r.status }));
  memoire.clear(); // listes, comptes et graphiques ont changé
  memoire.set(url, corps);
  return corps;
}

// Réponses déjà reçues : le bouton « Précédent » réaffiche la page aussitôt, à la même position.
const memoire = new Map();
const TAILLE_MEMOIRE = 60;

/** Charge une adresse de l'API. Garde les anciennes données à l'écran pendant un rechargement. */
export function useApi(url) {
  const [etat, setEtat] = useState({ url: null, donnees: null, erreur: "" });

  useEffect(() => {
    if (memoire.has(url)) {
      setEtat({ url, donnees: memoire.get(url), erreur: "" });
      return undefined;
    }
    const annulation = new AbortController();
    fetch(avecLangue(url), { signal: annulation.signal })
      .then(async (r) => {
        const corps = await r.json().catch(() => null);
        if (!r.ok || !corps) throw new Error(corps?.erreur || t("serveur_erreur", { n: r.status }));
        memoire.set(url, corps);
        if (memoire.size > TAILLE_MEMOIRE) memoire.delete(memoire.keys().next().value);
        setEtat({ url, donnees: corps, erreur: "" });
      })
      .catch((e) => {
        if (e.name === "AbortError") return; // une demande plus récente est partie
        const erreur = e instanceof TypeError ? t("serveur_muet") : e.message;
        setEtat({ url, donnees: null, erreur });
      });
    return () => annulation.abort();
  }, [url]);

  const pret = etat.url === url;
  const donnees = pret ? etat.donnees : (memoire.get(url) ?? etat.donnees);
  return { donnees, erreur: pret ? etat.erreur : "", chargement: !pret && !memoire.has(url) };
}
