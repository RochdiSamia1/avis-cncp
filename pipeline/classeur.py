"""Classeur Excel lisible, produit par la couche GOLD pour les personnes qui n'utilisent pas l'application."""
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import config as c

_ENTETE = PatternFill("solid", fgColor="1757AC")


def feuille(wb, titre, colonnes, lignes):
    """colonnes : [(nom, largeur)]. Les textes arabes sont alignés à droite."""
    ws = wb.create_sheet(titre)
    ws.append([n for n, _ in colonnes])
    for i, (_, largeur) in enumerate(colonnes, 1):
        cell = ws.cell(1, i)
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), _ENTETE
        cell.alignment = Alignment(vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = largeur
    for ligne in lignes:
        ws.append([ILLEGAL_CHARACTERS_RE.sub("", v) if isinstance(v, str) else v for v in ligne])
        for cell in ws[ws.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # jamais de formule, même si le texte commence par « = »
                arabe = any("\u0621" <= x <= "\u064a" for x in cell.value[:80])
                cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="right" if arabe else "left",
                                           readingOrder=2 if arabe else 1)
            else:
                cell.alignment = Alignment(vertical="top", horizontal="left")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def ecrire_classeur(avis, qualite, chemin):
    noms = {k: v[0] for k, v in c.THEMES.items()} | {c.THEME_DEFAUT[0]: c.THEME_DEFAUT[1]}
    wb = Workbook()
    wb.remove(wb.active)

    ws = feuille(wb, "Avis", [("N° avis", 16), ("Date", 12), ("Objet", 60), ("Thèmes", 34), ("Sens de l'avis", 30),
                              ("À vérifier", 11), ("Conclusion de la Commission", 90), ("Textes cités", 16), ("PDF", 30)],
                 [(a.numero, a.date.to_pydatetime(), a.objet, "\n".join(noms[t] for t in a.themes), c.RESULTATS[a.resultat],
                   "oui" if a.a_verifier else "", a.conclusion.replace("\n", " "), "\n".join(a.references), a.fichier)
                  for a in avis.itertuples()])
    for ligne in range(2, ws.max_row + 1):
        ws.cell(ligne, 2).number_format = "dd/mm/yyyy"
        pdf = ws.cell(ligne, 9)
        if pdf.value:
            pdf.hyperlink = f"../1_sources/avis_pdf/{pdf.value}"
            pdf.font = Font(color="1757AC", underline="single")

    sens = list(c.RESULTATS)
    croise = avis.groupby(["annee", "resultat"]).size().unstack(fill_value=0).reindex(columns=sens, fill_value=0)
    feuille(wb, "Par année", [("Année", 10), ("Total", 10)] + [(c.RESULTATS[s], 26) for s in sens],
             [(int(an), int(l.sum()), *map(int, l)) for an, l in croise.iterrows()])
    themes = avis.explode("themes").groupby(["themes", "resultat"]).size().unstack(fill_value=0)
    themes = themes.reindex(columns=sens, fill_value=0)
    themes = themes.loc[themes.sum(axis=1).sort_values(ascending=False).index]
    feuille(wb, "Par thème", [("Thème (un avis peut en avoir plusieurs)", 44), ("Total", 10)] + [(c.RESULTATS[s], 26) for s in sens],
             [(noms[t], int(l.sum()), *map(int, l)) for t, l in themes.iterrows()])

    controles = [("Avis sans PDF", x) for x in qualite["sans_pdf"]]
    controles += [("PDF rattaché à aucun avis", x) for x in qualite["pdf_non_rattaches"]]
    controles += [("Même PDF sous deux numéros", " = ".join(x)) for x in qualite["pdf_identiques"]]
    controles += [("Numéro du PDF différent", x) for x in qualite["numeros_differents"]]
    controles += [("Sens vérifié par une personne", x) for x in qualite["verifies"]]
    feuille(wb, "Contrôles", [("Contrôle", 32), ("Détail", 90)], controles)
    wb.save(chemin)
