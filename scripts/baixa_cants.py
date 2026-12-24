"""Baixa els cants de prova de dades/cants.csv i dades/cants_ocells.csv a imatges/cants.

Són gravacions d'iNaturalist amb llicència CC BY o CC0, fetes a partir de l'abril de 2026: BirdNET+ 3.0.1 es va
entrenar amb gravacions de fins al 17 de març de 2026, i no les pot haver sentit mai. Només biblioteca estàndard.

Ús: python scripts/baixa_cants.py
"""
import csv
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
CANTS = ARREL / "imatges" / "cants"
MIDA_MAXIMA = 30_000_000


def baixa(cant):
    desti = CANTS / cant["fitxer"]
    if desti.exists():
        return True
    desti.parent.mkdir(parents=True, exist_ok=True)
    for intent in range(3):
        try:
            with urllib.request.urlopen(cant["url"], timeout=60) as resposta:
                contingut = resposta.read(MIDA_MAXIMA + 1)
            if len(contingut) > MIDA_MAXIMA:
                return False
            desti.write_bytes(contingut)
            return True
        except OSError:
            time.sleep(2 ** intent)
    return False


def main():
    cants = []
    for nom in ("cants.csv", "cants_ocells.csv"):
        with (ARREL / "dades" / nom).open(encoding="utf-8", newline="") as fitxer:
            cants += csv.DictReader(fitxer)
    with ThreadPoolExecutor(max_workers=4) as fils:
        correctes = list(fils.map(baixa, cants))
    print(f"{sum(correctes)} cants de {len(cants)}")


if __name__ == "__main__":
    main()
