import { useOptions } from "../Cadre.jsx";
import { langue } from "../langue.js";

/** Nom d'un thème, suivi de son nom arabe quand le site n'est pas en arabe. */
export default function NomTheme({ code }) {
  const { themes, themes_ar } = useOptions();
  return <>{themes[code]}{langue !== "ar" && <> <bdi lang="ar">{themes_ar[code]}</bdi></>}</>;
}
