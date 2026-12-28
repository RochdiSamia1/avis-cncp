"""SILVER : données nettoyées, typées, dédoublonnées. Une table d'avis et une table de documents."""
import re
import shutil

import pandas as pd

from . import config as c
from .analyse import classer, partie_avis
from .texte import langue, nettoyer, normaliser, numeros, numeros_fichier, reparer_lam_alef


def _dates(s):
    """Accepte « 27/10/2026 » (texte) et « 2026-10-27 00:00:00 » (cellule date)."""
    iso = s.str.match(r"\d{4}-")
    return pd.to_datetime(s.where(iso), errors="coerce").fillna(
        pd.to_datetime(s.where(~iso), format="%d/%m/%Y", errors="coerce"))


def themes(objet):
    o = normaliser(objet)
    return [k for k, (_, _, motif) in c.THEMES.items() if re.search(motif, o)] or [c.THEME_DEFAUT[0]]


def nettoyer_avis(brut):
    """Renvoie (avis, rejets)."""
    entete = brut.index[brut.col_a.str.strip().str.startswith("N°")]
    if len(entete) == 0:
        raise SystemExit("En-tête « N° de l'avis » introuvable dans l'Excel.")
    df = brut.iloc[entete[0] + 1:, :4].copy()
    df.columns = ["numero", "date", "objet", "ligne_source"]
    df["numero"] = df.numero.str.replace(r"\s", "", regex=True)
    df["objet"] = df.objet.map(nettoyer).str.replace(r"\s+", " ", regex=True)
    df["date"] = _dates(df.date.str.strip())

    valide = df.date.notna() & (df.objet != "") & df.numero.map(lambda n: bool(numeros(n)))
    rejets = df[~valide].copy()
    df = df[valide].drop_duplicates(["numero", "date", "objet"]).reset_index(drop=True)
    df["annee"] = df.date.dt.year
    df["langue"] = df.objet.map(langue)
    df["themes"] = df.objet.map(themes)
    # Identifiant stable pour les liens ; un numéro utilisé deux fois reçoit un suffixe.
    base = df.numero.str.replace(r"[^0-9]+", "-", regex=True)
    rep = base.groupby(base).cumcount()
    df["avis_id"] = [b if r == 0 else f"{b}-bis{r if r > 1 else ''}" for b, r in zip(base, rep)]
    return df, rejets


def textes_juridiques():
    """{'2.22.431': 'Decret_2-22-431_Fr.pdf', …} d'après les noms de fichiers."""
    out = {}
    for p in sorted(c.PDF_LOIS.glob("*.pdf")):
        m = re.match(r"[^_]+_([\d.\-]+)_", p.name)
        if m:
            out.setdefault(re.sub(r"\D", ".", m[1]), p.name)
    return out


def references(texte, connus):
    """Textes de loi cités, limités à ceux du dossier (écarte les chiffres mal lus par l'OCR)."""
    t = re.sub(r"(?<=\d)\s*[.\-‑–]\s*(?=\d)", ".", texte)
    return [n for n in connus if re.search(rf"(?<![\d.]){re.escape(n)}(?![\d]|\.\d)", t)]


def numero_dans_texte(texte):
    """Numéro imprimé en tête du document, pour contrôler le nom du fichier."""
    m = re.search(r"(?:avis\s+n\s?[°º]|رأي\s+رقم)\s*(\d{1,3})\s*/\s*(20\d\d)", texte[:500], re.I)
    return f"{int(m[1])}/{m[2]}" if m else ""


def interpreter(texte_natif, qualite_native, texte_ocr, connus):
    """Texte propre, conclusion, sens et textes cités d'un document. Sert à l'ETL et aux documents ajoutés sur le site."""
    fiable = qualite_native == "fiable"
    texte = nettoyer(texte_natif if fiable else texte_ocr)
    lg = langue(texte) if texte else ""
    if fiable and lg == "ar":
        texte = reparer_lam_alef(texte)
    avis = partie_avis(texte, lg) if texte else ""
    resultat, a_verifier = classer(avis, lg, texte_natif if qualite_native == "corrompu" else "")
    return {"source_texte": "natif" if fiable else "ocr" if texte else "aucun",
            "texte": texte, "langue_document": lg, "conclusion": avis,
            "resultat": resultat, "a_verifier": a_verifier, "references": references(texte, connus)}


def nettoyer_documents(brut, connus):
    lignes = []
    for d in brut.itertuples():
        lu = interpreter(d.texte_natif, d.qualite_native, d.texte_ocr, connus)
        lignes.append({
            "fichier": d.fichier, "sha256": d.sha256, "pages": d.pages,
            "numeros": [f"{n}/{a}" for n, a in numeros_fichier(d.fichier)],
            **lu, "numero_texte": numero_dans_texte(lu["texte"])})
    return pd.DataFrame(lignes)


def ecrire_textes(docs):
    """Une copie lisible (.txt) de chaque avis, rangée par année comme les PDF."""
    shutil.rmtree(c.SILVER / "textes", ignore_errors=True)
    for d in docs[docs.texte != ""].itertuples():
        chemin = (c.SILVER / "textes" / d.fichier).with_suffix(".txt")
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(d.texte, encoding="utf-8-sig")


def executer():
    c.SILVER.mkdir(parents=True, exist_ok=True)
    avis, rejets = nettoyer_avis(pd.read_parquet(c.BRONZE / "avis_index.parquet"))
    docs = nettoyer_documents(pd.read_parquet(c.BRONZE / "documents.parquet"), textes_juridiques())
    avis.to_parquet(c.SILVER / "avis.parquet", index=False)
    rejets.to_parquet(c.SILVER / "avis_rejetes.parquet", index=False)
    docs.to_parquet(c.SILVER / "documents.parquet", index=False)
    ecrire_textes(docs)
    print(f"SILVER : {len(avis)} avis ({len(rejets)} lignes rejetées), {len(docs)} documents")
