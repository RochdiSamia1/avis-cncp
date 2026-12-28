import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { langue, nombre, t } from "../langue.js";

/** Graphique préparé en Python par backend/graphiques.py. Un clic ouvre les avis concernés. */
export default function Graphique({ graphique: g }) {
  const [tableau, setTableau] = useState(false);
  return (
    <section className="panneau">
      <div className="titre-panneau">
        <h2>{g.titre}</h2>
        <button type="button" className="lien" aria-pressed={tableau} onClick={() => setTableau(!tableau)}>
          {t(tableau ? "voir_graphique" : "voir_chiffres")}
        </button>
      </div>
      {!tableau && g.legende.length > 0 && (
        <ul className="legende">
          {g.legende.map((l) => <li key={l.nom}><i className="pastille" style={{ background: l.couleur }} />{l.nom}</li>)}
        </ul>
      )}
      {tableau ? <Tableau g={g} /> : <Dessin g={g} />}
      <p className="note">{g.note}</p>
    </section>
  );
}

function Dessin({ g }) {
  const zone = useRef(null);
  const aller = useNavigate();
  const [erreur, setErreur] = useState(false);

  useEffect(() => {
    const element = zone.current;
    let actif = true;
    let plotly;
    // Plotly est lourd : il n'est chargé que sur cette page. La police doit être prête, car Plotly mesure les textes.
    Promise.all([import("plotly.js-cartesian-dist-min"), document.fonts.load(langue === "ar" ? "12px Cairo" : '12px "Roboto Condensed"', langue === "ar" ? "رأي" : "avis")])
      .then(async ([module]) => {
        if (!actif) return;
        plotly = module.default;
        const { data, layout } = structuredClone(g.figure); // Plotly modifie les objets reçus
        await plotly.newPlot(element, data, layout, { displayModeBar: false, responsive: true });
        if (!actif) return;
        element.on("plotly_click", ({ points }) => aller("/avis?" + [points[0].customdata].flat()[0]));
      })
      .catch(() => actif && setErreur(true));
    return () => {
      actif = false;
      plotly?.purge(element);
    };
  }, [g, aller]);

  if (erreur) return <p className="message">{t("graphique_erreur")}</p>;
  return <div ref={zone} className="graphe" dir="ltr" style={{ minHeight: g.figure.layout.height }} role="img" aria-label={t("graphique_aria", { titre: g.titre })} />;
}

function Tableau({ g }) {
  return (
    <div className="defile">
      <table>
        <thead><tr><th />{g.colonnes.map((x) => <th key={x}>{x}</th>)}</tr></thead>
        <tbody>
          {g.lignes.map((l) => (
            <tr key={l.requete}>
              <th><Link to={`/avis?${l.requete}`}>{l.nom}</Link></th>
              {l.valeurs.map((v, i) => <td key={g.colonnes[i]}>{nombre(v)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
