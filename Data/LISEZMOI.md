# Les données du projet

Les dossiers sont numérotés dans l'ordre de traitement. **Pour lire les résultats, ouvrez `4_gold/avis_cncp.xlsx`.**

| Dossier | Contenu | À modifier à la main ? |
|---|---|---|
| `1_sources/` | Fichiers d'origine | Oui, c'est ici qu'on ajoute des avis |
| `2_bronze/` | Copie brute des sources et texte extrait des PDF | Non |
| `3_silver/` | Données nettoyées et classées | Non |
| `4_gold/` | Résultat final | Non |

## 1_sources

- `index_avis.xlsx` : liste officielle des avis (numéro, date, objet). Un seul fichier Excel dans ce dossier.
- `avis_pdf/<année>/Avis_<numéro>_<année>.pdf` : par exemple `avis_pdf/2026/Avis_213_2026.pdf`. Un avis qui porte
  plusieurs numéros les garde tous : `Avis_110-111_2026.pdf`.
- `textes_juridiques/` : lois, décrets et arrêtés.
- `corrections/corrections.json` : sens des avis vérifiés sur le site. **À sauvegarder : ce travail ne peut pas être recalculé.**
- `correspondance_noms.csv` : ancien nom de chaque PDF, nouveau nom et empreinte SHA-256.

## 2_bronze

- `avis_index.parquet` : les lignes de l'Excel, telles quelles.
- `documents.parquet` : un PDF par ligne, avec son texte natif et son texte OCR.
- `ocr/` : résultats d'OCR déjà calculés. Ne pas supprimer : tout serait à relire.

## 3_silver

- `textes/<année>/Avis_….txt` : texte de chaque avis, lisible avec le Bloc-notes.
- `avis.parquet` et `documents.parquet` : tables nettoyées.
- `avis_rejetes.parquet` : lignes de l'Excel inutilisables (numéro, date ou objet manquant).

## 4_gold

- `avis_cncp.xlsx` : quatre feuilles, `Avis`, `Par année`, `Par thème` et `Contrôles`. Le lien de la colonne PDF ouvre
  le document.
- `avis.parquet` : la même table avec le texte intégral, lue par l'application.
- `qualite.json` : chiffres de contrôle.

### Colonnes de la feuille « Avis »

| Colonne | Signification | Origine |
|---|---|---|
| N° avis, Date, Objet | Identité de l'avis | Excel officiel |
| Thèmes | Un ou plusieurs thèmes | Mots-clés de `pipeline/config.py` |
| Sens de l'avis | Fondée, non fondée, irrecevable, consultatif ou non déterminé | Déduit automatiquement |
| À vérifier | « oui » si la lecture est ambiguë ou si le PDF manque | Calculé |
| Conclusion de la Commission | Partie finale de l'avis | PDF (OCR si nécessaire) |
| Textes cités | Lois et décrets du dossier cités dans l'avis | PDF |
| PDF | Fichier d'origine | |
