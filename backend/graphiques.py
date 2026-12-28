"""Graphiques du tableau de bord : calculés avec pandas, dessinés avec Plotly, affichés par React.

Chaque point porte dans `customdata` les filtres de la recherche à ouvrir au clic (« theme=exclusion&annee=2026 »).
"""
import json
import textwrap

import pandas as pd
import plotly.graph_objects as go

from backend.traductions import themes as noms_themes, tr

# Mêmes ordre et couleurs que frontend/src/sens.js et style.css.
SENS = {"consultatif": "#257de0", "non_fondee": "#f47230", "partielle": "#8e5bd0", "fondee": "#00b894", "irrecevable": "#f2a600", "non_determine": "#9aa3ad"}
BLEU, ENCRE, TRAIT = "#466b99", "#222222", "#d7dce2"
DEGRADE = [[0, "#f3f6fa"], [0.5, "#769ac8"], [1, "#2f4a6d"]]


def _coupe(nom):
    return "<br>".join(textwrap.wrap(nom, 30))


def _figure(traces, hauteur, **options):
    fig = go.Figure(traces)
    fig.update_layout(
        template=None, height=hauteur, margin=dict(l=8, r=16, t=8, b=8), dragmode=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=", ",
        font=dict(family="Roboto Condensed, Cairo, Arial Narrow, sans-serif", size=13.5, color=ENCRE),
        hoverlabel=dict(bgcolor="white", bordercolor=TRAIT, font=dict(size=13.5, color=ENCRE)), showlegend=False)
    fig.update_layout(**options)
    fig.update_xaxes(automargin=True, fixedrange=True, zeroline=False)
    fig.update_yaxes(automargin=True, fixedrange=True, zeroline=False)
    return fig


def sens_utiles(df):
    """« partielle » n'est choisi qu'à la main : il n'est dessiné que si un avis l'a reçu."""
    return {s: couleur for s, couleur in SENS.items() if s != "partielle" or (df.resultat == s).any()}


def _graphique(cle, l, fig, tableau, filtre, legende=(), **valeurs):
    """`tableau` : les mêmes chiffres, pour « Voir les chiffres » et les lecteurs d'écran."""
    noms = noms_themes(l) if filtre == "theme" else {}
    return {"cle": cle, "titre": tr(cle, l), "note": tr(cle + "_note", l, **valeurs),
            "legende": [{"nom": tr(s, l), "couleur": x} for s, x in dict(legende).items()],
            "figure": json.loads(fig.to_json()), "colonnes": [str(x) for x in tableau.columns],
            "lignes": [{"nom": noms.get(k, k), "requete": f"{filtre}={k}", "valeurs": [int(v) for v in ligne]}
                       for k, ligne in zip(tableau.index, tableau.to_numpy())]}


def evolution(df, l):
    sens = sens_utiles(df)
    t = pd.crosstab(df.annee, df.resultat).reindex(columns=list(sens), fill_value=0)
    fig = _figure([
        go.Scatter(x=list(t.index), y=t[s].tolist(), name=tr(s, l), mode="lines+markers",
                   line=dict(color=couleur, width=2.5), marker=dict(size=7, line=dict(color="white", width=1.5)),
                   customdata=[f"annee={a}" for a in t.index], hovertemplate="%{y}", cliponaxis=False)
        for s, couleur in sens.items()], 370, hovermode="x unified")
    fig.update_xaxes(type="category", showgrid=False, linecolor=TRAIT)
    fig.update_yaxes(gridcolor=TRAIT, rangemode="tozero")
    t.columns = [tr(s, l) for s in t.columns]
    return _graphique("g_evolution", l, fig, t, "annee", legende=sens, date=f"{df.date.max():%d/%m/%Y}")


def classement(themes, noms, l):
    n = themes.themes.value_counts()
    fig = _figure(go.Bar(
        x=n.tolist(), y=[noms[k] for k in n.index], orientation="h", marker=dict(color=BLEU, cornerradius=4),
        text=n.tolist(), textposition="outside", cliponaxis=False, customdata=[f"theme={k}" for k in n.index],
        hovertemplate=tr("n_avis", l, n="%{x}") + "<extra></extra>"), 440, bargap=0.35, hovermode="y")
    fig.update_layout(margin_r=36)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(autorange="reversed", ticklabelstandoff=8, ticks="")
    return _graphique("g_themes", l, fig, n.to_frame(tr("avis", l)), "theme")


def sens_par_theme(themes, ordre, noms, l):
    sens = sens_utiles(themes)
    t = pd.crosstab(themes.themes, themes.resultat).reindex(index=ordre, columns=list(sens), fill_value=0)
    detail = ": <b>%{x:.0f} %</b> (" + tr("n_avis", l, n="%{customdata[1]}") + ")<extra></extra>"
    fig = _figure([
        go.Bar(x=t[s].tolist(), y=[noms[k] for k in ordre], name=tr(s, l), orientation="h",
               marker=dict(color=couleur, line=dict(color="white", width=1.5)),
               customdata=[[f"theme={k}&resultat={s}", n] for k, n in t[s].items()],
               hovertemplate="%{y}<br>" + tr(s, l) + detail)
        for s, couleur in sens.items()], 450, barmode="stack", barnorm="percent", bargap=0.35)
    fig.update_xaxes(ticksuffix=" %", showgrid=False, tickvals=[0, 25, 50, 75, 100], range=[0, 100])
    fig.update_yaxes(autorange="reversed", ticklabelstandoff=8, ticks="")
    t.columns = [tr(s, l) for s in t.columns]
    return _graphique("g_sens", l, fig, t, "theme", legende=sens)


def themes_par_annee(themes, ordre, noms, l):
    t = pd.crosstab(themes.themes, themes.annee).reindex(index=ordre)
    fig = _figure(go.Heatmap(
        z=t.to_numpy().tolist(), x=list(t.columns), y=[noms[k] for k in ordre],
        colorscale=DEGRADE, showscale=False, xgap=2, ygap=2, texttemplate="%{z}",
        customdata=[[f"theme={k}&annee={a}" for a in t.columns] for k in ordre],
        hovertemplate="%{y}<br>%{x}<br><b>" + tr("n_avis", l, n="%{z}") + "</b><extra></extra>"), 480)
    fig.update_xaxes(type="category", side="top", showgrid=False, ticks="")
    fig.update_yaxes(autorange="reversed", showgrid=False, ticklabelstandoff=8, ticks="")
    return _graphique("g_annees", l, fig, t, "theme")


def tous(df, l="fr"):
    themes = df[["annee", "resultat", "themes"]].explode("themes", ignore_index=True)
    ordre = list(themes.themes.value_counts().index)
    noms = {k: _coupe(v) for k, v in noms_themes(l).items()}
    return [evolution(df, l), classement(themes, noms, l), sens_par_theme(themes, ordre, noms, l), themes_par_annee(themes, ordre, noms, l)]
