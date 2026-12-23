"""Decideix si un ocell identificat en una foto és habitual al Delta (RF-3)."""
import csv
from pathlib import Path

LLISTA = Path(__file__).resolve().parent.parent / "dades" / "ocells_delta.csv"
NOMS_CATALANS = LLISTA.with_name("noms_catalans.csv")

HABITUAL = "habitual"
INESPERADA = "inesperada"
DUBTOSA = "dubtosa"


def carrega_llista(cami=LLISTA):
    """Retorna {espècie: {"recents": int, "mesos": [12 enters, de gener a desembre]}}."""
    with open(cami, encoding="utf-8", newline="") as fitxer:
        return {
            fila["especie"]: {
                "recents": int(fila["des_de_2016"]),
                "mesos": [int(fila[f"mes_{m:02d}"]) for m in range(1, 13)],
            }
            for fila in csv.DictReader(fitxer)
        }


def carrega_noms(cami=NOMS_CATALANS):
    """{espècie: nom en català}. Només és per llegir-ho: el sistema treballa amb el nom científic."""
    with open(cami, encoding="utf-8", newline="") as fitxer:
        return {fila["especie"]: fila["nom"] for fila in csv.DictReader(fitxer) if fila["nom"]}


def classifica(especie, mes, confianca, llista, confianca_minima=0.6, minim_recents=10):
    """Retorna HABITUAL, INESPERADA o DUBTOSA.

    especie: nom científic que proposa el model
    mes: de 1 a 12 (un altre valor és un ValueError)
    confianca: de 0 a 1, com de segur n'està el model
    llista: el que retorna carrega_llista()

    Regles, en aquest ordre:
    1. Si la confiança és més petita que confianca_minima, és DUBTOSA.
    2. Si l'espècie no és a la llista, és INESPERADA.
    3. Si té menys de minim_recents observacions recents, és INESPERADA.
    4. Si no s'ha vist mai en aquell mes, és INESPERADA.
    5. Si no, és HABITUAL.
    """
    if mes < 1 or mes > 12:
        raise ValueError(f"mes ha de ser entre 1 i 12, però és {mes}")
    if confianca < confianca_minima:
        return DUBTOSA
    if especie not in llista:
        return INESPERADA
    dades = llista[especie]
    if dades["recents"] < minim_recents:
        return INESPERADA
    if dades["mesos"][mes - 1] == 0:
        return INESPERADA
    return HABITUAL
