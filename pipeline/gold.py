"""GOLD : une ligne par avis, prête à filtrer, + un rapport de qualité. Seule couche lue par l'application."""
import json
from datetime import datetime

import pandas as pd

from . import config as c
from . import corrections
from .classeur import ecrire_classeur
from .silver import themes
from .texte import numeros


def rattacher(avis, docs):
    """{avis_id: index du document}, d'après le numéro ; un PDF ne sert qu'une fois."""
    par_numero = {}
    for d in docs.itertuples():
        for n in d.numeros:
            par_numero.setdefault(n, []).append(d)
    liens, pris = {}, set()
    for a in avis.itertuples():
        for n, an in numeros(a.numero):
            choix = [d for d in par_numero.get(f"{n}/{an}", []) if d.Index not in pris]
            if choix:
                liens[a.avis_id] = choix[0].Index
                pris.add(choix[0].Index)
                break
    return liens


def executer():
    c.GOLD.mkdir(parents=True, exist_ok=True)
    avis = pd.read_parquet(c.SILVER / "avis.parquet")
    docs = pd.read_parquet(c.SILVER / "documents.parquet")
    liens = rattacher(avis, docs)

    avis["_doc"] = avis.avis_id.map(liens).astype("Int64")
    colonnes = ["fichier", "sha256", "pages", "source_texte", "texte", "conclusion", "resultat",
                "a_verifier", "references", "numero_texte"]
    final = avis.merge(docs[colonnes], left_on="_doc", right_index=True, how="left")
    final["resultat"] = final.resultat.fillna("non_determine")
    final["a_verifier"] = final.a_verifier.astype("boolean").fillna(True).astype(bool)
    for col in ("fichier", "source_texte", "texte", "conclusion", "numero_texte"):
        final[col] = final[col].fillna("")
    final["pages"] = final.pages.astype("Int64")
    final["references"] = [list(x) if hasattr(x, "__len__") else [] for x in final.references]
    # Objet trop vague (« شكاية شركة … ») : le thème est cherché dans la conclusion.
    final["themes"] = [themes(cc) if list(th) == [c.THEME_DEFAUT[0]] and cc else list(th)
                       for th, cc in zip(final.themes, final.conclusion)]
    final = final.sort_values("date", ascending=False, kind="stable")

    verifies = corrections.lire()
    relu = corrections.appliquer(final, verifies)

    # Contrôles
    double = final[final.fichier.ne("") & final.sha256.duplicated(keep=False)]
    # Le numéro imprimé n'est comparé que si le texte est fiable : l'OCR se trompe sur les chiffres.
    ecart = final[[bool(n) and src == "natif" and n not in {f"{a}/{b}" for a, b in numeros(num)}
                   for n, src, num in zip(final.numero_texte, final.source_texte, final.numero)]]
    libres = docs[~docs.index.isin(liens.values())]
    qualite = {
        "genere_le": datetime.now().isoformat(timespec="seconds"),
        "avis": len(final),
        "avis_avec_pdf": int(final.fichier.ne("").sum()),
        "texte_natif": int((final.source_texte == "natif").sum()),
        "texte_ocr": int((final.source_texte == "ocr").sum()),
        "a_verifier": int((relu.a_verifier & relu.fichier.ne("")).sum()),
        "verifies": [f"{x['numero']} : {c.RESULTATS[x['automatique']]} → {c.RESULTATS[x['resultat']]}" for x in verifies.values()],
        "sans_pdf": final.loc[final.fichier.eq(""), "numero"].tolist(),
        "pdf_non_rattaches": libres.fichier.tolist(),
        "pdf_identiques": double.groupby("sha256").apply(
            lambda g: [f"{n} → {f}" for n, f in zip(g.numero, g.fichier)]).tolist() if len(double) else [],
        "numeros_differents": [f"{n} : le PDF {f} porte le n° {t}"
                               for n, f, t in zip(ecart.numero, ecart.fichier, ecart.numero_texte)],
    }
    final = final.drop(columns=["_doc", "sha256", "ligne_source", "numero_texte"])
    # Le sens automatique est conservé ici : une correction annulée sur le site le retrouve aussitôt.
    final.to_parquet(c.GOLD / "avis.parquet", index=False)
    (c.GOLD / "qualite.json").write_text(json.dumps(qualite, ensure_ascii=False, indent=2), encoding="utf-8")

    ecrire_classeur(relu, qualite, c.GOLD / "avis_cncp.xlsx")
    print(f"GOLD : {len(final)} avis, {qualite['avis_avec_pdf']} avec PDF, {qualite['a_verifier']} à vérifier")
