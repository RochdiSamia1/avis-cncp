# Documentation technique

Ce document explique comment le projet fonctionne. Pour l'installer et le lancer, voir le [README](../README.md).
Pour le contenu des dossiers de données, voir [Data/LISEZMOI.md](../Data/LISEZMOI.md).

## 1. Objectif

La CNCP publie ses avis sous forme d'une liste Excel et de documents PDF, en arabe ou en français. On ne peut ni chercher
dans leur texte ni les filtrer. Le projet en fait une base consultable : recherche, filtres, statistiques et analyse d'un
nouveau document.

## 2. Architecture

```mermaid
flowchart LR
  X[index_avis.xlsx] --> B[Bronze<br/>copie brute + OCR]
  P[PDF des avis] --> B
  B --> S[Silver<br/>nettoyage, thèmes, sens]
  S --> G[Gold<br/>une ligne par avis]
  G --> A[API Flask]
  G --> E[avis_cncp.xlsx]
  A --> R[Interface React]
  U[PDF ou photo ajoutés] --> A
```

| Partie | Outils |
|---|---|
| ETL | Python, pandas, Parquet, PyMuPDF, Tesseract (arabe et français) |
| API | Flask, servie par waitress |
| Graphiques | Plotly : figures calculées en Python, affichées dans le navigateur |
| Interface | React, React Router, Vite ; français, arabe (de droite à gauche) et anglais |
| Déploiement | Docker Compose : `app` (site) et `etl` (mise à jour, à la demande) |

## 3. Du document au résultat

1. **Lecture (bronze).** Le texte du PDF est extrait directement. Si sa police est mal encodée ou s'il est vide, les pages
   sont relues par OCR à 300 points par pouce. Chaque résultat d'OCR est gardé : un PDF déjà lu n'est pas relu.
2. **Normalisation (silver).** Pour comparer les mots, les voyelles arabes sont retirées et les variantes d'une même lettre
   sont unifiées (أ, إ et آ deviennent ا ; ة devient ه ; ى devient ي).
3. **Thèmes.** Les mots-clés de `pipeline/config.py` sont cherchés dans l'objet officiel. Un avis peut avoir plusieurs
   thèmes. Si l'objet est trop vague, la conclusion est utilisée.
4. **Sens.** La partie finale de l'avis est isolée, puis classée par des règles (`pipeline/analyse.py`). L'OCR peut perdre
   « غير » (non), ce qui inverse le sens : le programme compare donc avec le texte natif. En cas de doute, l'avis est
   marqué « À vérifier ».
5. **Rattachement (gold).** Chaque avis est relié à son PDF par son numéro. Les contrôles sont écrits dans `qualite.json`
   et dans la feuille `Contrôles` du classeur Excel.

6. **Vérification humaine.** Sur la page d'un avis, une personne peut confirmer ou corriger le sens. Son choix est gardé
   dans `Data/1_sources/corrections/corrections.json` et remplace partout la lecture automatique. `avis.parquet` garde le
   sens automatique, ce qui permet d'annuler. En comparant les deux, on mesure le taux d'erreur des règles.

## 4. Table finale : `Data/4_gold/avis.parquet`

| Colonne | Contenu |
|---|---|
| `avis_id` | Identifiant utilisé dans les adresses, par exemple `201-2026` |
| `numero`, `date`, `annee`, `objet` | Données de l'Excel officiel |
| `langue` | `ar` ou `fr` |
| `themes` | Liste de codes, définis dans `config.THEMES` |
| `resultat` | `consultatif`, `non_fondee`, `partielle` (choisi à la main), `fondee`, `irrecevable` ou `non_determine` |
| `a_verifier` | Vrai si la lecture est ambiguë ou si le PDF manque |
| `conclusion`, `texte` | Partie finale et texte complet de l'avis |
| `source_texte` | `natif` ou `ocr` |
| `references` | Numéros des lois, décrets et arrêtés du dossier cités dans l'avis |
| `fichier`, `pages` | PDF d'origine et nombre de pages |

## 5. Recherche et avis similaires

- **Recherche.** Tous les mots tapés doivent être présents. Les avis dont l'objet contient ces mots viennent en premier.
  Le passage trouvé est montré dans son écriture d'origine.
- **Avis similaires.** Deux avis sont proches si leurs objets partagent des mots rares. Un thème commun ajoute des points.
- **Analyse d'un document.** Les règles de l'ETL sont appliquées au fichier ajouté. Si son numéro et son objet
  correspondent à un avis de la base, le thème officiel est repris.

## 6. Sécurité

- Le site n'est ouvert que sur l'ordinateur où il tourne (`127.0.0.1`).
- Le conteneur du site tourne sans droits d'administrateur et lit les données sans pouvoir les modifier, sauf le
  dossier des corrections.
- Un fichier ajouté est limité à 20 Mo et 20 pages, son format est vérifié et il n'est pas enregistré.
- Le site n'a pas de comptes ni de mots de passe : toute personne qui l'ouvre peut corriger un sens. Il en faudrait avant de l'ouvrir à un réseau.

## 7. Tests

`python -m unittest tests.test_pipeline tests.test_api` : les tests utilisent de petites données fictives et ne touchent pas
à `Data/`.

## 8. Limites et suites possibles

- Le sens des avis n'a pas été comparé à une lecture humaine. Il faudrait qu'un juriste relise un échantillon pour mesurer
  le taux d'erreur.
- Les dates viennent de l'Excel officiel, qui peut contenir des erreurs. Exemple : l'avis 120/2022 y est daté du 29/06/2022,
  alors que son PDF indique le 29 novembre 2022.
- Les nouveaux avis sont ajoutés à la main dans `Data/1_sources/`, puis l'ETL est relancé.
- Les traductions arabe et anglaise de l'interface doivent être relues.
