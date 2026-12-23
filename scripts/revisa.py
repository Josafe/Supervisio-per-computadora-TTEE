"""Revisa una carpeta de fotos i separa els avisos de la cua de revisió (RF-4).

Crea una carpeta nova a resultats/ amb:
  taula.csv   una fila per objecte: els ocells i els altres tipus que mirin els filtres
  avisos/     retalls dels ocells «inesperada» o «vigilada» i dels objectes que avisen
  cua/        retalls dels ocells «dubtosa», o «sense_data» si el resultat depèn del mes

El mes i l'hora surten de la data de la foto (EXIF). El mes també es pot donar amb --mes.
Els filtres es preparen amb scripts/panell.py i es trien amb --filtres.
Les persones es tapen als retalls.

Ús: .venv/Scripts/python scripts/revisa.py CARPETA [--mes 5] [--filtres general]
"""
import argparse
import csv
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from PIL import UnidentifiedImageError

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.analisi import Analitzador, motiu  # noqa: E402
from fauna.detector import quadrat  # noqa: E402
from fauna.filtres import DESCARTAT, carrega, escriu  # noqa: E402
from fauna.fotos import EXTENSIONS, obre_foto  # noqa: E402
from fauna.persones import tapa  # noqa: E402
from fauna.revisio import A_LA_CUA, AVISEN, CARPETES  # noqa: E402

COLUMNES = ["foto", "numero", "objecte", "mes", "proposada", "confianca", "resultat", "vigilada",
            "x1", "y1", "x2", "y2", "altres", "retall"]


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("carpeta", type=Path)
    opcions.add_argument("--mes", type=int, choices=range(1, 13), help="per a les fotos sense data")
    opcions.add_argument("--filtres", default="general", help="nom dels filtres desats")
    opcions = opcions.parse_args()
    fotos = sorted(f for f in opcions.carpeta.rglob("*") if f.suffix.lower() in EXTENSIONS)
    if not fotos:
        sys.exit(f"No hi ha cap foto a {opcions.carpeta}")

    try:
        filtres = carrega(opcions.filtres)
    except (OSError, ValueError) as error:
        sys.exit(f"No es poden obrir els filtres «{opcions.filtres}»: {error}")
    analitzador = Analitzador(filtres.llindar())
    desti = ARREL / "resultats" / f"revisio_{datetime.now():%Y%m%d_%H%M%S}"
    for carpeta in ("avisos", "cua"):
        (desti / carpeta).mkdir(parents=True)
    escriu(desti / "filtres.json", filtres)

    recompte, amb_avis, amb_cua, sense_res, illegibles = Counter(), 0, 0, 0, []
    with (desti / "taula.csv").open("w", newline="", encoding="utf-8") as fitxer:
        taula = csv.DictWriter(fitxer, fieldnames=COLUMNES)
        taula.writeheader()
        for numero_foto, foto in enumerate(fotos, 1):
            try:
                imatge, mes, hora = obre_foto(foto)
                mes = mes or opcions.mes
            except (OSError, UnidentifiedImageError):
                illegibles.append(foto)
                continue

            def es_mira(objecte):
                return not motiu(objecte, imatge.size, mes, hora, filtres)

            trobats, persones = analitzador.mira(imatge, es_mira)
            # El detector busca més avall de les regles per trobar persones: allò no compta com a trobat.
            trobats = [o for o in trobats if filtres.es_mira(o["tipus"])
                       and o["confianca"] >= filtres.objectes[o["tipus"]].confianca]
            objectes = [o for o in trobats if es_mira(o)]
            recompte[DESCARTAT] += len(trobats) - len(objectes)
            resultats = set()
            for i, objecte in enumerate(objectes, 1):
                proposades = objecte["propostes"] or [(objecte["tipus"], objecte["confianca"])]
                especie, confianca = proposades[0]
                que = analitzador.decideix(objecte["tipus"], proposades[0], mes, filtres)
                resultats.add(que)
                recompte[que] += 1
                nom = ""
                if que in CARPETES:
                    nom = f"{CARPETES[que]}/{numero_foto:05d}_{i:02d}_{especie.replace(' ', '_')}_{confianca:.2f}.jpg"
                    lloc = quadrat(objecte["caixa"], *imatge.size)
                    tapa(imatge.crop(lloc), persones, lloc[:2]).save(desti / nom)
                taula.writerow({
                    "foto": foto.relative_to(opcions.carpeta).as_posix(), "numero": i, "objecte": objecte["tipus"],
                    "mes": mes or "", "proposada": especie, "confianca": round(confianca, 4), "resultat": que,
                    "vigilada": "si" if especie in analitzador.vigilats else "no",
                    **{k: round(v) for k, v in zip(("x1", "y1", "x2", "y2"), objecte["caixa"])},
                    "altres": "; ".join(altra for altra, _ in proposades[1:]), "retall": nom,
                })
            sense_res += not trobats
            amb_avis += bool(resultats & AVISEN)
            amb_cua += not resultats & AVISEN and bool(resultats & A_LA_CUA)

    print(f"{len(fotos)} fotos, {sum(recompte.values())} objectes: {dict(recompte)}")
    print(f"Fotos amb avis: {amb_avis}. Fotos a la cua: {amb_cua}. Fotos on no s'ha trobat res: {sense_res}")
    for foto in illegibles:
        print(f"No s'ha pogut obrir: {foto}")
    print(f"Resultats a {desti}\nPer repassar-los: scripts/repassa.py")


if __name__ == "__main__":
    main()
