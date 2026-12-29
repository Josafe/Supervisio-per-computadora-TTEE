"""Busca el nom en català de cada espècie de les llistes a Wikidata (domini públic, CC0).

Escriu dades/noms_catalans.csv. Si ja existeix, només hi afegeix les espècies que falten:
els noms corregits a mà no es toquen.

Ús: python scripts/noms_catalans.py
"""
import csv
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

DADES = Path(__file__).resolve().parent.parent / "dades"
SORTIDA = DADES / "noms_catalans.csv"
LLISTES = ("ocells_delta.csv", "ocells_vigilats.csv", "altres_delta.csv", "altres_vigilats.csv",
           "ocells_llobregat.csv", "altres_llobregat.csv", "plantes_delta.csv", "plantes_vigilades.csv", "plantes_llobregat.csv", "aquatiques_arribades.csv")
LOT = 150
# P225 és el nom científic i P1843 el nom comú; el títol en català serveix si no n'hi ha cap.
CONSULTA = """SELECT ?especie ?comu ?titol WHERE {
  VALUES ?especie { %s }
  ?taxo wdt:P225 ?especie.
  OPTIONAL { ?taxo wdt:P1843 ?comu. FILTER(LANG(?comu) = "ca") }
  OPTIONAL { ?taxo rdfs:label ?titol. FILTER(LANG(?titol) = "ca") }
}"""


def demana(especies):
    consulta = CONSULTA % " ".join(f'"{e}"' for e in especies)
    peticio = urllib.request.Request(
        "https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": consulta}).encode(),
        {"Accept": "application/sparql-results+json", "User-Agent": "noms-especies/1.0 (python-urllib)"})
    with urllib.request.urlopen(peticio, timeout=60) as resposta:
        return json.load(resposta)["results"]["bindings"]


def tria(candidats, especie):
    """El títol de l'article si és un nom de debò; si no, el nom comú més curt."""
    bons = [c for c in candidats if c and c.lower() != especie.lower() and re.fullmatch(r"[^\W\d_][\w '’·-]+", c)]
    return min(bons, key=lambda c: (candidats.index(c) != 0, len(c), c), default="")


def llegeix(nom):
    with (DADES / nom).open(encoding="utf-8", newline="") as fitxer:
        return list(csv.DictReader(fitxer))


def main():
    especies = sorted({f["especie"] for nom in LLISTES for f in llegeix(nom)})
    noms = {f["especie"]: f["nom"] for f in llegeix(SORTIDA.name)} if SORTIDA.exists() else {}
    falten = [e for e in especies if e not in noms]
    for i in range(0, len(falten), LOT):
        lot, trobats = falten[i:i + LOT], {}
        for fila in demana(lot):
            candidats = trobats.setdefault(fila["especie"]["value"], [fila.get("titol", {}).get("value", "")])
            candidats.append(fila.get("comu", {}).get("value", ""))
        for especie in lot:
            nom = tria(trobats.get(especie, []), especie)
            noms[especie] = nom[:1].upper() + nom[1:]
    with SORTIDA.open("w", encoding="utf-8", newline="") as fitxer:
        sortida = csv.writer(fitxer)
        sortida.writerow(["especie", "nom"])
        sortida.writerows(sorted(noms.items()))
    print(f"{sum(map(bool, noms.values()))} noms de {len(noms)} espècies a {SORTIDA}")


if __name__ == "__main__":
    main()
