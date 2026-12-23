"""Crea dades/ocells_vigilats.csv: ocells del Catálogo español de especies exóticas invasoras.

Font: annex del Real Decreto 630/2013, text consolidat del 19/10/2026 (consultat el
2026-12-23): https://www.boe.es/buscar/act.php?id=BOE-A-2013-8565
Quan el catàleg posa un gènere sencer («spp.»), s'hi posen totes les seves espècies
acceptades a GBIF.

Ús: python scripts/llista_vigilades.py
"""
import csv
from concurrent.futures import ThreadPoolExecutor

from llista_especies import SORTIDA as DELTA
from llista_especies import demana

SORTIDA = DELTA.with_name("ocells_vigilats.csv")
ESPECIES = [
    "Alopochen aegyptiaca", "Amandava amandava", "Branta canadensis", "Coturnix japonica",
    "Leiothrix lutea", "Myiopsitta monachus", "Oxyura jamaicensis", "Psittacula krameri",
    "Pycnonotus cafer", "Pycnonotus jocosus", "Quelea quelea", "Streptopelia roseogrisea",
    "Threskiornis aethiopicus",
]
GENERES = ["Acridotheres", "Estrilda", "Euplectes", "Ploceus"]


def busca(nom, rang):
    trobat = demana("/species/match", name=nom, rank=rang, **{"class": "Aves"}, strict="true")
    if trobat.get("matchType") != "EXACT":
        raise RuntimeError(f"GBIF no troba el nom exacte: {nom}")
    return trobat.get("acceptedUsageKey") or trobat["usageKey"]


def especie(nom):
    clau = busca(nom, "SPECIES")
    return clau, demana(f"/species/{clau}")["canonicalName"], nom


def especies_del_genere(genere):
    fills = demana(f"/species/{busca(genere, 'GENUS')}/children", limit=500)
    if not fills["endOfRecords"]:
        raise RuntimeError(f"Llista tallada: {genere}")
    return [(f["key"], f["canonicalName"], f"{genere} spp.") for f in fills["results"]
            if f.get("rank") == "SPECIES" and f.get("taxonomicStatus") == "ACCEPTED"]


def main():
    with ThreadPoolExecutor(max_workers=6) as fils:
        files = list(fils.map(especie, ESPECIES))
        for grup in fils.map(especies_del_genere, GENERES):
            files += grup
    unics = {nom: (clau, nom, entrada) for clau, nom, entrada in files}
    with SORTIDA.open("w", newline="", encoding="utf-8") as fitxer:
        sortida = csv.writer(fitxer)
        sortida.writerow(["clau_gbif", "especie", "entrada_cataleg"])
        sortida.writerows(sorted(unics.values(), key=lambda f: f[1]))
    print(f"{len(unics)} especies escrites a {SORTIDA}")


if __name__ == "__main__":
    main()
