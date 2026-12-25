"""Crea la llista d'ocells registrats en una zona a partir de GBIF. Si no se'n diu cap, el delta de l'Ebre.

Escriu dades/ocells_<zona>.csv: una fila per espècie, amb les observacions
totals, les recents i les de cada mes. Només fa servir la biblioteca estàndard.

Amb --altres, escriu dades/altres_<zona>.csv: el mateix per als amfibis, rèptils,
mamífers, peixos, crustacis i cargols, amb el grup de cada espècie.

Ús: python scripts/llista_especies.py [--zona delta|llobregat] [--altres]
"""
import argparse
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

API = "https://api.gbif.org/v1"
ZONES = {
    # El de l'Ebre. Rectangle aproximat: inclou el Delta i també una mica de mar i de terra endins.
    "delta": "POLYGON((0.55 40.55,0.90 40.55,0.90 40.82,0.55 40.82,0.55 40.55))",
    # De Castelldefels al port de Barcelona. Segueix la vora de la plana, per deixar fora el Garraf, Collserola i Montjuïc.
    "llobregat": "POLYGON((1.95 41.24,2.17 41.24,2.17 41.33,2.13 41.35,2.06 41.355,2.02 41.32,1.97 41.29,1.95 41.275,1.95 41.24))",
}
OCELLS = 212
RECENT_DES_DE = 2016
LIMIT = 1000
SORTIDA = Path(__file__).resolve().parent.parent / "dades" / "ocells_delta.csv"
CORDATS = 44
# A GBIF els peixos no tenen una clau pròpia: són els ordres de cordats que no són de cap altra classe.
GRUPS = {"amfibi": [131], "rèptil": [11592253, 11418114], "mamífer": [359], "peix": None, "crustaci": [229], "cargol": [225]}
# The Paleobiology Database. GBIF no marca aquests registres com a fòssils: són els del jaciment de Sant Onofre, del Pliocè.
FOSSILS = "bb5b30b4-827e-4d5e-a86a-825d65cb6583"
NO_SON_PEIXOS = {"Aves", "Mammalia", "Amphibia", "Reptilia", "Squamata", "Testudines", "Crocodylia", "Ascidiacea",
                 "Thaliacea", "Appendicularia"}


def demana(cami, **params):
    url = f"{API}{cami}?{urllib.parse.urlencode(params, doseq=True)}"
    for intent in range(5):
        try:
            with urllib.request.urlopen(url, timeout=30) as resposta:
                return json.load(resposta)
        except (urllib.error.URLError, TimeoutError) as error:
            if intent == 4:
                raise RuntimeError(f"GBIF no respon: {url}") from error
            time.sleep(2 ** intent)


def compta_per_especie(zona, clau=OCELLS, facet="speciesKey", **filtres):
    dades = demana("/occurrence/search", geometry=ZONES[zona], taxonKey=clau, limit=0, facet=facet, facetLimit=LIMIT, **filtres)
    recomptes = dades["facets"][0]["counts"] if dades["facets"] else []
    if len(recomptes) >= LIMIT:
        raise RuntimeError("Hi ha més espècies que el límit: la llista sortiria tallada")
    return {int(r["name"]): r["count"] for r in recomptes}


def nom_cientific(clau):
    fitxa = demana(f"/species/{clau}")
    return fitxa.get("canonicalName") or fitxa["scientificName"]


FILTRES = [{}, {"year": f"{RECENT_DES_DE},*"}] + [{"month": m} for m in range(1, 13)]


def ordres_de_peixos(zona, fils):
    ordres = list(compta_per_especie(zona, CORDATS, "orderKey"))
    return [clau for clau, fitxa in zip(ordres, fils.map(lambda c: demana(f"/species/{c}"), ordres))
            if fitxa.get("class") not in NO_SON_PEIXOS]


def escriu_altres(zona):
    """Hi compten també els exemplars de col·leccions: de peixos i amfibis hi ha poques observacions."""
    files = []
    with ThreadPoolExecutor(max_workers=6) as fils:
        for grup, claus_grup in GRUPS.items():
            claus_grup = claus_grup or ordres_de_peixos(zona, fils)
            fossils, *comptes = fils.map(lambda f: compta_per_especie(zona, claus_grup, **f), [{"datasetKey": FOSSILS}, *FILTRES])
            comptes[0] = Counter(comptes[0]) - Counter(fossils)  # si no en queda cap, l'espècie no hi surt
            claus = sorted(comptes[0], key=comptes[0].get, reverse=True)
            files += [[c, nom, grup, *(compte.get(c, 0) for compte in comptes)]
                      for c, nom in zip(claus, fils.map(nom_cientific, claus))]
    with SORTIDA.with_name(f"altres_{zona}.csv").open("w", newline="", encoding="utf-8") as fitxer:
        sortida = csv.writer(fitxer)
        sortida.writerow(["clau_gbif", "especie", "grup", "total", f"des_de_{RECENT_DES_DE}"]
                         + [f"mes_{m:02d}" for m in range(1, 13)])
        sortida.writerows(files)
    print(f"{len(files)} espècies: {dict(Counter(f[2] for f in files))}")


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--altres", action="store_true")
    opcions.add_argument("--zona", choices=ZONES, default="delta")
    triades = opcions.parse_args()
    if triades.altres:
        return escriu_altres(triades.zona)
    with ThreadPoolExecutor(max_workers=6) as fils:
        total, recents, *mesos = fils.map(
            lambda f: compta_per_especie(triades.zona, basisOfRecord="HUMAN_OBSERVATION", **f), FILTRES)
        # Sense cap observació amb data, no se sap si hi ha estat mai: un atles europeu posa 494 espècies en un sol punt
        # del Llobregat. La llista de l'Ebre es va fer abans d'aquesta regla i encara en té 33.
        claus = [c for c in sorted(total, key=total.get, reverse=True) if any(c in mes for mes in mesos)]
        noms = list(fils.map(nom_cientific, claus))

    desti = SORTIDA.with_name(f"ocells_{triades.zona}.csv")
    with desti.open("w", newline="", encoding="utf-8") as fitxer:
        sortida = csv.writer(fitxer)
        sortida.writerow(["clau_gbif", "especie", "total", f"des_de_{RECENT_DES_DE}"]
                         + [f"mes_{m:02d}" for m in range(1, 13)])
        for clau, nom in zip(claus, noms):
            sortida.writerow([clau, nom, total[clau], recents.get(clau, 0)]
                             + [mes.get(clau, 0) for mes in mesos])
    print(f"{len(claus)} espècies escrites a {desti}")


if __name__ == "__main__":
    main()
