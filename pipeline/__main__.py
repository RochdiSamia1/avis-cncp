"""Lance l'ETL médaillon :  python -m pipeline [bronze|silver|gold ...] [--sans-ocr]"""
import argparse
import importlib
import sys
import time

COUCHES = ["bronze", "silver", "gold"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m pipeline", description=__doc__)
    ap.add_argument("couches", nargs="*", help="par défaut : les trois couches")
    ap.add_argument("--sans-ocr", action="store_true", help="ne lit pas les nouveaux PDF par OCR")
    a = ap.parse_args()
    if set(a.couches) - set(COUCHES):
        ap.error(f"couches possibles : {', '.join(COUCHES)}")
    for nom in COUCHES:
        if not a.couches or nom in a.couches:
            debut = time.time()
            module = importlib.import_module(f"pipeline.{nom}")
            module.executer(ocr=not a.sans_ocr) if nom == "bronze" else module.executer()
            print(f"  {nom} terminé en {time.time() - debut:.0f} s", flush=True)


if __name__ == "__main__":
    main()
