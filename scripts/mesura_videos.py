"""Mesura quants ocells troba el sistema a les imatges que una persona ja ha comptat.

Crea una carpeta a resultats/ amb:
  taula.csv   una fila per imatge: els ocells comptats, els trobats i les espècies que hi ha vist
  *.jpg       cada imatge amb les caixes numerades, per mirar quines no són cap ocell

No comença si falta algun recompte: qui compta no ha de saber abans què ha trobat el sistema.

Ús: .venv/Scripts/python scripts/mesura_videos.py [--full dades/recompte_videos.csv]
        [--imatges imatges/videos_reals/fotogrames]
"""
import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.analisi import Analitzador  # noqa: E402
from fauna.detector import OCELL  # noqa: E402
from fauna.filtres import Filtres  # noqa: E402
from fauna.persones import tapa  # noqa: E402
from fauna.recompte import falten, llegeix_ocells, resum  # noqa: E402


def dibuixa(imatge, ocells):
    gruix = max(2, round(max(imatge.size) / 900))
    llapis, lletra = ImageDraw.Draw(imatge), ImageFont.load_default(size=gruix * 9)
    for i, ocell in enumerate(ocells, 1):
        x1, y1, x2, y2 = ocell["caixa"]
        llapis.rectangle((x1, y1, x2, y2), outline="#ff2d55", width=gruix)
        llapis.text((x1, max(0, y1 - gruix * 11)), str(i), fill="#ffd60a", font=lletra,
                    stroke_width=gruix, stroke_fill="black")
    return imatge


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--full", type=Path, default=ARREL / "dades" / "recompte_videos.csv")
    opcions.add_argument("--imatges", type=Path, default=ARREL / "imatges" / "videos_reals" / "fotogrames")
    opcions = opcions.parse_args()
    with opcions.full.open(encoding="utf-8", newline="") as fitxer:
        files = list(csv.DictReader(fitxer))
    if pendents := falten(files):
        sys.exit(f"Falta comptar els ocells de les imatges {', '.join(pendents)} a {opcions.full}")
    try:
        for fila in files:
            llegeix_ocells(fila["ocells"])
    except ValueError as error:
        sys.exit(f"Imatge {fila['numero']}: {error}")
    if sense := [fila["imatge"] for fila in files if not (opcions.imatges / fila["imatge"]).is_file()]:
        sys.exit(f"No hi són: {', '.join(sense)}")

    filtres = Filtres()  # els de sempre: el que es mesura és el sistema, no uns filtres fets a mida
    analitzador = Analitzador(filtres.llindar())
    minima = filtres.objectes[OCELL].confianca
    desti = ARREL / "resultats" / f"mesura_videos_{datetime.now():%Y%m%d_%H%M%S}"
    desti.mkdir(parents=True)
    for fila in files:
        with Image.open(opcions.imatges / fila["imatge"]) as oberta:
            imatge = oberta.convert("RGB")
        objectes, gent = analitzador.mira(imatge, lambda objectes: [o["confianca"] < minima for o in objectes])
        ocells = [o for o in objectes if o["tipus"] == OCELL and o["confianca"] >= minima]
        fila["trobats"] = len(ocells)
        fila["especies"] = "; ".join(f"{i} {o['propostes'][0][0]} {o['propostes'][0][1]:.2f}"
                                     for i, o in enumerate(ocells, 1))
        dibuixa(tapa(imatge, gent), ocells).save(desti / fila["imatge"])
    with (desti / "taula.csv").open("w", newline="", encoding="utf-8") as fitxer:
        taula = csv.DictWriter(fitxer, fieldnames=list(files[0]))
        taula.writeheader()
        taula.writerows(files)

    for video, v in resum(files).items():
        print(f"{video}: {v['ocells']} ocells en {v['imatges']} imatges, {v['trobats']} trobats. "
              f"Com a mínim se'n perden {v['perduts']} i en sobren {v['sobren']}")
    print(f"Mira les caixes a {desti}")


if __name__ == "__main__":
    main()
