import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";

/** Les filtres vivent dans l'adresse de la page : on peut la partager et utiliser « Précédent ». */
export function useFiltres() {
  const [params, setParams] = useSearchParams();

  return useMemo(() => {
    const changer = (modifier, { garderPage = false, haut = false } = {}) =>
      setParams((actuels) => {
        const p = new URLSearchParams(actuels);
        modifier(p);
        if (!garderPage) p.delete("page");
        return p;
      }, { preventScrollReset: !haut });

    return {
      requete: params.toString(),
      valeur: (cle) => params.get(cle) || "",
      valeurs: (cle) => params.getAll(cle),
      /** Remplace une ou plusieurs valeurs : poser({ q: "caution", champ: "objet" }) */
      poser: (objet) =>
        changer((p) => Object.entries(objet).forEach(([k, v]) => (v ? p.set(k, v) : p.delete(k)))),
      /** Coche ou décoche une valeur d'un filtre à choix multiple. */
      basculer: (cle, v) =>
        changer((p) => {
          const actuelles = p.getAll(cle);
          p.delete(cle);
          (actuelles.includes(v) ? actuelles.filter((x) => x !== v) : [...actuelles, v]).forEach((x) => p.append(cle, x));
        }),
      allerPage: (n) => changer((p) => p.set("page", n), { garderPage: true, haut: true }),
      effacer: () => changer((p) => [...p.keys()].forEach((k) => p.delete(k))),
    };
  }, [params, setParams]);
}
