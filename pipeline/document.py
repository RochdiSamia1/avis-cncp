"""Analyse d'un seul document ajouté par l'utilisateur (PDF ou image) : objet, thèmes, sens. Rien n'est enregistré."""
import io
import re

from . import config as c
from .bronze import images_pdf, ocr_images
from .silver import interpreter, textes_juridiques, themes
from .texte import normaliser, qualite

PAGES_MAX = 20
FILS_OCR = 4
FORMATS_IMAGE = ("PNG", "JPEG", "WEBP", "TIFF", "BMP")

# L'objet est annoncé par « بشأن » ou « relatif à », et se termine à la formule d'ouverture ou aux visas.
_DEBUT = re.compile(r"(?:في\s+شأن|بشأن|بشان|بخص\s?وص|(?<!\w)حول\s|المتعلق\s+ب(?!اللجنة|الصفقات)|بعدم\s+قبول)\s*|\b(?:relati(?:f|ve)s?\s+(?:à|au)|au\s+sujet|concernant|objet\s*:)\s*", re.I)
_FIN = re.compile(r"\n\W*(?:إن\s+)?ا?للج\S{1,2}\s+الوط|\n\W*(?:و?بناء|ناء)\s*على|\n\W*وعلى\s|\n\W*la\s+commission\s+nationale"
                  r"|\n\W*vu\s|\n\W*par\s+(?:lettre|courrier)|\n\W*(?:monsieur|madame|messieurs)\b", re.I)

# Mots des visas : ils ne précèdent jamais le titre.
_CORPS = re.compile(r"المرسوم|منشور|المتوصل|شكاية\s+شركة|décret\s+n|reçue?\s+le", re.I)


class DocumentInvalide(ValueError):
    """Fichier refusé. `code` est une clé de backend/traductions.py, `valeurs` les nombres à y insérer."""

    def __init__(self, code, **valeurs):
        super().__init__(code)
        self.code, self.valeurs = code, valeurs


def objet_document(texte):
    """Objet imprimé en tête d'un avis ('' si introuvable)."""
    tete = texte[:1500]
    debut = _DEBUT.search(tete)
    if not debut:
        return ""
    fin = _FIN.search(tete, debut.end())
    visa = _FIN.search(tete[:debut.start()])
    # Un visa avant le mot trouvé : « بشأن » appartient au corps du texte, pas au titre.
    if (visa and re.search(r"بناء|ناء|وعلى|vu\s|par\s", visa.group(), re.I)) or _CORPS.search(tete, 0, debut.start()):
        return ""
    objet = tete[debut.start():fin.start() if fin else debut.end() + 250]
    objet = re.sub(r"^objet\s*:\s*", "", re.sub(r"\s+", " ", objet), flags=re.I)
    return objet.strip(" .,،؛;:»«\"")[:400]


def numeros_tete(texte):
    """Numéros d'avis possibles en tête du document : {(213, 2026)}. L'OCR arabe les lit parfois à l'envers (2026/213)."""
    tete = texte[:600]
    paires = [(n, a) for n, a in re.findall(r"(?<![\d/.])(\d{1,3})\s*/\s*(20\d\d)(?!\d)", tete)]
    paires += [(n, a) for a, n in re.findall(r"(?<![\d/.])(20\d\d)\s*/\s*(\d{1,3})(?!\d)", tete)]
    return {(int(n), int(a)) for n, a in paires}


def themes_document(objet, conclusion, texte):
    """(thèmes, origine). L'objet est le plus sûr ; sinon la conclusion ; sinon les mots dominants du texte."""
    for origine, source in (("objet", objet), ("conclusion", conclusion)):
        trouves = themes(source) if source else [c.THEME_DEFAUT[0]]
        if trouves != [c.THEME_DEFAUT[0]]:
            return trouves, origine
    if objet:  # objet lu, mais hors des thèmes connus : mieux vaut « Autre » qu'un thème deviné
        return [c.THEME_DEFAUT[0]], "objet"
    t = normaliser(texte)
    poids = {k: len(re.findall(motif, t)) for k, (_, _, motif) in c.THEMES.items()}
    seuil = max(2, max(poids.values()) / 2)
    dominants = sorted((k for k in poids if poids[k] >= seuil), key=lambda k: -poids[k])[:3]
    return dominants or [c.THEME_DEFAUT[0]], "texte"


def mots_reperes(source, codes):
    """Mots qui ont déclenché chaque thème, pour que l'utilisateur puisse juger le résultat."""
    s = normaliser(source)
    out = {}
    for k in codes:
        if k in c.THEMES:
            mots = [re.search(r"\w*$", s[:m.start()]).group() + m.group() + re.match(r"\w*", s[m.end():]).group()
                    for m in re.finditer(c.THEMES[k][2], s)]
            out[k] = list(dict.fromkeys(x.strip() for x in mots))[:4]
    return out


def _lire_image(contenu):
    from PIL import Image, ImageOps, UnidentifiedImageError
    try:
        with Image.open(io.BytesIO(contenu), formats=FORMATS_IMAGE) as im:
            if im.width * im.height > 4 * c.OCR_PIXELS_MAX:
                raise DocumentInvalide("image_trop_grande")
            im = ImageOps.exif_transpose(im)  # photo de téléphone prise en travers
            if im.mode in ("RGBA", "LA", "P"):  # un fond transparent deviendrait noir
                im = im.convert("RGBA")
                fond = Image.new("RGBA", im.size, "white")
                im = Image.alpha_composite(fond, im)
            im = im.convert("L")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise DocumentInvalide("format_inconnu") from e
    # Tesseract lit mal les petites lettres : on vise la largeur d'une page A4 à 300 dpi.
    echelle = min(3, 2480 / im.width)
    if echelle > 1.2:
        im = im.resize((round(im.width * echelle), round(im.height * echelle)), Image.Resampling.LANCZOS)
    im.thumbnail((5000, 5000))
    return im


def _lire(contenu):
    """(texte natif, qualité, texte OCR, nombre de pages)"""
    if b"%PDF-" not in contenu[:1024]:
        return "", "vide", ocr_images([_lire_image(contenu)]), 1
    import pymupdf
    try:
        doc = pymupdf.open(stream=contenu, filetype="pdf")
    except Exception as e:
        raise DocumentInvalide("pdf_abime") from e
    with doc:
        if doc.needs_pass:
            raise DocumentInvalide("pdf_protege")
        if not 0 < len(doc) <= PAGES_MAX:
            raise DocumentInvalide("pdf_trop_long", n=len(doc), maximum=PAGES_MAX)
        natif = "\n".join(p.get_text() for p in doc)
        q = qualite(natif, c.SEUIL_TEXTE_FIABLE)
        return natif, q, "" if q == "fiable" else ocr_images(list(images_pdf(doc)), FILS_OCR), len(doc)


def analyser(contenu):
    """Analyse complète d'un fichier reçu (octets)."""
    natif, q, ocr, pages = _lire(contenu)
    lu = interpreter(natif, q, ocr, textes_juridiques())
    if len(re.findall(r"\w{2,}", lu["texte"])) < 5:
        raise DocumentInvalide("illisible")
    objet = objet_document(lu["texte"])
    codes, origine = themes_document(objet, lu["conclusion"], lu["texte"])
    source = {"objet": objet, "conclusion": lu["conclusion"], "texte": lu["texte"]}[origine]
    return lu | {"objet": objet, "themes": codes, "origine_themes": origine, "mots": mots_reperes(source, codes), "pages": pages}