"""Libellés envoyés par l'API en français, arabe et anglais. Les textes de l'interface sont dans frontend/src/textes.js."""
from pipeline import config as c

LANGUES = ("fr", "ar", "en")

THEMES_EN = {
    "exclusion": "Exclusion / rejection of bids", "procedure": "Award procedure", "conditions": "Eligibility and bid documents",
    "evaluation": "Bid evaluation and prices", "cautionnement": "Bonds and guarantees", "bon_commande": "Purchase orders",
    "paiement": "Payment and settlement", "penalites": "Late penalties", "resiliation": "Termination and coercive measures",
    "revision_prix": "Price revision", "execution": "Performance, deadlines, changes",
    "droit_commun": "Ordinary-law and framework contracts", "autre": "Other",
}

# cle : (français, arabe, anglais)
TEXTES = {
    # Sens des avis : mêmes libellés que sens_… dans textes.js
    "consultatif": ("Avis consultatif", "رأي استشاري", "Advisory opinion"),
    "non_fondee": ("Réclamation non fondée", "شكاية غير مؤسسة", "Complaint unfounded"),
    "partielle": ("Réclamation partiellement fondée", "شكاية مؤسسة جزئيا", "Complaint partly upheld"),
    "fondee": ("Réclamation fondée", "شكاية مؤسسة", "Complaint upheld"),
    "irrecevable": ("Irrecevable", "غير مقبولة", "Inadmissible"),
    "non_determine": ("Non déterminé", "غير محدد", "Undetermined"),
    # Textes juridiques et langues
    "Loi": ("Loi", "القانون", "Law"),
    "Decret": ("Décret", "المرسوم", "Decree"),
    "Arrete": ("Arrêté", "القرار", "Order"),
    "Decret-royal": ("Décret-royal", "المرسوم الملكي", "Royal decree"),
    "lang_ar": ("Arabe", "العربية", "Arabic"),
    "lang_fr": ("Français", "الفرنسية", "French"),
    # Graphiques
    "g_evolution": ("Évolution par année", "التطور حسب السنة", "Trend by year"),
    "g_evolution_note": ("La dernière année s'arrête au {date}.", "تتوقف السنة الأخيرة عند {date}.", "The latest year ends on {date}."),
    "g_themes": ("Avis par thème", "الآراء حسب الموضوع", "Opinions by topic"),
    "g_themes_note": ("Un avis peut porter sur plusieurs thèmes.", "يمكن أن يشمل الرأي عدة مواضيع.", "An opinion can cover several topics."),
    "g_sens": ("Sens des avis par thème", "نتيجة الآراء حسب الموضوع", "Outcomes by topic"),
    "g_sens_note": ("Part de chaque sens. Le sens est déduit automatiquement de la conclusion.",
                    "نسبة كل نتيجة. تُستخرج النتيجة آليا من الخلاصة.",
                    "Share of each outcome. The outcome is inferred automatically from the conclusion."),
    "g_annees": ("Thèmes par année", "المواضيع حسب السنة", "Topics by year"),
    "g_annees_note": ("Plus la case est foncée, plus il y a d'avis.", "كلما كان اللون أغمق، كان عدد الآراء أكبر.", "The darker the cell, the more opinions."),
    "avis": ("Avis", "الآراء", "Opinions"),
    "n_avis": ("{n} avis", "عدد الآراء: {n}", "Opinions: {n}"),
    # Export CSV
    "csv_numero": ("N° avis", "رقم الرأي", "Opinion No."),
    "csv_date": ("Date", "التاريخ", "Date"),
    "csv_objet": ("Objet", "الموضوع", "Subject"),
    "csv_themes": ("Thèmes", "التصنيف", "Topics"),
    "csv_sens": ("Sens de l'avis", "نتيجة الرأي", "Outcome"),
    "csv_verifier": ("À vérifier", "للتحقق", "To be checked"),
    "csv_conclusion": ("Conclusion", "الخلاصة", "Conclusion"),
    "csv_textes": ("Textes cités", "النصوص المذكورة", "Legal texts cited"),
    "oui": ("oui", "نعم", "yes"),
    # Erreurs
    "donnees_absentes": ("Données absentes : lancez d'abord l'ETL.", "البيانات غير متوفرة: شغّل ETL أولا.", "No data: run the ETL first."),
    "adresse_inconnue": ("Adresse inconnue.", "عنوان غير معروف.", "Unknown address."),
    "avis_inconnu": ("Cet avis n'existe pas.", "هذا الرأي غير موجود.", "This opinion does not exist."),
    "sens_inconnu": ("Ce sens n'existe pas.", "هذه النتيجة غير موجودة.", "This outcome does not exist."),
    "correction_echec": ("La correction n'a pas pu être enregistrée. Vérifiez le dossier Data/1_sources/corrections.",
                         "تعذر حفظ التصحيح. تحقق من المجلد Data/1_sources/corrections.",
                         "The correction could not be saved. Check the folder Data/1_sources/corrections."),
    "fichier_absent": ("Choisissez un fichier PDF ou une image.", "اختر ملف PDF أو صورة.", "Choose a PDF file or an image."),
    "trop_lourd": ("Ce fichier est trop lourd. Le maximum est de {n} Mo.", "الملف كبير جدا. الحد الأقصى {n} ميغابايت.", "This file is too large. The maximum is {n} MB."),
    "analyse_occupee": ("Une autre analyse est en cours. Réessayez dans une minute.", "هناك تحليل آخر قيد التنفيذ. أعد المحاولة بعد دقيقة.", "Another analysis is running. Try again in a minute."),
    "analyse_echec": ("L'analyse de ce document a échoué.", "فشل تحليل هذه الوثيقة.", "This document could not be analysed."),
    "image_trop_grande": ("Cette image est trop grande. Réduisez-la avant de l'ajouter.", "الصورة كبيرة جدا. صغّرها قبل إضافتها.", "This image is too large. Reduce it before adding it."),
    "format_inconnu": ("Ce fichier n'est ni un PDF ni une image lisible (PNG, JPG, WEBP, TIFF ou BMP).",
                       "هذا الملف ليس PDF ولا صورة مقروءة (PNG أو JPG أو WEBP أو TIFF أو BMP).",
                       "This file is neither a PDF nor a readable image (PNG, JPG, WEBP, TIFF or BMP)."),
    "pdf_abime": ("Ce PDF est abîmé et ne peut pas être ouvert.", "ملف PDF تالف ولا يمكن فتحه.", "This PDF is damaged and cannot be opened."),
    "pdf_protege": ("Ce PDF est protégé par un mot de passe.", "ملف PDF محمي بكلمة مرور.", "This PDF is password-protected."),
    "pdf_trop_long": ("Ce PDF a {n} pages. Le maximum est de {maximum}.", "عدد صفحات هذا الملف {n}. الحد الأقصى {maximum}.", "This PDF has {n} pages. The maximum is {maximum}."),
    "illisible": ("Aucun texte lisible dans ce document. Essayez une image plus nette, prise bien à plat.",
                  "لا يوجد نص مقروء في هذه الوثيقة. جرب صورة أوضح ومستوية.",
                  "No readable text in this document. Try a sharper image, taken flat."),
}


def tr(cle, langue="fr", **valeurs):
    return TEXTES[cle][LANGUES.index(langue)].format(**valeurs)


def themes(langue="fr"):
    """{code: libellé}"""
    codes = [*c.THEMES, c.THEME_DEFAUT[0]]
    if langue == "en":
        return {k: THEMES_EN[k] for k in codes}
    rang = LANGUES.index(langue)
    return {k: v[rang] for k, v in c.THEMES.items()} | {c.THEME_DEFAUT[0]: c.THEME_DEFAUT[rang + 1]}
