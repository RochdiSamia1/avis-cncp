"""BRONZE : copie fidèle des sources (Excel + texte des PDF), sans aucune correction."""
import hashlib
import os
import shutil
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import config as c
from .texte import est_francais, langue, qualite


def trouver_excel():
    trouves = [x for x in c.SOURCES.glob("*.xlsx") if not x.name.startswith("~$")]
    if len(trouves) != 1:
        raise SystemExit(f"{len(trouves)} fichier(s) .xlsx dans {c.SOURCES} : il en faut exactement un.")
    return trouves[0]


def lire_natif(chemin):
    """Texte déjà présent dans le PDF (rapide, sans OCR)."""
    import pymupdf
    ligne = {"fichier": chemin.relative_to(c.PDF_AVIS).as_posix(), "sha256": "", "pages": 0, "texte_natif": "", "erreur": ""}
    try:
        ligne["sha256"] = hashlib.sha256(chemin.read_bytes()).hexdigest()
        with pymupdf.open(chemin) as doc:
            ligne["pages"] = len(doc)
            ligne["texte_natif"] = "\n".join(p.get_text() for p in doc)
    except Exception as e:  # un PDF illisible n'arrête pas les autres
        ligne["erreur"] = str(e)
    return ligne


def fichier_cache(sha):
    return c.CACHE_OCR / f"{sha[:16]}.txt"


def images_pdf(doc):
    """Une image par page, à OCR_DPI. Une page géante est réduite pour ne pas saturer la mémoire."""
    from PIL import Image
    for page in doc:
        surface = page.rect.width * page.rect.height / 72 ** 2  # en pouces carrés
        px = page.get_pixmap(dpi=min(c.OCR_DPI, int((c.OCR_PIXELS_MAX / max(surface, 1)) ** 0.5)), alpha=False)
        yield Image.frombytes("RGB", (px.width, px.height), px.samples)


def ocr_images(images, fils=1):
    """Texte des images, en arabe, puis en français si le document n'est pas en arabe."""
    import pytesseract
    if not shutil.which("tesseract") and c.TESSERACT_WINDOWS.exists():
        pytesseract.pytesseract.tesseract_cmd = str(c.TESSERACT_WINDOWS)
    os.environ["OMP_THREAD_LIMIT"] = "1"  # le parallélisme se fait par PDF ou par page
    with ThreadPoolExecutor(fils) as ex:
        def lire(lang):
            return "\n".join(ex.map(lambda i: pytesseract.image_to_string(i, lang=lang, timeout=120), images))
        texte = lire("ara")
        if qualite(texte, c.SEUIL_TEXTE_FIABLE) != "fiable" or langue(texte) == "fr":
            francais = lire("fra")
            if est_francais(francais) or len(texte.strip()) < 20:
                texte = francais
    return texte


def lire_ocr(chemin, sha):
    """OCR d'un PDF ; le résultat est gardé dans bronze/ocr et n'est jamais recalculé."""
    import pymupdf
    with pymupdf.open(chemin) as doc:
        texte = ocr_images(list(images_pdf(doc)))
    cache = fichier_cache(sha)
    tmp = cache.with_suffix(".tmp")
    tmp.write_text(texte, encoding="utf-8")
    tmp.replace(cache)  # écriture atomique : jamais de cache à moitié écrit


def executer(ocr=True):
    c.CACHE_OCR.mkdir(parents=True, exist_ok=True)
    maintenant = datetime.now().isoformat(timespec="seconds")

    excel = trouver_excel()
    brut = pd.read_excel(excel, header=None, dtype=str).fillna("").iloc[:, :3]
    brut.columns = ["col_a", "col_b", "col_c"]
    brut["ligne_source"] = range(1, len(brut) + 1)
    brut["fichier_source"], brut["ingere_le"] = excel.name, maintenant
    brut.to_parquet(c.BRONZE / "avis_index.parquet", index=False)

    chemins = sorted(c.PDF_AVIS.rglob("*.pdf"))
    with ProcessPoolExecutor(c.OCR_PROCESSUS) as ex:
        docs = pd.DataFrame(ex.map(lire_natif, chemins, chunksize=20))
    docs["qualite_native"] = [qualite(t, c.SEUIL_TEXTE_FIABLE) for t in docs.texte_natif]

    a_lire = docs[(docs.qualite_native != "fiable") & (docs.erreur == "")].drop_duplicates("sha256")
    a_lire = a_lire[[not fichier_cache(s).exists() for s in a_lire.sha256]]
    if ocr and len(a_lire):
        print(f"  OCR de {len(a_lire)} PDF…", flush=True)
        with ProcessPoolExecutor(c.OCR_PROCESSUS) as ex:
            taches = {ex.submit(lire_ocr, c.PDF_AVIS / d.fichier, d.sha256): d.Index for d in a_lire.itertuples()}
            for i, t in enumerate(as_completed(taches), 1):
                if t.exception():
                    docs.loc[taches[t], "erreur"] = f"OCR : {t.exception()}"
                if i % 10 == 0 or i == len(taches):
                    print(f"  OCR {i}/{len(taches)}", flush=True)

    docs["texte_ocr"] = [fichier_cache(s).read_text(encoding="utf-8") if s and fichier_cache(s).exists() else ""
                         for s in docs.sha256]
    docs["ingere_le"] = maintenant
    docs.to_parquet(c.BRONZE / "documents.parquet", index=False)
    print(f"BRONZE : {len(brut)} lignes Excel, {len(docs)} PDF "
          f"({(docs.qualite_native == 'fiable').sum()} lus sans OCR, {(docs.erreur != '').sum()} erreurs)")
