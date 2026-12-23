"""Posa a la base de dades resultats que ja han fet revisa.py o revisa_video.py, amb el seu repàs.

Els retalls es queden on són, dins de resultats/. Una carpeta no s'importa dues vegades.

Ús: .venv/Scripts/python scripts/importa.py [CARPETA ...]
Sense carpetes, importa totes les de resultats/ que encara no hi siguin.
"""
import argparse
import sys
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.basedades import BaseDades  # noqa: E402
from fauna.importa import JaHiEs, importa  # noqa: E402


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("carpetes", type=Path, nargs="*")
    carpetes = opcions.parse_args().carpetes
    resultats = ARREL / "resultats"
    totes = carpetes or sorted(t.parent for t in resultats.glob("*/taula.csv"))
    bd, malament = BaseDades(resultats / "fauna.db"), 0
    for carpeta in totes:
        try:
            print(f"{carpeta.name}: {importa(bd, carpeta, resultats)} objectes")
        except JaHiEs:
            print(f"{carpeta.name}: ja hi era")
        except (OSError, ValueError, KeyError) as error:
            malament += 1
            print(f"{carpeta.name}: no s'ha pogut importar: {error}", file=sys.stderr)
    sys.exit(1 if malament else 0)


if __name__ == "__main__":
    main()
