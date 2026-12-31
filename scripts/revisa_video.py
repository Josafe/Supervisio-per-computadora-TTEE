"""Revisa vídeos: segueix cada objecte, vota l'espècie dels ocells i separa avisos i cua.

Per cada vídeo crea una carpeta a resultats/ amb:
  taula.csv     una fila per objecte seguit: els ocells i els altres tipus que mirin els filtres
  avisos/ cua/  el millor retall de cada objecte que avisa o que s'ha de revisar
  video.mp4     el vídeo amb les caixes, els noms i el camí de cada objecte, i les persones tapades

Un ocell que surt del pla i torna rep un número nou: el nombre d'ocells és aproximat.

Ús: .venv/Scripts/python scripts/revisa_video.py VIDEO [VIDEO ...] [--mes 5]
        [--cada 5] [--camera "Llacuna nord" | --filtres general]

Les regles, les zones i la línia són les que té una càmera a l'aplicació (--camera) o les d'un fitxer de
filtres/ (--filtres).
L'hora del vídeo no se sap: el filtre d'hores no hi descarta res.
"""
import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.analisi import Analitzador  # noqa: E402
from fauna.basedades import BaseDades, NoExisteix  # noqa: E402
from fauna.filtres import carrega, escriu  # noqa: E402
from fauna.passada import COLUMNES_VIDEO, Illegible, info_video, mira_video, prepara  # noqa: E402


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("videos", type=Path, nargs="+")
    opcions.add_argument("--mes", type=int, choices=range(1, 13))
    opcions.add_argument("--cada", type=int, default=5, help="identifica un de cada N fotogrames")
    opcions.add_argument("--filtres", default="general", help="nom dels filtres desats")
    opcions.add_argument("--camera", help="fa servir els filtres d'aquesta càmera de l'aplicació")
    opcions = opcions.parse_args()
    if opcions.cada < 1:
        sys.exit("--cada ha de ser 1 o més")
    for video in opcions.videos:
        try:
            info_video(video)
        except Illegible as error:
            sys.exit(f"{video}: {error}")

    try:
        filtres = BaseDades(ARREL / "resultats" / "fauna.db").filtres_de(opcions.camera) if opcions.camera else carrega(opcions.filtres)
    except (NoExisteix, OSError, ValueError) as error:
        sys.exit(f"No es poden obrir els filtres: {error}")
    analitzador = Analitzador(filtres.llindar())

    for video in opcions.videos:
        desti = ARREL / "resultats" / f"video_{video.stem}_{datetime.now():%Y%m%d_%H%M%S}"
        prepara(desti)
        escriu(desti / "filtres.json", filtres)
        files, fotogrames, creuen = mira_video(video, video.name, "", analitzador, filtres, desti, opcions.mes, opcions.cada)
        with (desti / "taula.csv").open("w", newline="", encoding="utf-8") as fitxer:
            taula = csv.DictWriter(fitxer, fieldnames=COLUMNES_VIDEO)
            taula.writeheader()
            taula.writerows(files)

        print(f"\n{video.name}: {fotogrames} fotogrames, {len(files)} objectes seguits")
        for fila in files:
            print(f"  #{fila['numero']} {fila['proposada']} {fila['confianca']:.2f} {fila['resultat']}")
        if filtres.linia:
            if not creuen:
                print("  Cap objecte ha creuat la línia")
            for tipus, (un, altre) in sorted(creuen.items()):
                print(f"  Creuen la línia ({tipus}): {un} en un sentit, {altre} en l'altre")
        print(f"  Resultats a {desti}")


if __name__ == "__main__":
    main()
