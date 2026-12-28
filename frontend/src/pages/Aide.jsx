import Page from "../components/Page.jsx";
import { t } from "../langue.js";
import { SENS } from "../sens.js";
import { useTitre } from "../useTitre.js";

export default function Aide() {
  useTitre(t("aide"));
  return (
    <Page titre={t("aide")} intro={t("intro_aide")}>
      <section className="panneau aide">
        <h2>{t("aide_recherche")}</h2>
        <Points textes={t("aide_recherche_points")} />
      </section>
      <section className="panneau aide">
        <h2>{t("aide_sens")}</h2>
        <dl className="fiche">
          {SENS.map((s) => (
            <div key={s.code}>
              <dt className="etiquette"><i className="pastille" style={{ background: s.couleur }} />{s.nom}</dt>
              <dd>{t("def_" + s.code)}</dd>
            </div>
          ))}
        </dl>
      </section>
      <section className="panneau aide">
        <h2>{t("aide_limites")}</h2>
        <Points textes={t("aide_limites_points")} />
      </section>
    </Page>
  );
}

const Points = ({ textes }) => <ul>{textes.map((x) => <li key={x}>{x}</li>)}</ul>;
