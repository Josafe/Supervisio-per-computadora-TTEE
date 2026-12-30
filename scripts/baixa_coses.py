"""Baixa fotos de coses de casa i d'interiors, sense cap animal, per mesurar quants se n'inventa la prova en viu (RF-49).

Són de Wikimedia Commons, amb llicència CC BY, CC BY-SA, CC0 o domini públic. Escriu imatges/coses.csv amb l'origen, l'autor i la llicència
de cada una (RF-6). El text de Commons no diu si hi surt un animal: s'han de repassar a ull, i les que no valen van a TRETES.

Ús: .venv/Scripts/python scripts/baixa_coses.py
"""
import csv
import html
import json
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

IMATGES = Path(__file__).resolve().parent.parent / "imatges"
CLIENT = {"User-Agent": "household-photos-script/1.0"}
PAUSA = 6  # segons entre consultes
AMPLE, MIDA_MAXIMA, PER_TEMA, MAX_PER_AUTOR = 960, 3_000_000, 2, 4
BONA = re.compile(r"^(CC0|Public domain|CC BY(-SA)? \d)", re.I)
# Un joguet o un coixí amb un ocell també en seria un per al detector. I un quadre no és una casa.
NO_VAL = re.compile(r"\b(bird|duck|hen|chicken|cat|dog|animal|parrot|owl|fish|horse|cow|insect|butterfly|zoo|farm|pet|toy animal|pheasant|eagle|rooster|bear|kitten|puppy|painting|museum|museu|drawing|engraving|illustration|advert|poster|logo|icon|diagram)s?\b", re.I)
# Repassades a ull el 2026-12-30: porten un animal de veritat o dibuixat, són en blanc i negre, o no són coses d'una casa.
TRETES = {int(n) for n in """25318638 65361908 34860209 52774967 145734964 110307783 89084257 85826182 112303580 99364688 112021148 109767887 162696440
    73732185 205526098 62413617 142367551 66667804 51172230 37514272 126230122""".split()}
# Categories de Commons: el cercador sovint diu que té massa feina.
TEMES = """Living rooms, Bedrooms, Kitchens, Bathrooms, Home offices, Attics, Corridors, Laundry rooms, Bookcases, Couches, Armchairs, Wooden chairs, Dining tables,
    Curtains, Table lamps, Ceiling lamps, Carpets, Clothing, Jackets, T-shirts, Shoes, Slippers, Hats, Gloves, Scarves, Socks, Backpacks, Handbags, Towels,
    Blankets, Pillows, Feather dusters, Mops, Brooms, Vacuum cleaners, Plastic bags, Cardboard boxes, Waste containers, Hammers, Pliers, Screwdrivers,
    Electric drills, Toolboxes, Tape measures, Ropes, Extension cords, Paintbrushes, Pruning shears, Watering cans, Frying pans, Cooking pots, Kettles, Mugs,
    Wine glasses, Cutlery, Kitchen knives, Balloon whisks, Toasters, Breads, Bananas, Salads, Computer mice, Computer keyboards, Headphones, Remote controls,
    Television sets, Mobile phones, Alarm clocks, Wall clocks, Umbrellas, Eyeglasses, Houseplants, Vases, Balconies, Clothes lines, Chimneys, Television antennas,
    Window blinds, Door handles, Teapots, Baskets, Buckets, Candles, Ladders, Bottles, Mirrors, Radiators, Washing machines, Refrigerators, Sinks"""


def demana(adreca):
    for intent in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(adreca, headers=CLIENT), timeout=40) as resposta:
                return resposta.read(MIDA_MAXIMA + 1)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503):
                raise
            time.sleep(int(error.headers.get("Retry-After") or 5) + 1)
        except OSError:
            time.sleep(2 ** intent)
    raise OSError(f"no respon: {adreca}")


def sense_html(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def busca(tema):
    camps = {"action": "query", "format": "json", "generator": "categorymembers", "gcmtitle": f"Category:{tema}", "gcmtype": "file", "gcmlimit": 50,
             "prop": "imageinfo", "iiprop": "url|extmetadata|mime|size", "iiurlwidth": AMPLE, "iiextmetadatafilter": "LicenseShortName|Artist|Categories|ImageDescription"}
    pagines = json.loads(demana("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(camps))).get("query", {}).get("pages", {})
    fotos = []
    for pagina in random.Random(1).sample(list(pagines.values()), len(pagines)):
        info = pagina.get("imageinfo", [None])[0]
        if info is None:
            continue
        diu = {k: sense_html(str(v["value"])) for k, v in info["extmetadata"].items()}
        if pagina["pageid"] in TRETES or info["mime"] != "image/jpeg" or info["width"] < AMPLE or not BONA.match(diu.get("LicenseShortName", "")):
            continue
        if NO_VAL.search(" ".join([pagina["title"], diu.get("Categories", ""), diu.get("ImageDescription", "")])):
            continue
        fotos.append({"fitxer": f"coses/{pagina['pageid']}.jpg", "tema": tema, "autor": diu.get("Artist", "")[:100] or "desconegut", "llicencia": diu["LicenseShortName"],
                      "pagina_foto": info["descriptionurl"], "url": info["thumburl"]})
    return fotos


def baixa(foto):
    desti = IMATGES / foto["fitxer"]
    if not desti.exists():
        contingut = demana(foto["url"])
        if len(contingut) > MIDA_MAXIMA or contingut[:3] != b"\xff\xd8\xff":
            return False
        desti.write_bytes(contingut)
        time.sleep(1)
    return True


def main():
    (IMATGES / "coses").mkdir(exist_ok=True)
    temes = [" ".join(t.split()) for t in TEMES.split(",")]
    triades, autors, vistes, correctes = [], Counter(), set(), []
    with ThreadPoolExecutor(1) as fils:  # d'una en una: Commons limita les peticions
        for fotos in map(busca, temes):
            time.sleep(PAUSA)
            bones = 0
            for foto in fotos:
                if bones < PER_TEMA and foto["fitxer"] not in vistes and autors[foto["autor"]] < MAX_PER_AUTOR:
                    bones += 1
                    vistes.add(foto["fitxer"])
                    autors[foto["autor"]] += 1
                    triades.append(foto)
                    correctes.append(fils.submit(baixa, foto))
            print(len(triades), end=" ", flush=True)
        correctes = [c.result() for c in correctes]
    with (IMATGES / "coses.csv").open("w", newline="", encoding="utf-8") as fitxer:
        sortida = csv.DictWriter(fitxer, fieldnames=list(triades[0]))
        sortida.writeheader()
        sortida.writerows(f for f, ok in zip(triades, correctes) if ok)
    print(sum(correctes), "fotos de", len(temes), "temes")


if __name__ == "__main__":
    main()
