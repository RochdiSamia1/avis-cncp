# Avis de la CNCP : ETL médaillon, API Python et interface React

Le projet transforme l'index Excel et les PDF des avis de la Commission nationale de la commande publique en une
base propre, consultable et filtrable dans un navigateur.

```
Excel + PDF  ->  ETL (bronze -> silver -> gold)  ->  API Flask  ->  interface React
```

Fonctionnement détaillé : [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md).

## Lancer avec Docker

Il faut [Docker Desktop](https://www.docker.com/products/docker-desktop/), démarré.

| Action | Commande |
|---|---|
| Démarrer l'application | `docker compose up --build -d`, puis http://localhost:8080 |
| Arrêter | `docker compose down` |
| Mettre à jour les données | `docker compose run --build --rm etl` |
| Voir les messages | `docker compose logs -f app` |

Les PDF des avis ne sont pas dans le dépôt Git, car ils sont trop lourds. Après un clonage, copiez-les dans
`Data/1_sources/avis_pdf/<année>/`, puis lancez la mise à jour des données.

Les données restent dans `Data/`, sur l'ordinateur :
elles ne sont pas copiées dans les images.

## Lancer sans Docker

| Action | Commande |
|---|---|
| Installer les bibliothèques (une fois) | `python -m pip install -r requirements.txt` |
| Démarrer l'application | `python -m backend.app` |
| Mettre à jour les données | `python -m pipeline` |
| Lancer les tests | `python -m unittest tests.test_pipeline tests.test_api` |

Si plusieurs versions de Python sont installées, utilisez celle où les bibliothèques ont été installées (3.14 ici).
L'ETL et l'analyse de documents demandent [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) avec les langues `ara` et `fra`.
Sans Docker, l'adresse est http://127.0.0.1:5000.

## Modifier l'interface React

Il faut [Node.js](https://nodejs.org) 22.12 ou plus récent, et l'API lancée (`python -m backend.app`).

```
cd frontend
npm install
npm run dev      # http://localhost:5173, mise à jour immédiate à chaque modification
npm run build    # produit frontend/dist, utilisé par le mode sans Docker
```

## Organisation

```
Data/                      Données, expliquées dans Data/LISEZMOI.md
  1_sources/  2_bronze/  3_silver/  4_gold/
pipeline/                  ETL
  config.py                Chemins, thèmes et mots-clés : le fichier à adapter
  bronze.py  silver.py  gold.py
  analyse.py               Extraction de la conclusion et sens de l'avis
  classeur.py              Classeur Excel final
  corrections.py           Sens vérifiés par une personne sur le site
  document.py              Analyse d'un PDF ou d'une image ajoutés sur le site
  texte.py                 Normalisation arabe / français
backend/app.py             API Flask
backend/traductions.py     Libellés de l'API en français, arabe et anglais
backend/graphiques.py      Graphiques du tableau de bord (pandas et Plotly)
frontend/src/              Interface React
  main.jsx                 Adresses des pages
  Cadre.jsx                Bandeau et navigation, communs à toutes les pages
  pages/                   Accueil, Recherche, Avis, Analyser, Textes, Aide
  components/              Graphiques, filtres, liste d'avis…
  useFiltres.js            Filtres, conservés dans l'adresse de la page
  api.js                   Appels à l'API
  langue.js  textes.js     Choix de la langue et textes en français, arabe et anglais
docs/                      Documentation technique
tests/
Dockerfile                 Images « app » et « etl »
docker-compose.yml
```

## Architecture médaillon

| Couche | Rôle |
|---|---|
| **Bronze** | Copie fidèle des sources, avec empreinte et date d'ingestion |
| **Silver** | Types, dates, doublons, thèmes, conclusion, sens de l'avis, textes cités |
| **Gold** | Une ligne par avis, reliée à son PDF ; seule couche lue par l'application |

Après un changement de mots-clés, `python -m pipeline silver gold` suffit.

## API

| Adresse | Réponse |
|---|---|
| `/api/avis?q=&annee=&theme=&resultat=&langue=&texte=&verifier=1&tri=&page=` | Liste filtrée et comptes par filtre |
| `/api/avis/<id>` | Détail d'un avis |
| `PUT /api/avis/<id>/sens` (JSON `{"resultat": "fondee"}`) | Confirme ou corrige le sens ; `null` annule |
| `/api/statistiques` | Nombre d'avis par sens, année, thème et texte juridique |
| `POST /api/analyse` (champ `fichier`) | Thèmes, objet, sens et avis similaires d'un PDF ou d'une image |
| `/api/graphiques` | Figures Plotly du tableau de bord et leurs chiffres |
| `/api/options` | Libellés des filtres et nombre d'avis |
| `/api/export.xlsx`, `/api/export.csv` | Export, avec les mêmes filtres |
| `/api/pdf/<fichier>`, `/api/loi/<fichier>` | Documents |

Toutes les adresses acceptent `l=fr`, `l=ar` ou `l=en` pour la langue des libellés.

## Points à connaître

- **OCR seulement si nécessaire.** Dans beaucoup de PDF arabes, la police est mal encodée (« امؼمومية » au lieu de
  « العمومية ») : le texte est alors relu par OCR.
- **Le sens de l'avis est déduit par des règles, pas par un juriste.** L'OCR perd parfois « غير » (non), ce qui
  inverse le sens. Le pipeline compare l'OCR au texte natif et marque les cas ambigus « À vérifier ». Le PDF
  original reste la référence. Le sens se confirme ou se corrige sur la page de l'avis ; l'ETL garde ces vérifications.
- **Analyse d'un document ajouté.** Le thème vient de l'objet imprimé en tête, sinon de la conclusion. Une image doit donc
  montrer la première page. Le fichier n'est pas enregistré et n'entre pas dans la base : pour cela, ajoutez-le à
  `Data/1_sources/` et relancez l'ETL.
- **Les chiffres lus par OCR** peuvent être faux dans le texte intégral. Le numéro, la date et l'objet viennent de
  l'Excel.
- L'application n'est accessible que depuis cet ordinateur et n'a pas de connexion par mot de passe.
