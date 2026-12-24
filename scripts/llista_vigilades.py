"""Crea dades/ocells_vigilats.csv: ocells del Catálogo español de especies exóticas invasoras.

Font: annex del Real Decreto 630/2013, text consolidat del 19/10/2026 (consultat el
2026-12-23): https://www.boe.es/buscar/act.php?id=BOE-A-2013-8565
Quan el catàleg posa un gènere sencer («spp.»), s'hi posen totes les seves espècies
acceptades a GBIF.

Amb --altres, escriu dades/altres_vigilats.csv: els amfibis, rèptils, mamífers, peixos,
crustacis i cargols del mateix annex. No hi són les entrades que només valen a les
Canàries o a les Balears, ni les famílies Sciuridae i Herpestidae senceres, que tenen
centenars d'espècies. De la família dels caragols poma, només la que hi ha al Delta:
amb una foto gairebé no es distingeix de les altres. També hi ha les de PROPIES, que no són
al catàleg.

Ús: python scripts/llista_vigilades.py [--altres]
"""
import argparse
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
ALTRES = {
    "amfibi": ["Rhinella marina", "Duttaphrynus melanostictus", "Lithobates catesbeianus", "Xenopus laevis"],
    "rèptil": ["Chrysemys picta", "Trachemys scripta", "Varanus exanthematicus", "Python regius"],
    "mamífer": ["Ammotragus lervia", "Atelerix albiventris", "Hemiechinus auritus", "Herpestes javanicus",
                "Neovison vison", "Myocastor coypus", "Nyctereutes procyonoides", "Ondatra zibethicus",
                "Procyon lotor", "Rousettus aegyptiacus"],
    "peix": ["Alburnus alburnus", "Ameiurus melas", "Cyprinus carpio", "Esox lucius", "Fundulus heteroclitus",
             "Australoheros facetus", "Gambusia holbrooki", "Hypostomus plecostomus", "Ictalurus punctatus",
             "Lepomis gibbosus", "Micropterus salmoides", "Misgurnus anguillicaudatus", "Oncorhynchus mykiss",
             "Paramisgurnus dabryanus", "Perca fluviatilis", "Pseudorasbora parva", "Pterois volitans",
             "Rutilus rutilus", "Salvelinus fontinalis", "Sander lucioperca", "Scardinius erythrophthalmus",
             "Silurus glanis"],
    "crustaci": ["Cherax destructor", "Dyspanopeus sayi", "Dikerogammarus villosus", "Eriocheir sinensis",
                 "Orconectes limosus", "Pacifastacus leniusculus", "Percnon gibbesi", "Procambarus clarkii",
                 "Rhithropanopeus harrisii", "Triops longicaudatus"],
    "cargol": ["Achatina fulica", "Crepidula fornicata", "Melanoides tuberculata", "Potamopyrgus antipodarum",
               "Pomacea maculata"],
}
ALTRES_GENERES = {"rèptil": ["Mauremys", "Pseudemys"], "mamífer": ["Nasua"], "peix": ["Channa"]}
# La tortuga de rierol és autòctona. Les altres són fòssils.
EXCEPTE = {"Mauremys leprosa", "Nasua mastodonta", "Nasua nicaeensis", "Nasua pronarica", "Chrysemys carri",
           "Chrysemys williamsi"}

# No són al catàleg: les ha triat el propietari del projecte (2026-12-24).
PROPIES = {"crustaci": ["Callinectes sapidus"]}


def busca(nom, rang, **on):
    trobat = demana("/species/match", name=nom, rank=rang, strict="true", **(on or {"class": "Aves"}))
    if trobat.get("matchType") != "EXACT":
        raise RuntimeError(f"GBIF no troba el nom exacte: {nom}")
    return trobat.get("acceptedUsageKey") or trobat["usageKey"]


def especie(nom, **on):
    clau = busca(nom, "SPECIES", **on)
    return clau, demana(f"/species/{clau}")["canonicalName"], nom


def especies_del_genere(genere, **on):
    fills = demana(f"/species/{busca(genere, 'GENUS', **on)}/children", limit=500)
    if not fills["endOfRecords"]:
        raise RuntimeError(f"Llista tallada: {genere}")
    return [(f["key"], f["canonicalName"], f"{genere} spp.") for f in fills["results"]
            if f.get("rank") == "SPECIES" and f.get("taxonomicStatus") == "ACCEPTED" and "canonicalName" in f]


def escriu_altres():
    animal, unics = {"kingdom": "Animalia"}, {}
    with ThreadPoolExecutor(max_workers=6) as fils:
        for grup, noms in ALTRES.items():
            files = list(fils.map(lambda n: especie(n, **animal), noms))
            for genere in ALTRES_GENERES.get(grup, []):
                files += especies_del_genere(genere, **animal)
            files += [(*especie(n, **animal)[:2], "fora del catàleg") for n in PROPIES.get(grup, [])]
            unics |= {nom: (clau, nom, grup, entrada) for clau, nom, entrada in files if nom not in EXCEPTE}
    sortida = DELTA.with_name("altres_vigilats.csv")
    with sortida.open("w", newline="", encoding="utf-8") as fitxer:
        taula = csv.writer(fitxer)
        taula.writerow(["clau_gbif", "especie", "grup", "entrada_cataleg"])
        taula.writerows(sorted(unics.values(), key=lambda f: f[1]))
    print(f"{len(unics)} especies escrites a {sortida}")


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--altres", action="store_true")
    if opcions.parse_args().altres:
        return escriu_altres()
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
