"""Quant es perd si el telèfon comprimeix més les imatges de la prova en viu, per gastar menys dades (RF-52).

Cada foto d'un ocell es mira sencera i reduïda, com si l'ocell fos lluny, amb cada manera de comprimir-la i pel mateix codi que l'aplicació.
Ús: .venv/Scripts/python scripts/mesura_dades.py [fotos de cada espècie, 4 si no es diu]
"""
import csv
import io
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
MANERES = (("JPEG", 80), ("JPEG", 60), ("JPEG", 40), ("WEBP", 80), ("WEBP", 60), ("WEBP", 40))
COSTATS = (1024, 500, 250)  # píxels del costat llarg de la foto
SEGUR = .7  # com a web/src/text.ts


def fotos(de_cada):
    with (ARREL / "imatges" / "fotos.csv").open(encoding="utf-8", newline="") as fitxer:
        files = list(csv.DictReader(fitxer))
    random.Random(1).shuffle(files)
    fetes, tria = Counter(), []
    for fila in files:
        if fetes[fila["especie"]] < de_cada and (ARREL / "imatges" / fila["fitxer"]).is_file():
            fetes[fila["especie"]] += 1
            tria.append((ARREL / "imatges" / fila["fitxer"], fila["especie"]))
    return tria


def main():
    from fauna.analisi import Analitzador
    from fauna.viu import LLINDAR, mira

    analitzador, tria = Analitzador(LLINDAR), fotos(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
    compte, pes, inici = defaultdict(Counter), defaultdict(int), time.time()
    for numero, (cami, especie) in enumerate(tria):
        with Image.open(cami) as oberta:
            foto = oberta.convert("RGB")
        for costat in COSTATS:
            petita = foto.copy()
            petita.thumbnail((costat, costat), Image.LANCZOS)
            for manera in MANERES:
                enviada = io.BytesIO()
                petita.save(enviada, manera[0], quality=manera[1])
                pes[costat, manera] += enviada.tell()
                vistos = [v for v in mira(analitzador, Image.open(enviada).convert("RGB")) if v["especie"]]
                segurs = [v["especie"] for v in vistos if v["seguretat"] >= SEGUR]
                compte[costat, manera]["bo" if especie in segurs else "equivocat" if segurs else "sense nom"] += 1
        if numero % 20 == 0:
            print(numero + 1, "de", len(tria), round(time.time() - inici), "s", flush=True)
    for costat in COSTATS:
        print(f"Foto de {costat} píxels, {len(tria)} fotos")
        for manera in MANERES:
            c = compte[costat, manera]
            print(f"  {manera[0]:4} {manera[1]}: {c['bo']} amb el nom bo, {c['equivocat']} equivocats, {c['sense nom']} sense nom segur; {pes[costat, manera] / len(tria) / 1000:.0f} kB")


if __name__ == "__main__":
    main()
