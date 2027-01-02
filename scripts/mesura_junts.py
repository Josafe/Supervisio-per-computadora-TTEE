"""Mesura si un ocell que en toca un altre pot avisar d'una espècie que no hi és (RF-59), amb la regla i sense.

Fa veure que cap espècie no s'ha vist mai al Delta: tot ocell amb un nom prou segur avisaria. Així es compten els avisos bons i els
dolents amb els vídeos que hi ha, encara que les seves espècies hi siguin habituals. Les de cada vídeo són a dades/especies_videos.csv.

Crea una carpeta a resultats/ amb el que troba el detector a cada vídeo. Si es torna a cridar amb el mateix --desti, no ho torna a buscar.

Ús: .venv/Scripts/python scripts/mesura_junts.py [VIDEO ...] [--desti CARPETA]
"""
import argparse
import csv
import json
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from unittest import mock

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
sys.path.insert(0, str(ARREL / "scripts"))


class Tots:
    """Sense la regla: tots els noms valen."""

    def __contains__(self, nom):
        return True


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("videos", nargs="*", help="noms del full; si no se'n diu cap, tots")
    opcions.add_argument("--carpeta", type=Path, default=ARREL / "imatges" / "videos_reals")
    opcions.add_argument("--desti", type=Path, default=ARREL / "resultats" / f"mesura_junts_{datetime.now():%Y%m%d_%H%M%S}")
    opcions = opcions.parse_args()
    from fauna import passada
    from fauna.analisi import Analitzador
    from fauna.filtres import Filtres
    from fauna.revisio import DUBTOSA, INESPERADA
    from mesura_reflexos import Repeteix
    with (ARREL / "dades" / "especies_videos.csv").open(encoding="utf-8", newline="") as fitxer:
        bones = {fila["fitxer"]: tuple(fila["especies"].split("; ")) for fila in csv.DictReader(fitxer)}
    videos = opcions.videos or list(bones)
    if dolents := [v for v in videos if v not in bones or not (opcions.carpeta / v).is_file()]:
        sys.exit(f"No són al full, o no hi són: {', '.join(dolents)}")
    opcions.desti.mkdir(parents=True, exist_ok=True)

    filtres, total = Filtres(), Counter()
    analitzador = Analitzador(filtres.llindar())
    analitzador.decideix = lambda tipus, proposta, mes, filtres: INESPERADA if proposta[1] >= filtres.confianca_minima else DUBTOSA
    detector, segueix = analitzador.detector, passada.segueix
    for video in videos:
        desades, files = opcions.desti / f"{Path(video).stem}.json", {}
        analitzador.detector = Repeteix(detector, json.loads(desades.read_text(encoding="utf-8")) if desades.is_file() else [])
        seguits = segueix(opcions.carpeta / video, analitzador, 5, filtres, 5)
        desades.write_text(json.dumps(analitzador.detector.trobats), encoding="utf-8")
        for nom, canvis in ("sense", {"noms_de_sols": lambda *_: Tots()}), ("amb", {}):
            with tempfile.TemporaryDirectory() as carpeta, \
                    mock.patch.multiple(passada, segueix=lambda *_, **__: seguits, dibuixa=lambda *_: None, **canvis):
                passada.prepara(Path(carpeta))
                files[nom] = passada.mira_video(opcions.carpeta / video, video, "", analitzador, filtres, Path(carpeta), mes=5)[0]
        avisen = {nom: Counter((f["proposada"].startswith(bones[video]), f["resultat"] == INESPERADA) for f in totes) for nom, totes in files.items()}
        canvien = Counter((a["proposada"], b["resultat"]) for a, b in zip(files["sense"], files["amb"]) if a["resultat"] != b["resultat"])
        total.update({(nom, be): avisen[nom][be, True] for nom in files for be in (True, False)})
        total.update({(nom, "videos"): bool(avisen[nom][True, True]) for nom in files})
        print(f"{video}: avisos bons {avisen['sense'][True, True]} → {avisen['amb'][True, True]}, dolents "
              f"{avisen['sense'][False, True]} → {avisen['amb'][False, True]}. Canvien: {dict(canvien) or 'cap'}", flush=True)
    for nom in "sense", "amb":
        print(f"{nom} la regla: {total[nom, True]} avisos bons en {total[nom, 'videos']} vídeos, {total[nom, False]} dolents")


if __name__ == "__main__":
    main()
