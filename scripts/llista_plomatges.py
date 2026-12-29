"""Tria les fotos per mesurar si es pot dir el sexe, l'edat, el plomatge i la raça. Fa la llista i, amb --baixa, baixa les que hi ha.

Les fotos d'aus salvatges surten d'iNaturalist, per GBIF, on qui les va penjar o la comunitat ja va dir si era mascle o femella, i adult o jove.
Són del 2025 i el 2026, d'Europa si n'hi ha prou i, si no, de tot l'hemisferi nord. El plomatge d'estiu i d'hivern no hi és etiquetat: es dedueix del mes, i s'ha de repassar a ull. Els galls, les gallines
i les races surten de Wikimedia Commons, perquè les observacions d'iNaturalist que arriben a GBIF no en porten de granja.

Només fotos CC0, CC BY o, a Commons, també CC BY-SA i de domini públic. Escriu dades/fotos_plomatges.csv.

Ús: python scripts/llista_plomatges.py [--baixa]
"""
import argparse
import csv
import json
import random
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path

from baixa_fotos import EUROPA, IMATGES, LLICENCIES, SERVIDOR
from llista_especies import demana

DESTI = Path(__file__).resolve().parent.parent / "dades" / "fotos_plomatges.csv"
INATURALIST = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
PER_ETIQUETA, PER_RACA, PER_AUTOR, PER_AUTOR_RACA = 40, 24, 2, 4
SEXE = ["Anas platyrhynchos", "Netta rufina", "Circus aeruginosus", "Falco tinnunculus", "Passer domesticus", "Turdus merula",
        "Saxicola rubicola"]
EDAT = ["Phoenicopterus roseus", "Larus michahellis", "Nycticorax nycticorax", "Gallinula chloropus", "Fulica atra", "Cygnus olor",
        "Sturnus vulgaris"]
PLOMATGE = ["Chroicocephalus ridibundus", "Podiceps cristatus", "Calidris alpina"]
GALLINES = {"gall": "Roosters", "gallina": "Hens"}
RACES = {"Leghorn": "Leghorn", "Brahma": "Brahma (chicken)", "Sedosa": "Silkie", "Marans": "Marans", "Orpington": "Orpington chicken",
         "Polonesa": "Polish (chicken)", "Andalusa": "Gallina andaluza (española)"}  # de les catalanes i la mallorquina n'hi ha massa poques
COMMONS = "https://commons.wikimedia.org/w/api.php"
AGENT = {"User-Agent": "fauna-del-delta/0.1 (python-urllib)"}
LLIURES = re.compile(r"cc0|public domain|pd\b|cc by(-sa)? [\d.]+", re.I)


def de_gbif(prova, especie, etiqueta, **filtres):
    """Fotos d'una espècie amb una etiqueta, poques de cada autor."""
    triades, autors, vistes = [], Counter(), set()
    for zona in ({"geometry": EUROPA}, {"decimalLatitude": "0,90"}):
        for inici in range(0, 1200, 300):
            pagina = demana("/occurrence/search", scientificName=especie, datasetKey=INATURALIST, mediaType="StillImage", year="2025,2026",
                            limit=300, offset=inici, **zona, **filtres)
            for obs in pagina["results"]:
                foto = next((f for f in obs.get("media", []) if f.get("license") in LLICENCIES
                             and f.get("identifier", "").startswith(SERVIDOR) and "/original." in f["identifier"]), None)
                autor = foto and (foto.get("rightsHolder") or foto.get("creator") or "desconegut")
                if not foto or obs["key"] in vistes or autors[autor] >= PER_AUTOR:
                    continue
                vistes.add(obs["key"])
                autors[autor] += 1
                url = foto["identifier"].replace("/original.", "/medium.")
                triades.append({"prova": prova, "especie": especie, "etiqueta": etiqueta, "data": obs.get("eventDate", "")[:10], "autor": autor,
                                "llicencia": LLICENCIES[foto["license"]], "pagina": f"https://www.gbif.org/occurrence/{obs['key']}", "url": url})
                if len(triades) == PER_ETIQUETA:
                    return triades
            if pagina["endOfRecords"]:
                break
    return triades


def commons(**params):
    url = f"{COMMONS}?{urllib.parse.urlencode(params | {'action': 'query', 'format': 'json', 'maxlag': 5})}"
    for intent in range(5):
        time.sleep(1 + 2 * intent)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as resposta:
                dades = json.load(resposta)
            if "error" not in dades:
                return dades
        except OSError:
            pass
    raise RuntimeError(f"Commons no respon: {url}")


def de_commons(prova, etiqueta, categoria, quantes, per_autor):
    membres = commons(list="categorymembers", cmtitle=f"Category:{categoria}", cmtype="file", cmlimit=500)["query"]["categorymembers"]
    titols = sorted(m["title"] for m in membres if m["title"].lower().endswith((".jpg", ".jpeg")))
    random.Random(1).shuffle(titols)  # per ordre alfabètic sortirien sèries senceres del mateix animal
    triades, autors = [], Counter()
    for inici in range(0, len(titols), 50):
        pagines = commons(prop="imageinfo", titles="|".join(titols[inici:inici + 50]), iiprop="url|extmetadata", iiurlwidth=500,
                          iiextmetadatafilter="Artist|LicenseShortName|DateTimeOriginal")["query"]["pages"].values()
        for pagina in sorted(pagines, key=lambda p: titols.index(p["title"])):
            info = pagina.get("imageinfo", [{}])[0]
            meta = {k: " ".join(unescape(re.sub("<[^>]+>", " ", str(v["value"]))).split()) for k, v in info.get("extmetadata", {}).items()}
            autor, llicencia = meta.get("Artist", "desconegut")[:80], meta.get("LicenseShortName", "")
            if not LLIURES.match(llicencia) or "thumburl" not in info or autors[autor] >= per_autor:
                continue
            autors[autor] += 1
            triades.append({"prova": prova, "especie": "Gallus gallus", "etiqueta": etiqueta, "data": "", "autor": autor, "llicencia": llicencia,
                            "pagina": info["descriptionurl"], "url": info["thumburl"]})
            if len(triades) == quantes:
                return triades
    return triades


def amb_mida(foto):
    """Els bytes que diu el servidor, sense baixar la foto. A Commons no es pregunta: hauria de fer la reducció expressament."""
    if foto["url"].startswith(SERVIDOR):
        try:
            with urllib.request.urlopen(urllib.request.Request(foto["url"], method="HEAD"), timeout=30) as resposta:
                return foto | {"bytes": resposta.headers.get("Content-Length", "")}
        except OSError:
            return None  # ja no hi és
    return foto | {"bytes": ""}


def fitxer(foto):
    """On es desa. El número de la pàgina, o el nom del fitxer de Commons, no es repeteixen."""
    nom = re.sub(r"\W+", "_", urllib.parse.unquote(foto["pagina"].rsplit("/", 1)[1]).removeprefix("File:"))[:80]
    return IMATGES / "plomatges" / foto["prova"] / f"{foto['especie'].replace(' ', '_')}_{foto['etiqueta']}" / f"{nom}.jpg"


def baixa(foto):
    desti = fitxer(foto)
    if desti.exists():
        return True
    desti.parent.mkdir(parents=True, exist_ok=True)
    for intent in range(4):
        if not foto["url"].startswith(SERVIDOR):
            time.sleep(0.8 + 15 * intent)  # Commons barra el pas si se'n baixen massa de seguides
        try:
            with urllib.request.urlopen(urllib.request.Request(foto["url"], headers=AGENT), timeout=30) as resposta:
                contingut = resposta.read(15_000_001)
        except OSError:
            continue
        if len(contingut) > 15_000_000 or contingut[:3] not in (b"\xff\xd8\xff", b"\x89PN"):
            return False
        desti.write_bytes(contingut)
        return True
    return False


def baixa_totes():
    with DESTI.open(encoding="utf-8", newline="") as llista:
        fotos = list(csv.DictReader(llista))
    d_inaturalist = [f for f in fotos if f["url"].startswith(SERVIDOR)]
    with ThreadPoolExecutor(1) as fil, ThreadPoolExecutor(8) as fils:
        de_commons = fil.map(baixa, [f for f in fotos if f not in d_inaturalist])
        be = sum(fils.map(baixa, d_inaturalist))
        print(f"{be} de {len(d_inaturalist)} d'iNaturalist", flush=True)
        be = list(de_commons)
    print(f"{sum(be)} de {len(be)} de Commons")


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--baixa", action="store_true")
    if opcions.parse_args().baixa:
        return baixa_totes()
    feines = [("sexe", e, nom, {"sex": s}) for e in SEXE for nom, s in (("mascle", "Male"), ("femella", "Female"))]
    feines += [("edat", e, nom, {"lifeStage": s}) for e in EDAT for nom, s in (("adult", "Adult"), ("jove", "Juvenile"))]
    feines += [("plomatge", e, nom, {"lifeStage": "Adult", "month": m}) for e in PLOMATGE for nom, m in (("estiu", "5,6"), ("hivern", ["11", "12", "1"]))]
    with ThreadPoolExecutor(1) as fil, ThreadPoolExecutor(4) as fils:  # amb més, GBIF es queixa; i Commons, d'una en una
        esperen = [fils.submit(de_gbif, p, e, nom, **f) for p, e, nom, f in feines]
        esperen += [fil.submit(de_commons, "sexe", nom, categoria, PER_ETIQUETA, PER_AUTOR) for nom, categoria in GALLINES.items()]
        esperen += [fil.submit(de_commons, "raça", nom, categoria, PER_RACA, PER_AUTOR_RACA) for nom, categoria in RACES.items()]
        fotos = [f for feina in esperen for f in feina.result()]
    cops = Counter(f["url"] for f in fotos)
    fotos = [f for f in fotos if cops[f["url"]] == 1]  # amb dues etiquetes, hi surt la parella
    with ThreadPoolExecutor(12) as fils:
        fotos = [f for f in fils.map(amb_mida, fotos) if f]
    tretes = {}
    if DESTI.exists():  # el que ja s'ha repassat a ull no es perd
        with DESTI.open(encoding="utf-8", newline="") as d_abans:
            tretes = {f["pagina"]: f["treta"] for f in csv.DictReader(d_abans)}
    fotos = [f | {"treta": tretes.get(f["pagina"], "")} for f in fotos]
    with DESTI.open("w", newline="", encoding="utf-8") as nou:
        sortida = csv.DictWriter(nou, fieldnames=list(fotos[0]))
        sortida.writeheader()
        sortida.writerows(fotos)
    for clau, n in Counter((f["prova"], f["especie"], f["etiqueta"]) for f in fotos).items():
        print(*clau, n, sep=" | ")
    mides = [int(f["bytes"]) for f in fotos if f["bytes"]]
    print(f"{len(fotos)} fotos; {len(mides)} d'iNaturalist fan {sum(mides) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
