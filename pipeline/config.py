"""Chemins et règles métier du projet : c'est le fichier à modifier pour adapter les filtres."""
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DATA = RACINE / "Data"
SOURCES = DATA / "1_sources"
PDF_AVIS = SOURCES / "avis_pdf"  # un sous-dossier par année
PDF_LOIS = SOURCES / "textes_juridiques"
CORRECTIONS = SOURCES / "corrections" / "corrections.json"  # écrit par le site
BRONZE, SILVER, GOLD = DATA / "2_bronze", DATA / "3_silver", DATA / "4_gold"
CACHE_OCR = BRONZE / "ocr"

TESSERACT_WINDOWS = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
OCR_DPI = 300
OCR_PIXELS_MAX = 25_000_000  # une page A4 à 300 dpi en compte 8,7 millions
OCR_PROCESSUS = 4  # nombre de PDF lus en même temps

# Part minimale de mots arabes courants pour considérer le texte du PDF comme fiable.
SEUIL_TEXTE_FIABLE = 0.035

# code : (libellé français, libellé arabe, motif)
# Les motifs s'appliquent à l'objet NORMALISÉ (minuscules, sans voyelles, hamza -> ا, ة -> ه, ى -> ي).
THEMES = {
    "exclusion": ("Exclusion / écartement", "الإقصاء",
        r"اقصاء|استبعاد|exclu|[ée]cart|[ée]limination|[ée]vic|[ée]vinc|rejet de l.offre"),
    "procedure": ("Procédure de passation", "مسطرة الإبرام",
        r"مسطر|ابرام|مباراه|تفاوضي|الطعن في|نتيجه|الغاء|استشاره معماريه|بوابه الصفقات|اعلان|passation|proc[ée]dure|n[ée]goci|concours|annulation|d[ée]mat[ée]rialis"),
    "conditions": ("Conditions et dossier du concurrent", "شروط المشاركة والملف",
        r"شهاد|شواهد|تمييزي|نظام الاستشاره|العينات|اشتراط|شروط|وثائق|الوثيقه|الملف|ملف |التاهيل|التصنيف|توقيع|attestation|qualification|signature|pi[eè]ces?\b|certificat|dossier|exigence|omission"),
    "evaluation": ("Évaluation des offres et prix", "تقييم العروض والأثمان",
        r"تقييم|تنقيط|الاثمان|الثمن|\bثمن|ثمنا|عرض(ها|ه)? (ال)?مالي|العروض الماليه|العرض التقني|عرض تقني|افضلي|\bprix\b|offre financi|[ée]valuation|pond[ée]ration|admissibilit|jugement"),
    "cautionnement": ("Cautionnement et garanties", "الضمان",
        r"ضمان|تامين|caution|garantie|assurance"),
    "bon_commande": ("Bons de commande", "سندات الطلب",
        r"سند(ات|ي)? (ال)?طلب|bons? de commande"),
    "paiement": ("Paiement et règlement", "الأداء والمستحقات",
        r"مستحقات|تسبيق|\bاداء|صرف |تسويه|تصفيه|متاخرات|فوائد|تعويض|اتعاب|paiement|r[eè]glement d|int[ée]r[eê]ts moratoires|liquidation|honoraires|indemni|d[ée]compte"),
    "penalites": ("Pénalités de retard", "غرامات التأخير",
        r"غرام|غرمات|p[ée]nalit"),
    "resiliation": ("Résiliation et mesures coercitives", "الفسخ والإجراءات القسرية",
        r"فسخ|قسري|اخلال|اخلت|مخله|r[ée]siliation|coerciti|d[ée]faillan"),
    "revision_prix": ("Révision des prix", "مراجعة الأثمان",
        r"مراجعه (ال)?(اثمان|ثمن|اسعار)|ارتفاع (ال)?اسعار|r[ée]vision d"),
    "execution": ("Exécution, délais et modifications", "تنفيذ الصفقة",
        r"تنفيذ|اضافيه|توازن|\bاجل|\bاجال|(ال|لل)اجل|تغيير|المواصفات|مواصفات|مطابق|تسلم|تسليم|استلام|توريد|كمي(ه|ات)|التقليص|تمديد|ملحق|انجاز|ex[ée]cution|d[ée]lai|avenant|travaux|r[ée]ception|changement|variation|quantit"),
    "droit_commun": ("Contrats de droit commun et marchés-cadres", "عقود القانون العادي",
        r"القانون العادي|لائحه الاعمال|صفق(ه|ات)[ -]*(ال)?اطار|قابل(ه|تين)? للتجديد|الخاضعه للقانون|امتياز|تدبير (ال)?مفوض|droit commun|march[ée]s?[ -]cadre|reconductible|gestion d[ée]l[ée]gu"),
}
THEME_DEFAUT = ("autre", "Autre", "أخرى")

# Sens de l'avis rendu, déduit automatiquement de sa conclusion. « partielle » est seulement choisi par une personne
# sur le site : les règles confondent trop souvent ces avis avec d'autres.
RESULTATS = {
    "non_fondee": "Réclamation non fondée / décision confirmée",
    "partielle": "Réclamation partiellement fondée",
    "fondee": "Réclamation fondée / décision injustifiée",
    "irrecevable": "Irrecevable ou incompétence",
    "consultatif": "Avis consultatif (interprétation)",
    "non_determine": "Non déterminé",
}
