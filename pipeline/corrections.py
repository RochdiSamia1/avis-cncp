"""Sens des avis vérifiés par une personne sur le site. Ils remplacent la lecture automatique et survivent à l'ETL.

Le fichier est une source : avis.parquet garde le sens automatique, et les corrections sont appliquées à la lecture.
{"201-2026": {"numero": "201/2026", "resultat": "fondee", "automatique": "non_fondee", "date": "2026-12-28"}}
"""
import json
import os
import threading
from datetime import date

from . import config as c

_verrou = threading.Lock()


def lire():
    """Corrections enregistrées. Lève ValueError si le fichier est abîmé."""
    if not c.CORRECTIONS.exists():
        return {}
    lu = json.loads(c.CORRECTIONS.read_text(encoding="utf-8"))
    if not isinstance(lu, dict) or not all(isinstance(x, dict) and x.get("resultat") in c.RESULTATS for x in lu.values()):
        raise ValueError(f"Contenu inattendu dans {c.CORRECTIONS}")
    return lu


def enregistrer(avis_id, numero, automatique, resultat):
    """Garde le sens choisi par une personne ; `resultat` None annule la correction."""
    with _verrou:
        toutes = lire()  # un fichier abîmé n'est jamais écrasé
        toutes.pop(avis_id, None)
        if resultat:
            toutes[avis_id] = {"numero": numero, "resultat": resultat, "automatique": automatique,
                               "date": date.today().isoformat()}
        c.CORRECTIONS.parent.mkdir(parents=True, exist_ok=True)
        provisoire = c.CORRECTIONS.with_suffix(".tmp")
        provisoire.write_text(json.dumps(toutes, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(provisoire, c.CORRECTIONS)  # en une fois : pas de fichier à moitié écrit


def appliquer(df, corrections):
    """Copie de la table avec les sens vérifiés, plus les colonnes resultat_auto et verifie_le ('' si non vérifié)."""
    df = df.copy(deep=False)
    df["resultat_auto"] = df.resultat
    df["verifie_le"] = [corrections.get(i, {}).get("date", "") for i in df.avis_id]
    df["resultat"] = [corrections[i]["resultat"] if i in corrections else r for i, r in zip(df.avis_id, df.resultat)]
    df["a_verifier"] = df.a_verifier & ~df.avis_id.isin(list(corrections))
    return df
