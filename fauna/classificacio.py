"""D'on és cada espècie, quan és al delta de l'Ebre si viu en grup (RF-34) i quins hàbits té (RF-45). Surt de scripts/classifica_fauna.py."""
import csv
from pathlib import Path

FITXER = Path(__file__).resolve().parent.parent / "dades" / "classificacio.csv"
CAMPS = ("especie", "origen", "presencia", "social", "cria", "activitat", "on_menja")


def carrega_classificacio(cami=FITXER):
    """{espècie: {"origen", "presencia"...}}, amb tots els CAMPS. El que no se sap és ""."""
    with cami.open(encoding="utf-8", newline="") as fitxer:
        return {fila.pop("especie"): fila for fila in csv.DictReader(fitxer)}
