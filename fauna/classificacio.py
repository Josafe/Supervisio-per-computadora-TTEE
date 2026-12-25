"""D'on és cada espècie, quan és al delta de l'Ebre i si viu en grup (RF-34). Surt de scripts/classifica_fauna.py."""
import csv
from pathlib import Path

FITXER = Path(__file__).resolve().parent.parent / "dades" / "classificacio.csv"
CAMPS = ("especie", "origen", "presencia", "social", "cria")


def carrega_classificacio(cami=FITXER):
    """{espècie: {"origen", "presencia", "social", "cria"}}. El que no se sap és ""."""
    with cami.open(encoding="utf-8", newline="") as fitxer:
        return {fila.pop("especie"): fila for fila in csv.DictReader(fitxer)}
