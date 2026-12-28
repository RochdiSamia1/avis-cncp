"""Fonctions de texte partagées par le pipeline et l'application web."""
import re

ARABE = "\u0621-\u064A"
MOTS_COURANTS = {"في", "على", "التي", "الذي", "العمومية", "المشروع", "الصفقة"}
MOTS_FRANCAIS = {"de", "la", "le", "les", "des", "du", "et", "en", "à", "au", "un", "une", "par", "que", "est", "pour"}
# Police où ل est lu م et ه est lu ى : « اللجنة » -> « المجنة », « على » -> « عمى »
_LAM_PERDU = re.compile(r"\bعمى\b|المجنة|لمطمبيات|\bىذ[اه]\b")
_INVISIBLES = re.compile("[\u064B-\u065F\u0640\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_LETTRES = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "’": "'", "\u00a0": " "})


def normaliser(s):
    """Forme de recherche : minuscules, sans voyelles arabes, lettres variantes unifiées."""
    s = _INVISIBLES.sub("", str(s)).translate(_LETTRES).lower()
    return re.sub(r"\s+", " ", s).strip()


_ACCENTS = str.maketrans("àâäéèêëîïôöùûüç", "aaaeeeeiioouuuc")


def sans_accents(s):
    """Pour que « resiliation » trouve « résiliation »."""
    return s.translate(_ACCENTS)


def recherche(s):
    return sans_accents(normaliser(s))


# Lettre de recherche -> toutes les lettres du texte d'origine qu'elle représente : « ا » -> « اأإآ ».
_VARIANTES = {}
for _origine, _forme in {**_LETTRES, **_ACCENTS}.items():
    _forme = _forme if isinstance(_forme, str) else chr(_forme)
    _VARIANTES[_forme] = _VARIANTES.get(_forme, _forme) + chr(_origine)


def motif_recherche(termes):
    """Retrouve dans le texte d'origine des termes passés par recherche() : « اقصاء » -> « إقصاء »."""
    mots = sorted(set(termes), key=len, reverse=True)
    lettre = lambda x: f"[{re.escape(_VARIANTES.get(x, x))}]"
    return re.compile("|".join(f"{_INVISIBLES.pattern}*".join(map(lettre, m)) for m in mots), re.I)


def surligner(texte, motif):
    """Découpe le texte en [[morceau, trouvé ?], …]."""
    morceaux, fin = [], 0
    for m in motif.finditer(texte):
        morceaux += [[texte[fin:m.start()], False], [m.group(), True]]
        fin = m.end()
    return [x for x in [*morceaux, [texte[fin:], False]] if x[0]]


def passage(texte, motif, autour=130):
    """Phrase autour du premier mot trouvé, surlignée ; None si aucun mot n'est dans le texte."""
    m = motif.search(texte)
    if not m:
        return None
    debut, fin = max(0, m.start() - autour), min(len(texte), m.end() + autour)
    if debut:
        debut = texte.find(" ", debut, m.start()) + 1 or debut
    if fin < len(texte):
        fin = max(texte.rfind(" ", m.end(), fin), m.end())
    extrait = re.sub(r"\s+", " ", texte[debut:fin])
    return surligner(("… " if debut else "") + extrait + (" …" if fin < len(texte) else ""), motif)


def nettoyer(s):
    """Texte lisible : espaces réduits, paragraphes conservés."""
    s = re.sub("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]", "", str(s))
    s = re.sub(r"[ \t\u00a0]+", " ", s)
    s = re.sub(r" ?\n ?", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def reparer_lam_alef(s):
    """Beaucoup de PDF inversent la ligature « لا » : « األعمال » -> « الأعمال », « أعاله » -> « أعلاه »."""
    s = re.sub("ا([أإآا])ل", r"ال\1", s)
    s = re.sub(rf"(?<![{ARABE}])ال(?![{ARABE}])", "لا", s)
    for faux, vrai in (("أعاله", "أعلاه"), ("خالل", "خلال"), ("الئحة", "لائحة"), ("إخالل", "إخلال"),
                       ("استالم", "استلام"), ("إعالن", "إعلان"), ("طالع", "طلاع"), ("عالقة", "علاقة")):
        s = s.replace(faux, vrai)
    return s


def langue(s):
    return "ar" if len(re.findall(f"[{ARABE}]", s)) >= len(re.findall("[A-Za-zÀ-ÿ]", s)) else "fr"


def est_francais(s):
    """Vrai texte français : assez de petits mots courants. Un document arabe lu avec le modèle français n'en a pas."""
    mots = re.findall(r"[a-zà-ÿ]+", s.lower())
    return len(mots) >= 5 and sum(m in MOTS_FRANCAIS for m in mots) / len(mots) >= 0.15


def qualite(texte, seuil):
    """vide | fiable | corrompu (PDF arabe dont la police est mal encodée)."""
    if len(re.sub(r"\s", "", texte)) < 200:
        return "vide"
    if langue(texte) == "fr":
        return "fiable"
    if len(_LAM_PERDU.findall(texte)) > 3:
        return "corrompu"
    mots = re.findall(f"[{ARABE}]+", texte)
    return "fiable" if sum(m in MOTS_COURANTS for m in mots) / max(1, len(mots)) >= seuil else "corrompu"


def numeros(num):
    """'110-111/2026' -> [(110, 2026), (111, 2026)] ; '43..47/2024' -> 43 à 47 ; '142/143/144/2024' -> 3 numéros."""
    gauche, sep, annee = re.sub(r"\s", "", str(num)).rpartition("/")
    if not sep or not annee.isdigit():
        return []
    out = []
    for a, b in re.findall(r"(\d+)(?:(?:\.\.|__)(\d+))?", gauche):
        out += range(int(a), int(b or a) + 1)
    return [(n, int(annee)) for n in dict.fromkeys(out)]


def numeros_fichier(nom):
    """'2026/Avis_110-111_2026.pdf' -> [(110, 2026), (111, 2026)] ; accepte aussi '74_110-111_2026.pdf'."""
    m = re.match(r"(?:.*/)?(?:Avis|\d+)_(.+)_(\d{4})\.pdf$", nom, re.I)
    return numeros(f"{m[1]}/{m[2]}") if m else []
