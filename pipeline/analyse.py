"""Lecture du sens d'un avis : isole la partie « Avis de la Commission » puis la classe par règles.

Piège principal : l'OCR perd parfois « غير » (= non), ce qui inverse le sens. Le texte natif des
mêmes PDF est corrompu, mais la négation y reste reconnaissable (« غري »). On compare donc les
deux lectures ; si elles se contredisent, l'avis est marqué « à vérifier ».
"""
import re

from .texte import nettoyer, normaliser

# ---------- Extraction de la partie « avis » ----------
_TITRES = {
    "ar": [r"ث\S{2,5}\s*[:.\-]*\s*ر\S{0,3}ي\s+[|\s]*ا?\s?للجنة\s+الوطنية\s+\S+\s+\S+",
           r"(?:^|\n)\S{0,8}\s*رأي\s+[|\s]*ا?\s?للجنة\s+الوطنية\s+\S+\s+\S+",
           r"(?:خلصت|ترى|تصرح|تعتبر)\s+[|\s\u0660-\u06691]*ا?\s?للجنة",
           r"للجنة\s+الوطنية(?:\s+\S+){0,3}\s+(?:ترى|تصرح|تذكر|تعتبر|تؤكد|قررت)\b",
           r"بناء\s+على\s+(?:ال?معطيات|ما\s+(?:سبق|تم|تقدم))"],
    "fr": [r"avis\s+de\s+la\s+commission\s+nationale\s+de\s+la\s+commande\s+publique",
           r"la\s+commission\s+nationale\s+de\s+la\s+commande\s+publique\s+(?:consid|estim|d[ée]clar|soulign|rappel|recommand)"],
}


def partie_avis(texte, langue):
    """Texte de l'avis rendu ('' si introuvable)."""
    for motif in _TITRES[langue]:
        trouves = [m for m in re.finditer(motif, texte, re.I) if m.start() > len(texte) * 0.25]
        if trouves:
            titre = re.search(r"ر\S{0,3}ي\s|^avis", trouves[-1].group(), re.I)  # un titre est retiré, une phrase gardée
            debut = trouves[-1].end() if titre else trouves[-1].start()
            partie = nettoyer(texte[debut:]).lstrip(" .:؛;-–\n")
            if len(partie) > 40:
                return partie
    return ""


# ---------- Classement ----------
_AR_PLAINTE = r"(?:شكاي|شكوي|طلب (?:ال)?(?:راي|استشار)|الطلب المقدم)"
_AR_DECISION = r"(?:قرار|مقرر|اقصاء|استبعاد|حجز|مصادر|فسخ|مسطر|مبررات|موقف|تطبيق غرام|رفض)"
_AR_QUALIF = r"(?:مرتكز|مرتكر|مبني|مبنيه|مؤسس|موسس|مستند|مستئد|مشروع|قانوني|سليم|سلم|سلي|مبرر|معلل|صائب)"
_AR_NON = rf"(?:غ\S{{1,2}} ?{_AR_QUALIF}|لا (?:ترتكز|يرتكز|تستند|يستند|تقوم|يقوم)|تفتقر|يفتقر|مخالف|مشوب|شاب)"
_AR_OUI = rf"(?:(?<!\S){_AR_QUALIF}|ترتكز|يرتكز|تستند|يستند|في محله)"
_AR_IRRECEVABLE = (r"عدم قبول (?:ال)?(?:شكاي|طلب|استشار)|غ\S{1,2} مقبول|عدم (?:ال)?اختصاص|غ\S{1,2} مختص"
                   r"|لا (?:تدخل|يدخل|يندرج|تندرج) ضمن اختصاص")

_FR_PLAINTE = r"(?:r[ée]clamation|requ[êe]te|plainte|demande)"
_FR_DECISION = r"(?:d[ée]cision|[ée]cartement|[ée]viction|exclusion|motif|rejet|application|confiscation|r[ée]siliation|proc[ée]dure)"
_FR_NON = (r"(?:non[ -]?(?:fond|justifi|conforme|r[ée]guli)|n.(?:est|sont|était)\s+pas\s+(?:\S+\s+)?(?:fond|justifi|conforme|r[ée]guli)"
           r"|irr[ée]guli|injustifi|infond|entach|d[ée]pourvu|sans (?:sans )?(?:objet|fondement)|contraire|ill[ée]ga)")
_FR_OUI = r"(?:fond[ée]e?s?\b|justifi[ée]|r[ée]guli[eè]re?|conforme|l[ée]gale?\b)"
_FR_IRRECEVABLE = r"irrecevab|incomp[ée]ten|n.est pas comp[ée]tente|ne rel[èe]ve pas d"

# Négation dans le texte natif corrompu : « غري م… », « غهر م… », « ؼري م… », « ال ترتكز »
_NATIF_NON = r"(?:[غؼؿ][رهيـ ]{1,3}\s*\.?\s*م(?:ر[تح]|رشوع|ب ?ي|بن|ؤ ?س|س ?[تد]|رب)|\bال [تحثي]ر[تح])"
_NATIF_PLAINTE_NON = rf"[شض] ?اك.{{0,200}}?{_NATIF_NON}"
_NATIF_AVIS = re.compile(r"(?:خو[طعظ]ت|[تحث]رى)\s")


def _suit(sujet, qualif, texte, portee=260):
    return re.search(rf"{sujet}.{{0,{portee}}}?{qualif}", texte)


def negation_native(texte_natif):
    """Négation dans la conclusion du texte corrompu : « plainte », « autre », « aucune » ou « illisible »."""
    t = re.sub(r"\s+", " ", texte_natif)
    debuts = [m.start() for m in _NATIF_AVIS.finditer(t) if m.start() > len(t) * 0.5]
    if not debuts:
        return "illisible"
    fin = t[debuts[-1]:]
    return "plainte" if re.search(_NATIF_PLAINTE_NON, fin) else "autre" if re.search(_NATIF_NON, fin) else "aucune"


def classer(avis, langue, texte_natif_corrompu=""):
    """Renvoie (résultat, à_vérifier)."""
    natif = negation_native(texte_natif_corrompu) if texte_natif_corrompu else "aucune"
    if not avis:
        return ("non_fondee" if natif == "plainte" else "non_determine"), True
    t = normaliser(avis)
    ar = langue == "ar"
    # Conclusion en plusieurs points : le sens global peut être partagé.
    plusieurs = len(re.findall(r"(?:^|\n)\s*(?:\d ?[-–.)]|[-–•])\s*\S", avis)) > 1
    if re.search(_AR_IRRECEVABLE if ar else _FR_IRRECEVABLE, t):
        return "irrecevable", plusieurs
    plainte, decision = (_AR_PLAINTE, _AR_DECISION) if ar else (_FR_PLAINTE, _FR_DECISION)
    non, oui = (_AR_NON, _AR_OUI) if ar else (_FR_NON, _FR_OUI)

    # 1. La phrase sur la plainte prime.
    if _suit(plainte, non, t):
        return "non_fondee", plusieurs
    if _suit(plainte, oui, t):
        if _suit(decision, non, t):  # « décision injustifiée, plainte fondée » : cohérent
            return "fondee", plusieurs
        if natif in ("plainte", "autre"):  # l'OCR a sans doute perdu « غير »
            return "non_fondee", True
        return "fondee", plusieurs or natif == "illisible"
    # 2. Sinon, la phrase sur la décision contestée.
    if _suit(decision, non, t):
        reste = re.sub(rf"{non}.{{0,60}}", " ", t)  # une autre décision est-elle validée ?
        return "fondee", plusieurs or bool(_suit(decision, oui, reste))
    if _suit(decision, oui, t):
        if natif == "autre":
            return "fondee", True
        return "non_fondee", plusieurs or natif == "illisible"
    return "consultatif", False
