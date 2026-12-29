"""Baixa les fotos de prova: ocells habituals del Delta i ibis sagrats d'arreu.

Amb --invasores, baixa en canvi cinc ocells invasors fotografiats a Europa. Amb --altres,
setze espècies que no són ocells, també d'Europa. Amb --aquatiques, les invasores aquàtiques que hi ha
o poden arribar al Delta i les d'aquí que s'hi assemblen, animals, plantes i algues.

Només agafa fotos CC BY o CC0. Mira la llicència de la foto, no la de
l'observació, perquè a GBIF poden ser diferents. Escriu imatges/fotos.csv (o
invasores.csv, o altres.csv) amb
l'origen, l'autor i la llicència de cada una (RF-6). Només biblioteca estàndard.

Ús: python scripts/baixa_fotos.py [--invasores | --altres | --aquatiques]
"""
import argparse
import csv
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from llista_especies import OCELLS, ZONES, demana

ARREL = Path(__file__).resolve().parent.parent
IMATGES = ARREL / "imatges"
IBIS_SAGRAT = 2480764
ESPECIES_HABITUALS, FOTOS_PER_HABITUAL, MINIM_PER_HABITUAL, FOTOS_IBIS = 20, 10, 6, 100
EUROPA = "POLYGON((-10 36,20 36,20 55,-10 55,-10 36))"  # aproximat
FOTOS_PER_INVASORA = 30
INVASORES = ["Myiopsitta monachus", "Psittacula krameri", "Estrilda astrild",
             "Alopochen aegyptiaca", "Oxyura jamaicensis"]
FOTOS_PER_ALTRA = 10
ALTRES = ["Pelophylax perezi", "Epidalea calamita", "Hyla meridionalis", "Pleurodeles waltl", "Lithobates catesbeianus",
          "Natrix maura", "Mauremys leprosa", "Trachemys scripta", "Anguilla anguilla", "Cyprinus carpio",
          "Gambusia holbrooki", "Callinectes sapidus", "Procambarus clarkii", "Pomacea maculata", "Sus scrofa",
          "Vulpes vulpes"]
FOTOS_PER_AQUATICA = 5
AQUATIQUES = """Corbicula fluminea, Dreissena polymorpha, Sinanodonta woodiana, Magallana gigas, Ruditapes philippinarum,
    Arcuatula senhousia, Mnemiopsis leidyi, Phyllorhiza punctata, Ficopomatus enigmaticus, Styela plicata, Eriocheir sinensis,
    Percnon gibbesi, Silurus glanis, Micropterus salmoides, Lepomis gibbosus, Pseudorasbora parva,
    Mytilus galloprovincialis, Cerastoderma glaucum, Anodonta anatina, Ostrea edulis, Pinna nobilis, Rhizostoma pulmo,
    Cotylorhiza tuberculata, Pelagia noctiluca, Carcinus aestuarii, Aphanius iberus,
    Azolla filiculoides, Pontederia crassipes, Ludwigia peploides, Ludwigia grandiflora, Myriophyllum aquaticum,
    Pistia stratiotes, Salvinia molesta, Elodea densa, Heteranthera reniformis, Carpobrotus edulis, Cortaderia selloana,
    Caulerpa cylindracea, Asparagopsis armata, Codium fragile, Rugulopteryx okamurae, Sargassum muticum,
    Lemna minor, Nymphaea alba, Phragmites australis, Typha latifolia, Stuckenia pectinata, Oryza sativa, Posidonia oceanica,
    Cymodocea nodosa, Caulerpa prolifera, Ulva lactuca, Iris pseudacorus, Arundo donax"""
MAX_PER_AUTOR = 3  # perquè una sola persona no pesi massa en el resultat
MIDA_MAXIMA = 15_000_000
SERVIDOR = "https://inaturalist-open-data.s3.amazonaws.com/photos/"
LLICENCIES = {
    "http://creativecommons.org/licenses/by/4.0/": "CC BY 4.0",
    "http://creativecommons.org/publicdomain/zero/1.0/": "CC0 1.0",
}


def tria(clau, nom, quantes, mida="large", **zona):
    """Tria fotos d'una espècie: una per observació i poques per autor."""
    triades, autors, inici = [], Counter(), 0
    while len(triades) < quantes:
        pagina = demana("/occurrence/search", taxonKey=clau, mediaType="StillImage",
                        basisOfRecord="HUMAN_OBSERVATION", limit=300, offset=inici, **zona)
        for obs in pagina["results"]:
            for foto in obs.get("media", []):
                url = foto.get("identifier", "")
                llicencia = LLICENCIES.get(foto.get("license"))
                autor = foto.get("rightsHolder") or foto.get("creator") or "desconegut"
                if (llicencia and url.startswith(SERVIDOR) and "/original." in url
                        and obs.get("month") and autors[autor] < MAX_PER_AUTOR):
                    autors[autor] += 1
                    triades.append({
                        "fitxer": f"{nom.replace(' ', '_')}/{obs['key']}{Path(url).suffix.lower()}",
                        "especie": nom, "mes": obs["month"], "autor": autor,
                        "llicencia": llicencia, "observacio": f"https://www.gbif.org/occurrence/{obs['key']}",
                        "pagina_foto": foto.get("references", ""),
                        "url": url.replace("/original.", f"/{mida}."),
                    })
                    break
            if len(triades) == quantes:
                break
        inici += 300
        if pagina["endOfRecords"]:
            break
    return triades


def baixa(foto):
    desti = IMATGES / foto["fitxer"]
    if desti.exists():
        return True
    desti.parent.mkdir(parents=True, exist_ok=True)
    for intent in range(3):
        try:
            with urllib.request.urlopen(foto["url"], timeout=30) as resposta:
                contingut = resposta.read(MIDA_MAXIMA + 1)
            if len(contingut) > MIDA_MAXIMA or contingut[:3] not in (b"\xff\xd8\xff", b"\x89PN"):
                return False
            desti.write_bytes(contingut)
            return True
        except OSError:
            time.sleep(2 ** intent)
    return False


def tria_habituals_i_ibis(fils):
    with (ARREL / "dades" / "ocells_delta.csv").open(encoding="utf-8", newline="") as fitxer:
        noms = {int(f["clau_gbif"]): f["especie"] for f in csv.DictReader(fitxer)}
    recompte = demana("/occurrence/search", geometry=ZONES["delta"], taxonKey=OCELLS, limit=0,
                      mediaType="StillImage", facet="speciesKey", facetLimit=60)
    candidates = [int(c["name"]) for c in recompte["facets"][0]["counts"]]

    opcions = list(fils.map(
        lambda c: tria(c, noms[c], FOTOS_PER_HABITUAL, geometry=ZONES["delta"]),
        [c for c in candidates if c in noms]))
    completes = [o for o in opcions if len(o) >= MINIM_PER_HABITUAL][:ESPECIES_HABITUALS]
    fotos = [f for grup in completes for f in grup]
    return fotos + tria(IBIS_SAGRAT, noms[IBIS_SAGRAT], FOTOS_IBIS)


def tria_invasores(fils):
    with (ARREL / "dades" / "ocells_vigilats.csv").open(encoding="utf-8", newline="") as fitxer:
        claus = {f["especie"]: int(f["clau_gbif"]) for f in csv.DictReader(fitxer)}
    grups = fils.map(lambda nom: tria(claus[nom], nom, FOTOS_PER_INVASORA, geometry=EUROPA), INVASORES)
    return [f for grup in grups for f in grup]


def tria_altres(fils):
    grups = fils.map(lambda nom: tria(demana("/species/match", name=nom)["usageKey"], nom, FOTOS_PER_ALTRA,
                                      geometry=EUROPA), ALTRES)
    return [f for grup in grups for f in grup]


def tria_aquatiques(fils):
    def d_una(nom):
        clau = demana("/species/match", name=nom)["usageKey"]
        d_europa = tria(clau, nom, FOTOS_PER_AQUATICA, "medium", geometry=EUROPA)
        return d_europa or tria(clau, nom, FOTOS_PER_AQUATICA, "medium")
    return [f for grup in fils.map(d_una, [" ".join(nom.split()) for nom in AQUATIQUES.split(",")]) for f in grup]


def main():
    opcions = argparse.ArgumentParser()
    quines = opcions.add_mutually_exclusive_group()
    for nom, tria_les in (("invasores", tria_invasores), ("altres", tria_altres), ("aquatiques", tria_aquatiques)):
        quines.add_argument(f"--{nom}", dest="quines", action="store_const", const=(nom, tria_les),
                            default=("fotos", tria_habituals_i_ibis))
    nom_csv, tria_les = opcions.parse_args().quines
    with ThreadPoolExecutor(max_workers=6) as fils:
        fotos = tria_les(fils)
        correctes = list(fils.map(baixa, fotos))

    bones = [f for f, ok in zip(fotos, correctes) if ok]
    with (IMATGES / f"{nom_csv}.csv").open("w", newline="", encoding="utf-8") as fitxer:
        sortida = csv.DictWriter(fitxer, fieldnames=list(fotos[0]))
        sortida.writeheader()
        sortida.writerows(bones)
    print(f"{len(bones)} fotos de {len({f['especie'] for f in bones})} especies; "
          f"{len(fotos) - len(bones)} no s'han pogut baixar")


if __name__ == "__main__":
    main()
