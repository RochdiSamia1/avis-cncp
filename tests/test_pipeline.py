"""Tests des règles métier :  python -m unittest discover tests"""
import unittest

import pandas as pd

from pipeline.analyse import classer, partie_avis
from pipeline.gold import rattacher
from pipeline.silver import nettoyer_avis, references, themes
from pipeline.texte import motif_recherche, normaliser, numeros, numeros_fichier, passage, qualite, recherche, reparer_lam_alef, surligner


class Numeros(unittest.TestCase):
    def test_formats_excel(self):
        self.assertEqual(numeros("213/2026"), [(213, 2026)])
        self.assertEqual(numeros("110-111/2026"), [(110, 2026), (111, 2026)])
        self.assertEqual(numeros("142/143/144/2024"), [(142, 2024), (143, 2024), (144, 2024)])
        self.assertEqual(numeros("43..47/2024"), [(n, 2024) for n in range(43, 48)])
        self.assertEqual(numeros("abc"), [])

    def test_formats_fichier(self):
        self.assertEqual(numeros_fichier("2026/Avis_213_2026.pdf"), [(213, 2026)])
        self.assertEqual(numeros_fichier("390_43__47_2024.pdf"), [(n, 2024) for n in range(43, 48)])
        self.assertEqual(numeros_fichier("212_108_109_111_112_2025.pdf")[-1], (112, 2025))
        self.assertEqual(numeros_fichier("2023/Avis_094_2023.pdf"), [(94, 2023)])
        self.assertEqual(numeros_fichier("note.pdf"), [])


class Texte(unittest.TestCase):
    def test_passage_trouve(self):
        motif = motif_recherche(recherche("resiliation الاداء").split())
        self.assertEqual(surligner("La Résiliation", motif), [["La ", False], ["Résiliation", True]])
        self.assertEqual(surligner("الأَداء", motif), [["الأَداء", True]])  # voyelle au milieu du mot
        p = passage("mot " * 100 + "résiliation" + " fin" * 100, motif)
        self.assertEqual([x for x, trouve in p if trouve], ["résiliation"])
        self.assertTrue(p[0][0].startswith("… mot") and p[-1][0].endswith("fin …"))
        self.assertIsNone(passage("rien ici", motif))
        self.assertEqual(surligner("a.b (c", motif_recherche([".", "("])), [["a", False], [".", True], ["b ", False], ["(", True], ["c", False]])

    def test_qualite_et_reparation(self):
        self.assertEqual(qualite("ترى المجنة الوطنية لمطمبيات العمومية بناء عمى ما سبق " * 10, 0.035), "corrompu")
        self.assertEqual(qualite("الصفقة العمومية التي على المشروع " * 10, 0.035), "fiable")
        self.assertEqual(reparer_lam_alef("األعمال واالستشارة المذكورة أعاله ال يجوز"),
                         "الأعمال والاستشارة المذكورة أعلاه لا يجوز")

    def test_recherche_tolerante(self):
        self.assertEqual(normaliser("الإقصاءُ"), normaliser("الاقصاء"))
        self.assertEqual(recherche("Résiliation"), "resiliation")

    def test_themes(self):
        self.assertIn("cautionnement", themes("حجز الضمان المؤقت"))
        self.assertIn("exclusion", themes("L'écartement de l'offre de la société"))
        self.assertEqual(themes("xyz"), ["autre"])

    def test_references(self):
        self.assertEqual(references("décret n° 2-22-431 du", ["2.22.431", "2.14.394"]), ["2.22.431"])
        self.assertEqual(references("12.22.431", ["2.22.431"]), [])


class SensDeLAvis(unittest.TestCase):
    def test_arabe(self):
        self.assertEqual(classer("أن شكاية الشركة غير مرتكزة على أساس قانوني سليم.", "ar"), ("non_fondee", False))
        self.assertEqual(classer("أن شكاية الشركة مرتكزة على أساس سليم.", "ar"), ("fondee", False))
        self.assertEqual(classer("أن قرار إقصاء الشركة غير مبني على أساس قانوني", "ar"), ("fondee", False))
        self.assertEqual(classer("أن قرار لجنة طلب العروض مشروع وأن الشكاية غير مرتكزة على أساس", "ar")[0], "non_fondee")
        self.assertEqual(classer("أنه يمكن تمديد أجل تنفيذ صفقة الدراسات", "ar"), ("consultatif", False))
        self.assertEqual(classer("بعدم قبول طلب استشارة الشركة", "ar")[0], "irrecevable")

    def test_negation_perdue_par_ocr(self):
        """L'OCR a perdu « غير », le texte natif corrompu la contient : on corrige et on signale."""
        natif = "x " * 200 + "خوطت انوجنة إىل أن شاكية رشكة غري مرتكزة ػىل أساس"
        self.assertEqual(classer("أن شكاية شركة 00 مرتكزة على أساس قانوني", "ar", natif), ("non_fondee", True))

    def test_decision_injustifiee_et_plainte_fondee(self):
        natif = "x " * 200 + "حرى انوجنة أن كرار غري مرشوع وأن امشاكية مرحكزة"
        self.assertEqual(classer("أن قرار إقصاء عرض الشركة غير مشروع وأن الشكاية مرتكزة على أساس", "ar", natif),
                         ("fondee", False))

    def test_francais(self):
        self.assertEqual(classer("considère que l'écartement des offres de la société ... est fondé.", "fr")[0], "non_fondee")
        self.assertEqual(classer("l'application des pénalités est une décision non fondée.", "fr")[0], "fondee")
        self.assertEqual(classer("la réclamation de la société est sans objet", "fr")[0], "non_fondee")

    def test_extraction(self):
        texte = "مقدمة " * 60 + "\nثالثا: رأي اللجنة الوطنية للطلبيات العمومية\nترى اللجنة أن الشكاية غير مرتكزة على أساس قانوني"
        self.assertTrue(partie_avis(texte, "ar").startswith("ترى اللجنة"))


class Tables(unittest.TestCase):
    def test_nettoyage_et_rattachement(self):
        brut = pd.DataFrame({
            "col_a": ["Exported data", "N° de l’avis", "39/2022", "39/2022", "09/2022", "09/2022", "??"],
            "col_b": ["", "Date", "10/05/2022", "2022-04-19 00:00:00", "18/01/2022", "18/01/2022", "x"],
            "col_c": ["", "Objet", "A", "B", "C", "C", ""], "ligne_source": range(1, 8)})
        avis, rejets = nettoyer_avis(brut)
        self.assertEqual(avis.avis_id.tolist(), ["39-2022", "39-2022-bis", "09-2022"])
        self.assertEqual(len(rejets), 1)
        docs = pd.DataFrame({"fichier": ["a", "b", "c"], "numeros": [["39/2022"], ["39/2022"], ["9/2022"]]})
        self.assertEqual(rattacher(avis, docs), {"39-2022": 0, "39-2022-bis": 1, "09-2022": 2})


class Document(unittest.TestCase):
    def test_objet(self):
        from pipeline.document import objet_document, themes_document
        ar = "الرأي رقم 52\nبشأن إقصاء عرض متنافس\nفي إطار سند الطلب\n\nاللجئة الوطنية للطلبيات العمومية»\nبناء على رسالة"
        self.assertEqual(objet_document(ar), "بشأن إقصاء عرض متنافس في إطار سند الطلب")
        fr = "Avis n° 185/2026\nrelatif aux modalités de la révision des prix\n\nLa Commission nationale de la commande publique,\nVu la demande"
        self.assertEqual(objet_document(fr), "relatif aux modalités de la révision des prix")
        # « المتعلق ب » dans un visa n'est pas un titre
        self.assertEqual(objet_document("الرأي رقم 41\nبناء على رسالة\nوعلى المنشور المتعلق بسن تدابير"), "")
        self.assertEqual(themes_document("", "", "الضمان الضمان الضمان"), (["cautionnement"], "texte"))


if __name__ == "__main__":
    unittest.main()
