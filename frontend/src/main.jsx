import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, RouterProvider } from "react-router-dom";
import "@fontsource/roboto-condensed/400.css";
import "@fontsource/roboto-condensed/700.css";
import "@fontsource/cairo/400.css";
import "@fontsource/cairo/700.css";
import "./style.css";
import "./langue.js";
import Cadre from "./Cadre.jsx";
import Accueil from "./pages/Accueil.jsx";
import Aide from "./pages/Aide.jsx";
import Analyser from "./pages/Analyser.jsx";
import Avis from "./pages/Avis.jsx";
import Introuvable from "./pages/Introuvable.jsx";
import Panne from "./pages/Panne.jsx";
import Recherche from "./pages/Recherche.jsx";
import Textes from "./pages/Textes.jsx";

const routeur = createBrowserRouter([
  {
    element: <Cadre />,
    errorElement: <Panne />,
    children: [
      { path: "/", element: <Accueil /> },
      { path: "/avis", element: <Recherche /> },
      { path: "/avis/:id", element: <Avis /> },
      { path: "/analyser", element: <Analyser /> },
      { path: "/textes", element: <Textes /> },
      { path: "/aide", element: <Aide /> },
      { path: "*", element: <Introuvable /> },
    ],
  },
]);

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <RouterProvider router={routeur} />
  </StrictMode>,
);
