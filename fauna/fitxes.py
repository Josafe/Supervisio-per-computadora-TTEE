"""La fitxa de cada espècie: com és, on viu, què menja i una foto (RF-35). La fa scripts/fa_fitxes.py."""
import csv
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
FITXER = ARREL / "dades" / "fitxes.csv"
FOTOS = ARREL / "imatges" / "fitxes"
# llargada en centímetres i pes en grams. menu: què menja, en poques paraules. article i revisio: d'on surt el text.
CAMPS = ("especie", "resum", "com_es", "on_viu", "menja", "cria", "llargada", "pes", "menu", "conservacio", "article", "revisio",
         "foto", "foto_autor", "foto_llicencia", "foto_pagina")
# Fins a quants grams. Un pit-roig, una merla, una gavina i un bernat.
MIDES = (("molt petita", 30), ("petita", 200), ("mitjana", 1000), ("gran", float("inf")))


def carrega_fitxes(cami=FITXER):
    """{espècie: la seva fitxa}. El que no se sap és ""."""
    with cami.open(encoding="utf-8", newline="") as fitxer:
        return {fila["especie"]: fila for fila in csv.DictReader(fitxer)}


def mida(pes):
    """El grup de mida d'un ocell, pel pes en grams de la fitxa, o "" si no se sap. La llargada enganya: compta la cua i el coll."""
    return next((nom for nom, fins_a in MIDES if float(pes) < fins_a), "") if pes else ""


def fitxer_foto(especie, carpeta=FOTOS):
    """On és la foto. El nom ha de sortir de carrega_fitxes(), no del que demani algú."""
    return carpeta / f"{especie.replace(' ', '_')}.jpg"
