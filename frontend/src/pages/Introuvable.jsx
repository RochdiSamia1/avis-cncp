import { Link } from "react-router-dom";
import Page from "../components/Page.jsx";
import { t } from "../langue.js";
import { useTitre } from "../useTitre.js";

export default function Introuvable() {
  useTitre(t("introuvable"));
  return (
    <Page titre={t("introuvable")}>
      <p className="message">{t("introuvable_texte")} <Link to="/">{t("introuvable_lien")}</Link></p>
    </Page>
  );
}
