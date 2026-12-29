"""Crea dades/ocells_vigilats.csv: ocells del Catálogo español de especies exóticas invasoras.

Font: annex del Real Decreto 630/2013, text consolidat del 19/10/2026 (consultat el
2026-12-23): https://www.boe.es/buscar/act.php?id=BOE-A-2013-8565
Quan el catàleg posa un gènere sencer («spp.»), s'hi posen totes les seves espècies
acceptades a GBIF.

Amb --altres, escriu dades/altres_vigilats.csv: els amfibis, rèptils, mamífers, peixos,
crustacis, cargols, bivalves, meduses i cucs marins del mateix annex, i els animals aquàtics de la
llista d'espècies preocupants per a la Unió Europea (Reglament 2016/1141, text consolidat del
2025-08-07). No hi són les entrades que només valen a les
Canàries o a les Balears, ni les famílies Sciuridae i Herpestidae senceres, que tenen
centenars d'espècies. De la família dels caragols poma, només la que hi ha al Delta:
amb una foto gairebé no es distingeix de les altres. També hi ha les de PROPIES, que no són
al catàleg.

Amb --plantes, escriu dades/plantes_vigilades.csv: la flora i les algues de les dues llistes. No hi
són les entrades del catàleg que només valen a les Canàries o a les Balears. Dels gèneres sencers,
les espècies que s'han publicat mai a Espanya.

Amb --arribades, escriu dades/aquatiques_arribades.csv: espècies aquàtiques de fora que el Catàleg de la
biodiversitat de Catalunya (ICHN) ja dona per arribades, i que no són a cap de les dues llistes ni a les
observacions del Delta. Es poden reconèixer, però no avisen.

Ús: python scripts/llista_vigilades.py [--altres | --plantes | --arribades]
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
    "bivalve": ["Sinanodonta woodiana", "Corbicula fluminea", "Dreissena bugensis", "Dreissena polymorpha",
                "Mytilopsis leucophaeata", "Potamocorbula amurensis", "Limnoperna securis"],
    "medusa": ["Cordylophora caspia", "Mnemiopsis leidyi", "Rhopilema nomadica"],
    "altres": ["Ficopomatus enigmaticus"],
}
# Els animals aquàtics de la llista europea que no són al catàleg espanyol.
UNIO = {
    "peix": ["Morone americana", "Perccottus glenii", "Plotosus lineatus"],
    "cargol": ["Marisa cornuarietis"],
    "bivalve": ["Limnoperna fortunei", "Mulinia lateralis"],
    "altres": ["Asterias amurensis"],
}
# També són a la llista europea, però en una foto gairebé no es distingeixen d'una que ja vigilem i que és més a prop.
# Amb els noms de totes dues, s'encerten menys fotos de la que sí que hi ha (docs/resultats.md, 35).
UNIO_COM = {
    "Gambusia affinis": ("peix", "Gambusia holbrooki"), "Misgurnus bipartitus": ("peix", "Misgurnus anguillicaudatus"),
    "Faxonius immunis": ("crustaci", "Faxonius limosus"), "Faxonius rusticus": ("crustaci", "Faxonius limosus"),
    "Faxonius virilis": ("crustaci", "Faxonius limosus"), "Procambarus virginalis": ("crustaci", "Procambarus clarkii"),
    "Cipangopaludina chinensis": ("cargol", "Pomacea maculata"),
}
LLISTA_UNIO = "llista de la Unió Europea"
ALTRES_GENERES = {"rèptil": ["Mauremys", "Pseudemys"], "mamífer": ["Nasua"], "peix": ["Channa"]}
# La tortuga de rierol és autòctona. Les altres són fòssils.
EXCEPTE = {"Mauremys leprosa", "Nasua mastodonta", "Nasua nicaeensis", "Nasua pronarica", "Chrysemys carri",
           "Chrysemys williamsi"}

# No són al catàleg: les ha triat el propietari del projecte (2026-12-24).
PROPIES = {"crustaci": ["Callinectes sapidus"]}

PLANTES = {
    "planta": """Acacia dealbata, Acacia melanoxylon, Agave americana, Ailanthus altissima, Alternanthera philoxeroides,
        Ambrosia artemisiifolia, Araujia sericifera, Asparagus asparagoides, Axonopus fissifolius, Baccharis halimifolia,
        Buddleja davidii, Cabomba caroliniana, Carpobrotus acinaciformis, Carpobrotus edulis, Crassula helmsii, Egeria densa,
        Eichhornia crassipes, Elodea canadensis, Elodea nuttallii, Fallopia baldschuanica, Fallopia japonica,
        Hedychium gardnerianum, Helianthus tuberosus, Heracleum mantegazzianum, Hydrocotyle ranunculoides, Myoporum laetum,
        Myriophyllum aquaticum, Nymphaea mexicana, Opuntia dillenii, Opuntia maxima, Opuntia stricta, Oxalis pes-caprae,
        Paspalum notatum, Paspalum vaginatum, Pennisetum setaceum, Pistia stratiotes, Senecio inaequidens,
        Spartina alterniflora, Spartina densiflora, Spartina patens, Stenotaphrum secundatum, Tradescantia fluminensis""",
    "alga": """Acrothamnion preissii, Asparagopsis armata, Asparagopsis taxiformis, Caulerpa racemosa, Caulerpa taxifolia,
        Codium fragile, Didymosphenia geminatum, Gracilaria vermiculophylla, Grateloupia turuturu, Lophocladia lallemandii,
        Rugulopteryx okamurae, Sargassum muticum, Stypopodium schimperi, Undaria pinnatifida, Womersleyella setacea""",
}
PLANTES_GENERES = ["Azolla", "Cortaderia", "Cylindropuntia", "Hydrocharis", "Ludwigia", "Salvinia"]
PLANTES_EXCEPTE = {"Hydrocharis morsus-ranae", "Ludwigia palustris"}  # són d'aquí: ho diu el mateix catàleg
PLANTES_UNIO = """Acacia mearnsii, Acacia saligna, Andropogon virginicus, Asclepias syriaca, Broussonetia papyrifera,
    Cardiospermum grandiflorum, Delairea odorata, Ehrharta calycina, Gunnera tinctoria, Gymnocoronis spilanthoides,
    Hakea sericea, Heracleum persicum, Heracleum sosnowskyi, Humulus scandens, Impatiens glandulifera, Koenigia polystachya,
    Lagarosiphon major, Lespedeza cuneata, Lygodium japonicum, Lysichiton americanus, Microstegium vimineum,
    Myriophyllum heterophyllum, Nanozostera japonica, Parthenium hysterophorus, Persicaria perfoliata, Prosopis juliflora,
    Pueraria montana, Reynoutria sachalinensis, Triadica sebifera"""

# Triades dels documents que llegeix scripts/classifica_fauna.py. Hi falta Bonnemaisonia hamifera: es confon amb Asparagopsis, que avisa.
ARRIBADES = {
    "peix": ["Abramis brama", "Ctenopharyngodon idella", "Fistularia commersonii", "Leuciscus aspius", "Xiphophorus maculatus"],
    "crustaci": ["Artemia franciscana"],
    "cargol": ["Helisoma duryi", "Pseudosuccinea columella"],
    "bivalve": ["Anadara transversa", "Arcuatula senhousia", "Pinctada radiata"],
    "medusa": ["Craspedacusta sowerbii"],
    "altres": ["Botrylloides diegensis", "Didemnum vexillum", "Hydroides dirampha", "Microcosmus squamiger", "Paraleucilla magna"],
    "alga": ["Caulerpa cylindracea", "Colpomenia peregrina"],
}
AMBIGUS = {"Elodea canadensis": 2865448}  # dos autors van fer servir el mateix nom, i GBIF no tria


def busca(nom, rang, **on):
    if nom in AMBIGUS:
        return AMBIGUS[nom]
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
            files += [(*especie(n, **animal)[:2], LLISTA_UNIO) for n in UNIO.get(grup, [])]
            for genere in ALTRES_GENERES.get(grup, []):
                files += especies_del_genere(genere, **animal)
            files += [(*especie(n, **animal)[:2], "fora del catàleg") for n in PROPIES.get(grup, [])]
            unics |= {nom: (clau, nom, grup, entrada) for clau, nom, entrada in files if nom not in EXCEPTE}
    escriu(unics, DELTA.with_name("altres_vigilats.csv"))


def escriu_plantes():
    """Les dels gèneres sencers, només si s'han publicat mai a Espanya: del món sencer n'hi ha centenars."""
    unics = {}
    with ThreadPoolExecutor(max_workers=4) as fils:
        for grup, noms in PLANTES.items():
            regne = {"kingdom": "Plantae"} if grup == "planta" else {}
            files = list(fils.map(lambda n: especie(n, **regne), llista(noms)))
            if grup == "planta":
                files += [(*e[:2], LLISTA_UNIO) for e in fils.map(lambda n: especie(n, **regne), llista(PLANTES_UNIO))]
                for genere in PLANTES_GENERES:
                    comptes = demana("/occurrence/search", taxonKey=busca(genere, "GENUS", **regne), country="ES", limit=0,
                                     facet="speciesKey", facetLimit=300)["facets"][0]["counts"]
                    files += [(c["name"], demana(f"/species/{c['name']}")["canonicalName"], f"{genere} spp.") for c in comptes]
            for clau, nom, entrada in files:
                if nom not in PLANTES_EXCEPTE:
                    unics.setdefault(nom, (clau, nom, grup, entrada))
    escriu(unics, DELTA.with_name("plantes_vigilades.csv"))


def escriu_arribades():
    with ThreadPoolExecutor(max_workers=4) as fils:
        files = [(clau, nom, grup, "ICHN") for grup, noms in ARRIBADES.items() for clau, nom, _ in fils.map(especie, noms)]
    escriu({f[1]: f for f in files}, DELTA.with_name("aquatiques_arribades.csv"))


def llista(noms):
    return [nom.strip() for nom in noms.split(",")]


def escriu(unics, sortida):
    with sortida.open("w", newline="", encoding="utf-8") as fitxer:
        taula = csv.writer(fitxer)
        taula.writerow(["clau_gbif", "especie", "grup", "entrada_cataleg"])
        taula.writerows(sorted(unics.values(), key=lambda f: f[1]))
    print(f"{len(unics)} especies escrites a {sortida}")


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--altres", action="store_true")
    opcions.add_argument("--plantes", action="store_true")
    opcions.add_argument("--arribades", action="store_true")
    triades = opcions.parse_args()
    if triades.altres:
        return escriu_altres()
    if triades.plantes:
        return escriu_plantes()
    if triades.arribades:
        return escriu_arribades()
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
