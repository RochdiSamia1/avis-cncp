"""API des avis CNCP + diffusion de l'interface React compilée. Ne lit que la couche GOLD.

Usage : python -m backend.app   puis ouvrir http://127.0.0.1:5000
"""
import io
import math
import os
import re
import threading

import pandas as pd
from flask import Flask, Response, abort, jsonify, request, send_file, send_from_directory
from openpyxl import Workbook
from openpyxl.styles import Font
from werkzeug.exceptions import HTTPException
from werkzeug.utils import safe_join

from backend import graphiques
from backend.traductions import LANGUES, themes as noms_themes, tr
from pipeline import config as c, corrections, document
from pipeline.classeur import feuille
from pipeline.silver import textes_juridiques
from pipeline.texte import motif_recherche, numeros, passage, recherche, surligner

INTERFACE = c.RACINE / "frontend" / "dist"
app = Flask(__name__, static_folder=None)
app.json.ensure_ascii = False
app.json.sort_keys = False
PAR_PAGE = 20
TAILLES_PAGE = (10, 20, 50)
TAILLE_MAX_MO = 20
app.config["MAX_CONTENT_LENGTH"] = (TAILLE_MAX_MO + 1) * 1024 * 1024  # + 1 : enveloppe de l'envoi
_analyse_en_cours = threading.Lock()
FACETTES = {"annee": "annee", "theme": "themes", "resultat": "resultat", "langue": "langue", "texte": "references"}
_cache = {"mtime": None, "corrections": None}


def langue_site():
    """Langue de l'interface (?l=ar). À ne pas confondre avec le filtre « langue » des avis."""
    langue = request.args.get("l", "fr")
    return langue if langue in LANGUES else "fr"


def refuser(statut, cle, **valeurs):
    abort(statut, tr(cle, langue_site(), **valeurs))


def donnees():
    """Table gold en mémoire, rechargée si l'ETL l'a régénérée."""
    chemin = c.GOLD / "avis.parquet"
    if not chemin.exists():
        refuser(503, "donnees_absentes")
    mtime = chemin.stat().st_mtime
    if _cache["mtime"] != mtime:
        df = pd.read_parquet(chemin)
        df["annee"] = df.annee.astype(str)
        for col in ("themes", "references"):
            df[col] = df[col].map(list)
        df["_objet"] = (df.numero + " " + df.objet).map(recherche)
        df["_tout"] = df._objet + " " + (df.conclusion + " " + df.texte).map(recherche)
        _cache.update(auto=df, mtime=mtime, mots=mots_significatifs(df), corrections=None)
    version = c.CORRECTIONS.stat().st_mtime_ns if c.CORRECTIONS.exists() else 0
    if _cache["corrections"] != version:
        try:
            verifies = corrections.lire()
        except (OSError, ValueError):
            app.logger.exception("Corrections illisibles : seul le sens automatique est affiché")
            verifies = {}
        _cache.update(df=corrections.appliquer(_cache["auto"], verifies), graphiques={}, corrections=version)
    return _cache["df"]


def mots_objet(objet):
    return {m for m in re.findall(r"\w{4,}", recherche(objet)) if not m.isdigit()}


def mots_significatifs(df):
    """Mots de chaque objet et leur poids : plus un mot est rare, plus il compte pour rapprocher deux avis."""
    mots = df.objet.map(mots_objet)
    poids = {m: math.log(len(df) / n) for m, n in mots.explode().value_counts().items()}
    return mots, poids


def similaires(df, objet, themes, sauf=None, nombre=5, minimum=1):
    """Avis dont l'objet partage le plus de mots rares avec celui-ci, avec un bonus par thème commun."""
    mots, poids = _cache["mots"]
    ici = mots_objet(objet)
    score = mots.map(lambda m: sum(poids[x] for x in m & ici) / (1 + len(m | ici)) ** 0.5)
    score += df.themes.map(lambda t: 0.3 * len(set(t) & set(themes)))
    if sauf is not None:
        score = score.drop(sauf)
    score = score.sort_values(ascending=False, kind="stable").head(nombre)
    return [resume(x) for x in df.loc[score[score > minimum].index].itertuples()]


def masque_facette(df, nom, valeurs):
    col = df[FACETTES[nom]]
    if nom in ("theme", "texte"):
        voulu = set(valeurs)
        return col.map(lambda x: bool(voulu & set(x))).astype(bool)
    return col.isin(valeurs)


def filtrer(df, args):
    """Renvoie (résultats, comptes). Chaque compte ignore sa propre facette, pour permettre le multi-choix."""
    base = pd.Series(True, index=df.index)
    termes = recherche(args.get("q", "")).split()
    champ = df._objet if args.get("champ") == "objet" else df._tout
    for t in termes:
        base &= champ.str.contains(t, regex=False)
    if args.get("verifier") == "1":
        base &= df.a_verifier & df.fichier.ne("")  # sans PDF, il n'y a rien à relire
    choisis = {n: args.getlist(n) for n in FACETTES}
    masques = {n: masque_facette(df, n, v) for n, v in choisis.items() if v}

    comptes = {}
    for n, col in FACETTES.items():
        m = base.copy()
        for autre, masque in masques.items():
            if autre != n:
                m &= masque
        comptes[n] = {str(k): int(v) for k, v in df.loc[m, col].explode().dropna().value_counts().items()}
    for masque in masques.values():
        base &= masque
    res = df[base]

    tri = args.get("tri", "")
    if tri == "ancien":
        res = res.sort_values("date", kind="stable")
    elif termes and tri != "recent":  # pertinence : les mots trouvés dans l'objet d'abord
        score = res._objet.map(lambda o: sum(t in o for t in termes))
        res = res.assign(_s=score).sort_values(["_s", "date"], ascending=False, kind="stable")
    return res, comptes


def liens_lois(numeros):
    lois = textes_juridiques()
    return [{"numero": n, "fichier": lois.get(n, "")} for n in numeros]


def resume(a):
    return {"id": a.avis_id, "numero": a.numero, "date": a.date.strftime("%d/%m/%Y"), "objet": a.objet,
            "themes": a.themes, "resultat": a.resultat, "a_verifier": bool(a.a_verifier),
            "pdf": a.fichier, "conclusion": a.conclusion[:320]}


def resume_trouve(a, motif):
    """Résumé d'un résultat de recherche : mots surlignés dans l'objet et passage où ils apparaissent."""
    dans = passage(a.conclusion, motif) or passage(a.texte, motif)
    return resume(a) | {"objet_trouve": surligner(a.objet, motif), "passage": dans}


@app.after_request
def securite(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "SAMEORIGIN"  # le site affiche ses propres PDF dans un cadre
    r.headers["Referrer-Policy"] = "same-origin"
    return r


@app.errorhandler(HTTPException)
def erreur(e):
    if e.code == 413:
        return jsonify(erreur=tr("trop_lourd", langue_site(), n=TAILLE_MAX_MO)), 413
    return jsonify(erreur=e.description), e.code


@app.get("/")
@app.get("/<path:nom>")
def interface(nom="index.html"):
    """Fichiers produits par « npm run build ». Les autres adresses (/avis/…) sont gérées par React."""
    if nom.startswith("api/"):
        refuser(404, "adresse_inconnue")
    if not (INTERFACE / "index.html").exists():
        abort(503, "Interface non compilée : lancez « npm run build » dans frontend/.")
    fichier = safe_join(str(INTERFACE), nom)
    duree = 31536000 if nom.startswith("assets/") else None  # Vite change leur nom à chaque modification
    trouve = fichier and os.path.isfile(fichier)
    if not trouve and nom.startswith("assets/"):
        refuser(404, "adresse_inconnue")
    return send_from_directory(INTERFACE, nom if trouve else "index.html", max_age=duree)


@app.get("/api/sante")
def sante():
    return jsonify(avis=len(donnees()))


@app.get("/api/options")
def options():
    l, df, fichiers = langue_site(), donnees(), textes_juridiques()
    return jsonify(themes=noms_themes(l), themes_ar=noms_themes("ar"),
                   textes={n: f"{tr(f.split('_')[0], l)} {n}" for n, f in fichiers.items()}, fichiers_textes=fichiers,
                   langues={"ar": tr("lang_ar", l), "fr": tr("lang_fr", l)}, annees=sorted(df.annee.unique()),
                   avis=len(df), avis_avec_pdf=int((df.fichier != "").sum()))


@app.get("/api/statistiques")
def statistiques():
    """Nombre d'avis par sens, pour chaque année et chaque thème : {"annee": {"2026": {"fondee": 12, …}}}."""
    df = donnees()

    def croiser(col):
        t = df[[col, "resultat"]].explode(col).groupby([col, "resultat"]).size()
        out = {}
        for (cle, sens), n in t.items():
            out.setdefault(cle, {})[sens] = int(n)
        return out

    textes = df.references.explode().value_counts()
    return jsonify(annee=croiser("annee"), theme=croiser("themes"),
                   resultat={k: int(v) for k, v in df.resultat.value_counts().items()},
                   texte={k: int(v) for k, v in textes.items()},
                   derniers=[resume(a) for a in df.head(5).itertuples()])


@app.get("/api/graphiques")
def dessins():
    """Graphiques Plotly du tableau de bord, avec leurs chiffres. Recalculés seulement si les données changent."""
    df = donnees()
    dessins, langue = _cache["graphiques"], langue_site()
    if langue not in dessins:
        dessins[langue] = graphiques.tous(df, langue)
    return jsonify(dessins[langue])


@app.get("/api/avis")
def liste():
    df = donnees()
    res, comptes = filtrer(df, request.args)
    page = max(1, request.args.get("page", 1, type=int))
    par = request.args.get("par", PAR_PAGE, type=int)
    par = par if par in TAILLES_PAGE else PAR_PAGE
    lot = res.iloc[(page - 1) * par: page * par]
    termes = recherche(request.args.get("q", "")).split()
    if termes:
        motif = motif_recherche(termes)
        lignes = [resume_trouve(a, motif) for a in lot.itertuples()]
    else:
        lignes = [resume(a) for a in lot.itertuples()]
    return jsonify(total=len(res), ensemble=len(df), page=page, par=par, pages=-(-len(res) // par),
                   comptes=comptes, avis=lignes)


def trouver(df, avis_id):
    ligne = df[df.avis_id == avis_id]
    if ligne.empty:
        refuser(404, "avis_inconnu")
    return next(ligne.itertuples())


@app.put("/api/avis/<avis_id>/sens")
def corriger(avis_id):
    """Une personne confirme ou corrige le sens : {"resultat": "fondee"} ; null revient à la lecture automatique."""
    # get_json refuse ce qui n'est pas du JSON : un autre site ne peut donc pas envoyer de correction par un formulaire.
    corps = request.get_json()
    resultat = corps.get("resultat", "") if isinstance(corps, dict) else ""
    if resultat is not None and resultat not in list(c.RESULTATS):
        refuser(400, "sens_inconnu")
    a = trouver(donnees(), avis_id)
    try:
        corrections.enregistrer(avis_id, a.numero, a.resultat_auto, resultat)
    except (OSError, ValueError):
        app.logger.exception("Correction non enregistrée")
        refuser(503, "correction_echec")
    return detail(avis_id)


@app.get("/api/avis/<avis_id>")
def detail(avis_id):
    df = donnees()
    a = trouver(df, avis_id)
    rang = df.index.get_loc(a.Index)  # la table va du plus récent au plus ancien

    def voisin(i):
        return {"id": df.avis_id.iat[i], "numero": df.numero.iat[i]} if 0 <= i < len(df) else None

    douteux = [i for i, oui in enumerate(df.a_verifier & df.fichier.ne("")) if oui and i != rang]
    prochain = next((i for i in douteux if i > rang), douteux[0] if douteux else -1)

    return jsonify(resume(a) | {"resultat_auto": a.resultat_auto, "verifie_le": a.verifie_le,
                                "a_relire": {"restants": len(douteux), "prochain": voisin(prochain)},
                                "conclusion": a.conclusion, "texte": a.texte, "source_texte": a.source_texte,
                                "pages": None if pd.isna(a.pages) else int(a.pages),
                                "references": liens_lois(a.references),
                                "precedent": voisin(rang + 1), "suivant": voisin(rang - 1),
                                "similaires": similaires(df, a.objet, a.themes, sauf=a.Index)})


def avis_connu(df, texte, objet):
    """Avis de la base identique au document : même numéro en tête ET objet proche, car l'OCR peut mal lire un chiffre."""
    ici, vus = mots_objet(objet), document.numeros_tete(texte)
    if not ici or not vus:
        return None
    for a in df.itertuples():
        mots = mots_objet(a.objet) if vus & set(numeros(a.numero)) else set()
        if mots and len(mots & ici) / len(mots | ici) >= 0.3:
            return a
    return None


@app.post("/api/analyse")
def analyse():
    """Thèmes et sens d'un PDF ou d'une image envoyés par l'utilisateur. Le fichier n'est pas conservé."""
    fichier = request.files.get("fichier")
    contenu = fichier.read() if fichier else b""
    if not contenu:
        refuser(400, "fichier_absent")
    if not _analyse_en_cours.acquire(timeout=60):  # l'OCR occupe le processeur : un document à la fois
        refuser(503, "analyse_occupee")
    try:
        r = document.analyser(contenu)
    except document.DocumentInvalide as e:
        refuser(422, e.code, **e.valeurs)
    except Exception:
        app.logger.exception("Analyse impossible")
        refuser(500, "analyse_echec")
    finally:
        _analyse_en_cours.release()
    r["references"] = liens_lois(r["references"])
    df = donnees()
    connu = avis_connu(df, r["texte"], r["objet"])
    if connu:  # l'index officiel est plus sûr que la lecture automatique
        r |= {"themes": connu.themes, "origine_themes": "base", "avis_connu": resume(connu),
              "mots": document.mots_reperes(connu.objet, connu.themes)}
    proches = similaires(df, r["objet"], r["themes"], sauf=connu.Index if connu else None) if r["objet"] else []
    return jsonify(r | {"similaires": proches})


def tableau_export(l):
    """Avis choisis par les filtres, avec des colonnes et des libellés dans la langue du site."""
    res, _ = filtrer(donnees(), request.args)
    noms = noms_themes(l)
    return res, pd.DataFrame({
        tr("csv_numero", l): res.numero, tr("csv_date", l): res.date, tr("csv_objet", l): res.objet,
        tr("csv_themes", l): res.themes.map(lambda x: " ; ".join(noms.get(t, t) for t in x)),
        tr("csv_sens", l): res.resultat.map(lambda s: tr(s, l)), tr("csv_verifier", l): res.a_verifier.map({True: tr("oui", l), False: ""}),
        tr("csv_conclusion", l): res.conclusion, tr("csv_textes", l): res.references.map(" ; ".join), "PDF": res.fichier})


@app.get("/api/export.csv")
def export_csv():
    _, out = tableau_export(langue_site())
    tampon = io.StringIO()
    out.to_csv(tampon, index=False, sep=";", date_format="%d/%m/%Y")  # « ; » : séparateur attendu par Excel en français
    return Response("\ufeff" + tampon.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=avis_cncp.csv"})


@app.get("/api/export.xlsx")
def export_excel():
    l = langue_site()
    res, out = tableau_export(l)
    wb = Workbook()
    wb.remove(wb.active)
    largeurs = (14, 12, 60, 34, 26, 11, 90, 20, 30)
    ws = feuille(wb, tr("avis", l), list(zip(out.columns, largeurs)), out.itertuples(index=False, name=None))
    ws.sheet_view.rightToLeft = l == "ar"
    for ligne, avis_id in enumerate(res.avis_id, 2):
        ws.cell(ligne, 2).number_format = "dd/mm/yyyy"
        numero = ws.cell(ligne, 1)
        numero.hyperlink = f"{request.host_url}avis/{avis_id}"
        numero.font = Font(color="1757AC", underline="single")
    tampon = io.BytesIO()
    wb.save(tampon)
    tampon.seek(0)
    return send_file(tampon, as_attachment=True, download_name="avis_cncp.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.get("/api/pdf/<path:nom>")
def pdf(nom):
    return send_from_directory(c.PDF_AVIS, nom)


@app.get("/api/loi/<path:nom>")
def loi(nom):
    return send_from_directory(c.PDF_LOIS, nom)


if __name__ == "__main__":
    from waitress import serve
    # 127.0.0.1 : accessible depuis cet ordinateur seulement. Docker définit HOTE=0.0.0.0 dans le conteneur.
    hote = os.environ.get("HOTE", "127.0.0.1")
    if hote == "127.0.0.1":
        print("Application : http://127.0.0.1:5000   (Ctrl+C pour arrêter)", flush=True)
    serve(app, host=hote, port=5000)
