"""Tests de l'application sur un petit jeu de données fictif (ne touche pas à Data/)."""
import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd
from openpyxl import load_workbook
from PIL import Image

from pipeline import config as c, document
from backend import app as web


class Application(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ancien, c.GOLD = c.GOLD, Path(cls.tmp.name)
        cls.anciennes, c.CORRECTIONS = c.CORRECTIONS, c.GOLD / "corrections" / "corrections.json"
        lignes = [
            ("1-2026", "1/2026", "2026-01-05", "حجز الضمان المؤقت", ["cautionnement"], "fondee", True, "ar"),
            ("2-2025", "2/2025", "2025-03-01", "La résiliation du marché", ["resiliation"], "non_fondee", False, "fr"),
            ("3-2025", "3/2025", "2025-02-01", "إقصاء شركة", ["exclusion", "cautionnement"], "non_fondee", False, "ar"),
        ]
        df = pd.DataFrame(lignes, columns=["avis_id", "numero", "date", "objet", "themes", "resultat", "a_verifier", "langue"])
        df["date"] = pd.to_datetime(df.date)
        df["annee"] = df.date.dt.year
        df["fichier"], df["pages"], df["source_texte"] = "x.pdf", 2, "natif"
        df["texte"] = ["", "", "ذكر كلمة الفسخ هنا"]
        df["conclusion"] = "<script>alert(1)</script>"
        df["references"] = [["2.22.431"], [], []]
        df.to_parquet(c.GOLD / "avis.parquet")
        web._cache["mtime"] = None
        cls.client = web.app.test_client()

    @classmethod
    def tearDownClass(cls):
        c.GOLD, c.CORRECTIONS = cls.ancien, cls.anciennes
        web._cache["mtime"] = None
        cls.tmp.cleanup()

    def ids(self, **q):
        r = self.client.get("/api/avis", query_string=q)
        self.assertEqual(r.status_code, 200)
        return [a["id"] for a in r.json["avis"]]

    def test_filtres(self):
        self.assertEqual(self.ids(), ["1-2026", "2-2025", "3-2025"])
        self.assertEqual(self.ids(theme="cautionnement"), ["1-2026", "3-2025"])
        self.assertEqual(self.ids(theme="cautionnement", annee="2025"), ["3-2025"])
        self.assertEqual(self.ids(annee=["2025", "2026"], resultat="fondee"), ["1-2026"])
        self.assertEqual(self.ids(texte="2.22.431"), ["1-2026"])
        self.assertEqual(self.ids(verifier="1"), ["1-2026"])
        self.assertEqual(self.ids(tri="ancien")[0], "3-2025")
        self.assertEqual(self.ids(annee="1999"), [])

    def test_langues(self):
        from backend import traductions as tra
        self.assertEqual(set(tra.THEMES_EN), {*c.THEMES, c.THEME_DEFAUT[0]})
        for cle, textes in tra.TEXTES.items():
            self.assertEqual(len(textes), 3, cle)
            champs = [sorted(re.findall(r"{(\w+)}", x)) for x in textes]
            self.assertTrue(champs[0] == champs[1] == champs[2], cle)
        o = self.client.get("/api/options").json
        self.assertEqual((o["avis"], o["avis_avec_pdf"]), (3, sum(bool(a["pdf"]) for a in self.client.get("/api/avis").json["avis"])))
        lire = lambda l: self.client.get("/api/options?l=" + l).json["themes"]["paiement"]
        self.assertEqual([lire(x) for x in ("fr", "ar", "en", "xx")],
                         ["Paiement et règlement", "الأداء والمستحقات", "Payment and settlement", "Paiement et règlement"])
        self.assertEqual(self.client.get("/api/avis/inconnu?l=en").json["erreur"], "This opinion does not exist.")
        self.assertEqual(self.client.get("/api/graphiques?l=ar").json[0]["colonnes"][0], "رأي استشاري")
        self.assertIn("Subject", self.client.get("/api/export.csv?l=en").data.decode("utf-8-sig"))
        self.assertEqual(self.ids(l="ar", langue="fr"), ["2-2025"])  # langue du site ≠ langue de l'avis

    def test_taille_page(self):
        self.assertEqual([self.client.get("/api/avis?par=" + p).json["par"] for p in ("10", "50", "7", "x")], [10, 50, 20, 20])

    def test_recherche(self):
        self.assertEqual(self.ids(q="resiliation"), ["2-2025"])  # sans accent
        self.assertEqual(self.ids(q="اقصاء"), ["3-2025"])  # sans hamza
        self.assertEqual(self.ids(q="الفسخ"), ["3-2025"])
        self.assertEqual(self.ids(q="الفسخ", champ="objet"), [])
        self.assertEqual(self.ids(q="(["), [])  # pas d'expression régulière

    def test_comptes_multi_choix(self):
        r = self.client.get("/api/avis", query_string={"annee": "2025"}).json
        self.assertEqual(r["comptes"]["annee"], {"2025": 2, "2026": 1})  # les autres années restent proposées
        self.assertEqual(r["comptes"]["theme"], {"resiliation": 1, "exclusion": 1, "cautionnement": 1})

    def test_detail_export_et_fichiers(self):
        self.assertEqual(self.client.get("/api/avis/1-2026").json["references"][0]["numero"], "2.22.431")
        self.assertEqual(self.client.get("/api/avis/inconnu").status_code, 404)
        csv = self.client.get("/api/export.csv?annee=2025").data.decode("utf-8-sig")
        self.assertEqual(len(csv.strip().splitlines()), 3)
        self.assertEqual(self.client.get("/api/pdf/../../README.md").status_code, 404)
        self.assertEqual(self.client.get("/api/pdf/..%5C..%5CREADME.md").status_code, 404)
        self.assertEqual(self.client.get("/api/sante").json, {"avis": 3})

    def test_mots_surlignes(self):
        a = self.client.get("/api/avis?q=اقصاء").json["avis"][0]
        self.assertEqual(a["objet_trouve"], [["إقصاء", True], [" شركة", False]])  # hamza ignorée, texte d'origine gardé
        self.assertIsNone(a["passage"])
        a = self.client.get("/api/avis?q=الفسخ").json["avis"][0]
        self.assertEqual(a["passage"], [["ذكر كلمة ", False], ["الفسخ", True], [" هنا", False]])
        self.assertNotIn("passage", self.client.get("/api/avis").json["avis"][0])

    def test_corriger_le_sens(self):
        corriger = lambda i, **q: self.client.put(f"/api/avis/{i}/sens", **q)
        total = lambda q: self.client.get("/api/avis?" + q).json["total"]
        self.addCleanup(lambda: c.CORRECTIONS.unlink(missing_ok=True))
        self.assertEqual((total("verifier=1"), total("resultat=fondee")), (1, 1))
        self.assertEqual(self.client.get("/api/avis/2-2025").json["a_relire"], {"restants": 1, "prochain": {"id": "1-2026", "numero": "1/2026"}})
        self.client.get("/api/graphiques")
        r = corriger("1-2026", json={"resultat": "irrecevable"}).json
        self.assertEqual((r["resultat"], r["resultat_auto"], r["a_verifier"], bool(r["verifie_le"])), ("irrecevable", "fondee", False, True))
        self.assertEqual(r["a_relire"], {"restants": 0, "prochain": None})
        self.assertEqual((total("verifier=1"), total("resultat=fondee"), total("resultat=irrecevable")), (0, 0, 1))
        self.assertEqual(self.client.get("/api/statistiques").json["annee"]["2026"], {"irrecevable": 1})
        self.assertEqual(self.client.get("/api/graphiques").json[0]["lignes"][1]["valeurs"], [0, 0, 0, 1, 0])
        web._cache["mtime"] = None  # l'ETL a régénéré la table : la correction reste
        self.assertEqual(self.client.get("/api/avis/1-2026").json["resultat"], "irrecevable")
        self.assertEqual(len(self.client.get("/api/graphiques").json[0]["legende"]), 5)
        corriger("1-2026", json={"resultat": "partielle"})
        g = self.client.get("/api/graphiques").json[0]  # ce sens n'est dessiné que s'il est utilisé
        self.assertEqual((len(g["legende"]), g["lignes"][1]["valeurs"]), (6, [0, 0, 1, 0, 0, 0]))
        self.assertEqual(total("resultat=partielle"), 1)
        r = corriger("1-2026", json={"resultat": None}).json
        self.assertEqual((r["resultat"], r["a_verifier"], r["verifie_le"]), ("fondee", True, ""))
        # Demandes refusées
        self.assertEqual(corriger("1-2026", json={"resultat": "x"}).status_code, 400)
        self.assertEqual(corriger("1-2026", json={"resultat": ["fondee"]}).status_code, 400)
        self.assertEqual(corriger("1-2026", json={}).status_code, 400)
        self.assertEqual(corriger("inconnu", json={"resultat": "fondee"}).status_code, 404)
        self.assertEqual(corriger("1-2026", data={"resultat": "fondee"}).status_code, 415)  # formulaire d'un autre site
        # Fichier abîmé : le site continue, et rien n'est écrasé
        c.CORRECTIONS.write_text("{abîmé", encoding="utf-8")
        with self.assertLogs(web.app.logger, "ERROR"):
            self.assertEqual(self.client.get("/api/avis/1-2026").json["resultat"], "fondee")
            self.assertEqual(corriger("1-2026", json={"resultat": "irrecevable"}).status_code, 503)
        self.assertEqual(c.CORRECTIONS.read_text(encoding="utf-8"), "{abîmé")

    def test_avis_voisins(self):
        voisins = lambda i: [v and v["id"] for v in map(self.client.get("/api/avis/" + i).json.get, ("precedent", "suivant"))]
        self.assertEqual([voisins(i) for i in ("1-2026", "2-2025", "3-2025")],
                         [["2-2025", None], ["3-2025", "1-2026"], [None, "2-2025"]])

    def test_export_excel(self):
        r = self.client.get("/api/export.xlsx?annee=2025&l=ar")
        ws = load_workbook(io.BytesIO(r.data)).active
        self.assertTrue(ws.sheet_view.rightToLeft)
        self.assertEqual([c_.value for c_ in ws[1]][:3], ["رقم الرأي", "التاريخ", "الموضوع"])
        self.assertEqual([ws.cell(i, 1).value for i in (2, 3)], ["2/2025", "3/2025"])
        self.assertEqual((ws.max_row, ws["B2"].value.year, ws["A2"].hyperlink.target), (3, 2025, "http://localhost/avis/2-2025"))
        vide = self.client.get("/api/export.xlsx?annee=1999")
        self.assertEqual(load_workbook(io.BytesIO(vide.data)).active.max_row, 1)

    def test_statistiques(self):
        s = self.client.get("/api/statistiques").json
        self.assertEqual(s["annee"], {"2025": {"non_fondee": 2}, "2026": {"fondee": 1}})
        self.assertEqual(s["theme"]["cautionnement"], {"fondee": 1, "non_fondee": 1})
        self.assertEqual(s["texte"], {"2.22.431": 1})

    def test_graphiques(self):
        evolution, classement, sens, annees = self.client.get("/api/graphiques").json
        self.assertEqual(evolution["lignes"][0], {"nom": "2025", "requete": "annee=2025", "valeurs": [0, 2, 0, 0, 0]})
        self.assertEqual(classement["lignes"][0], {"nom": "Cautionnement et garanties", "requete": "theme=cautionnement", "valeurs": [2]})
        self.assertEqual(annees["colonnes"], ["2025", "2026"])
        # Le filtre porté par un point ouvre bien le nombre d'avis dessiné.
        for trace in sens["figure"]["data"]:
            for requete, n in trace["customdata"]:
                self.assertEqual(self.client.get("/api/avis?" + requete).json["total"], n)
        carte = annees["figure"]["data"][0]
        for requetes, valeurs in zip(carte["customdata"], carte["z"]):
            for requete, n in zip(requetes, valeurs):
                self.assertEqual(self.client.get("/api/avis?" + requete).json["total"], n)

    def test_similaires(self):
        df = web.donnees().copy()
        df["objet"] = ["حجز الضمان المؤقت لشركة", "مصادرة الضمان المؤقت", "La résiliation du marché"]
        ancien = web._cache["mots"]
        try:
            web._cache["mots"] = web.mots_significatifs(df)
            trouves = [x["id"] for x in web.similaires(df, df.objet.iloc[0], df.themes.iloc[0], sauf=df.index[0], minimum=0.3)]
            self.assertNotIn("1-2026", trouves)
            self.assertEqual(trouves[:1], ["2-2025"])
        finally:
            web._cache["mots"] = ancien

    def test_analyse(self):
        def envoyer(contenu):
            return self.client.post("/api/analyse", data={"fichier": (io.BytesIO(contenu), "avis")})

        tampon = io.BytesIO()
        Image.new("RGB", (400, 300), "white").save(tampon, "PNG")
        lu = """المملكة المغربية
الرأي رقم 213/2026
بشأن مصادرة الضمان المؤقت
اللجنة الوطنية للطلبيات العمومية
بناء على شكاية شركة"""
        with mock.patch.object(document, "ocr_images", return_value=lu):
            r = envoyer(tampon.getvalue())
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.json["themes"], r.json["origine_themes"]), (["cautionnement"], "objet"))
        self.assertEqual(r.json["objet"], "بشأن مصادرة الضمان المؤقت")
        self.assertNotIn("avis_connu", r.json)
        with mock.patch.object(document, "ocr_images", return_value=lu.replace("213/2026", "2026/1")):
            r = envoyer(tampon.getvalue())  # numéro lu à l'envers par l'OCR
        self.assertEqual((r.json["avis_connu"]["id"], r.json["origine_themes"]), ("1-2026", "base"))
        with mock.patch.object(document, "ocr_images", return_value=" "):
            self.assertIn("Aucun texte lisible", envoyer(tampon.getvalue()).json["erreur"])
        self.assertEqual(envoyer(b"").status_code, 400)
        self.assertEqual(envoyer(b"MZ pas une image").status_code, 422)
        self.assertEqual(envoyer(b"%PDF-1.7 abime").status_code, 422)
        self.assertEqual(envoyer(b"0" * (22 * 1024 * 1024)).status_code, 413)
        self.assertEqual(self.client.get("/api/analyse").status_code, 404)

    def test_interface(self):
        ancien = web.INTERFACE
        try:
            web.INTERFACE = c.GOLD / "absent"
            self.assertEqual(self.client.get("/").status_code, 503)
            web.INTERFACE = c.GOLD
            (c.GOLD / "index.html").write_text("ok", encoding="utf-8")
            for adresse in ("/", "/avis/1-2026", "/../secret"):  # routes React : toujours index.html
                with self.client.get(adresse) as r:
                    self.assertEqual(r.data, b"ok")
            self.assertEqual(self.client.get("/api/inconnu").status_code, 404)
            r = self.client.get("/assets/ancien.js")  # jamais index.html à la place d'un script
            self.assertEqual((r.status_code, r.headers["X-Content-Type-Options"]), (404, "nosniff"))
        finally:
            web.INTERFACE = ancien


if __name__ == "__main__":
    unittest.main()
