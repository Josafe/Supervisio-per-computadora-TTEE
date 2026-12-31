"""Revisa una carpeta de fotos i separa els avisos de la cua de revisió (RF-4).

Crea una carpeta nova a resultats/ amb:
  taula.csv   una fila per objecte: els ocells i els altres tipus que mirin els filtres
  avisos/     retalls dels ocells «inesperada» o «vigilada» i dels objectes que avisen
  cua/        retalls dels ocells «dubtosa», o «sense_data» si el resultat depèn del mes

El mes i l'hora surten de la data de la foto (EXIF). El mes també es pot donar amb --mes.
Els filtres són els que té una càmera a l'aplicació (--camera), o els d'un fitxer de filtres/ (--filtres).
Les persones es tapen als retalls.

Ús: .venv/Scripts/python scripts/revisa.py CARPETA [--mes 5] [--camera "Llacuna nord" | --filtres general]
"""
import argparse
import csv
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.analisi import Analitzador  # noqa: E402
from fauna.basedades import BaseDades, NoExisteix  # noqa: E402
from fauna.filtres import DESCARTAT, carrega, escriu  # noqa: E402
from fauna.fotos import EXTENSIONS  # noqa: E402
from fauna.passada import COLUMNES_FOTO, Illegible, mira_foto, prepara  # noqa: E402
from fauna.revisio import A_LA_CUA, AVISEN  # noqa: E402


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("carpeta", type=Path)
    opcions.add_argument("--mes", type=int, choices=range(1, 13), help="per a les fotos sense data")
    opcions.add_argument("--filtres", default="general", help="nom dels filtres desats")
    opcions.add_argument("--camera", help="fa servir els filtres d'aquesta càmera de l'aplicació")
    opcions = opcions.parse_args()
    fotos = sorted(f for f in opcions.carpeta.rglob("*") if f.suffix.lower() in EXTENSIONS)
    if not fotos:
        sys.exit(f"No hi ha cap foto a {opcions.carpeta}")

    try:
        filtres = BaseDades(ARREL / "resultats" / "fauna.db").filtres_de(opcions.camera) if opcions.camera else carrega(opcions.filtres)
    except (NoExisteix, OSError, ValueError) as error:
        sys.exit(f"No es poden obrir els filtres: {error}")
    analitzador = Analitzador(filtres.llindar())
    desti = ARREL / "resultats" / f"revisio_{datetime.now():%Y%m%d_%H%M%S}"
    prepara(desti)
    escriu(desti / "filtres.json", filtres)

    recompte, amb_avis, amb_cua, sense_res, illegibles = Counter(), 0, 0, 0, []
    with (desti / "taula.csv").open("w", newline="", encoding="utf-8") as fitxer:
        taula = csv.DictWriter(fitxer, fieldnames=COLUMNES_FOTO)
        taula.writeheader()
        for numero, foto in enumerate(fotos, 1):
            nom = foto.relative_to(opcions.carpeta).as_posix()
            try:
                files, descartats = mira_foto(foto, nom, numero, analitzador, filtres, desti, opcions.mes)
            except Illegible:
                illegibles.append(foto)
                continue
            taula.writerows(files)
            resultats = {fila["resultat"] for fila in files}
            recompte.update(fila["resultat"] for fila in files)
            recompte[DESCARTAT] += descartats
            sense_res += not files and not descartats
            amb_avis += bool(resultats & AVISEN)
            amb_cua += not resultats & AVISEN and bool(resultats & A_LA_CUA)

    print(f"{len(fotos)} fotos, {sum(recompte.values())} objectes: {dict(recompte)}")
    print(f"Fotos amb avis: {amb_avis}. Fotos a la cua: {amb_cua}. Fotos on no s'ha trobat res: {sense_res}")
    for foto in illegibles:
        print(f"No s'ha pogut obrir: {foto}")
    print(f"Resultats a {desti}\nPer repassar-los a l'aplicació: scripts/importa.py {desti}")


if __name__ == "__main__":
    main()
