"""Revisa vídeos: segueix cada ocell, en vota l'espècie i separa avisos i cua.

Per cada vídeo crea una carpeta a resultats/ amb:
  taula.csv     una fila per ocell seguit
  avisos/ cua/  el millor retall de cada ocell que avisa o que s'ha de revisar
  video.mp4     el vídeo amb les caixes, els noms i el camí de cada ocell

Un ocell que surt del pla i torna rep un número nou: el nombre d'ocells és aproximat.

Ús: .venv/Scripts/python scripts/revisa_video.py VIDEO [VIDEO ...] [--mes 5]
        [--cada 5] [--linia X1 Y1 X2 Y2]
"""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import supervision as sv
from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.avisos import carrega_llista, classifica  # noqa: E402
from fauna.detector import Detector, quadrat  # noqa: E402
from fauna.identificador import Identificador, carrega_vigilats, noms_possibles  # noqa: E402
from fauna.revisio import CARPETES, resultat  # noqa: E402
from fauna.seguiment import crea_seguidor, vota  # noqa: E402


def segueix(video, detector, identificador, cada, linia=None):
    """Primera passada. Retorna els ocells seguits i les caixes de cada fotograma."""
    info = sv.VideoInfo.from_video_path(str(video))
    seguidor = crea_seguidor(info.fps, detector.llindar)
    ocells = defaultdict(lambda: {"propostes": [], "fotogrames": 0, "millor": (0, None)})
    fotogrames = []
    for numero, fotograma in enumerate(sv.get_video_frames_generator(str(video))):
        imatge = Image.fromarray(fotograma[:, :, ::-1].copy())  # el vídeo ve en BGR
        seguits = seguidor.update(detector.deteccions(imatge))
        seguits = seguits[seguits.tracker_id != -1]  # -1: encara no n'està segur
        fotogrames.append(seguits)
        if linia is not None:
            linia.trigger(seguits)

        a_mirar = []
        for caixa, confianca, numero_ocell in zip(seguits.xyxy, seguits.confidence, seguits.tracker_id):
            ocell = ocells[int(numero_ocell)]
            # Mirar tots els fotogrames és lent i són gairebé iguals: un de cada uns quants.
            if ocell["fotogrames"] % cada == 0:
                retall = imatge.crop(quadrat(tuple(map(float, caixa)), *imatge.size))
                a_mirar.append((ocell, retall))
                if confianca > ocell["millor"][0]:
                    ocell["millor"] = (float(confianca), retall)
            ocell["fotogrames"] += 1
            ocell.setdefault("primer_segon", round(numero / info.fps, 1))
        for (ocell, _), proposta in zip(a_mirar, identificador.identifica([r for _, r in a_mirar])):
            ocell["propostes"].append(proposta)
    return dict(ocells), fotogrames


def dibuixa(video, desti, fotogrames, noms, linia=None):
    """Segona passada: ara que ja se sap l'espècie de cada ocell, la dibuixa a tot el vídeo."""
    per_ocell = {"color_lookup": sv.ColorLookup.TRACK}
    caixes, cami = sv.BoxAnnotator(**per_ocell), sv.TraceAnnotator(trace_length=60, **per_ocell)
    etiquetes, dibuix_linia = sv.LabelAnnotator(**per_ocell), sv.LineZoneAnnotator()
    with sv.VideoSink(str(desti), sv.VideoInfo.from_video_path(str(video))) as sortida:
        for fotograma, seguits in zip(sv.get_video_frames_generator(str(video)), fotogrames):
            fotograma = fotograma.copy()
            if len(seguits):
                fotograma = cami.annotate(caixes.annotate(fotograma, seguits), seguits)
                fotograma = etiquetes.annotate(fotograma, seguits, [noms[int(n)] for n in seguits.tracker_id])
            if linia is not None:
                fotograma = dibuix_linia.annotate(fotograma, linia)
            sortida.write_frame(fotograma)


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("videos", type=Path, nargs="+")
    opcions.add_argument("--mes", type=int, choices=range(1, 13))
    opcions.add_argument("--cada", type=int, default=5, help="identifica un de cada N fotogrames")
    opcions.add_argument("--linia", type=int, nargs=4, metavar=("X1", "Y1", "X2", "Y2"),
                         help="compta els ocells que la creuen")
    opcions = opcions.parse_args()
    if opcions.cada < 1:
        sys.exit("--cada ha de ser 1 o més")
    for video in opcions.videos:
        if not video.is_file():
            sys.exit(f"No existeix el vídeo {video}")

    llista, vigilats = carrega_llista(), carrega_vigilats()
    try:
        classifica("", 1, 0.0, llista)
    except NotImplementedError:
        sys.exit("Falta escriure classifica() a fauna/avisos.py")
    detector, identificador = Detector(), Identificador(noms_possibles(llista, vigilats))

    for video in opcions.videos:
        linia = None
        if opcions.linia:
            x1, y1, x2, y2 = opcions.linia
            linia = sv.LineZone(sv.Point(x1, y1), sv.Point(x2, y2), triggering_anchors=(sv.Position.CENTER,))
        ocells, fotogrames = segueix(video, detector, identificador, opcions.cada, linia)
        desti = ARREL / "resultats" / f"video_{video.stem}_{datetime.now():%Y%m%d_%H%M%S}"
        for carpeta in ("avisos", "cua"):
            (desti / carpeta).mkdir(parents=True)

        noms = {}
        with (desti / "taula.csv").open("w", newline="", encoding="utf-8") as fitxer:
            taula = csv.writer(fitxer)
            taula.writerow(["ocell", "primer_segon", "fotogrames", "vots", "proposada", "confianca", "resultat"])
            for numero, ocell in ocells.items():
                especie, confianca = vota(ocell["propostes"])
                que = resultat(especie, opcions.mes, confianca, llista, vigilats)
                noms[numero] = f"#{numero} {especie} {confianca:.2f} {que}"
                taula.writerow([numero, ocell["primer_segon"], ocell["fotogrames"], len(ocell["propostes"]),
                                especie, round(confianca, 4), que])
                if que in CARPETES:
                    nom = f"{numero:04d}_{especie.replace(' ', '_')}_{confianca:.2f}.jpg"
                    ocell["millor"][1].save(desti / CARPETES[que] / nom)
        dibuixa(video, desti / "video.mp4", fotogrames, noms, linia)

        print(f"\n{video.name}: {len(fotogrames)} fotogrames, {len(ocells)} ocells seguits")
        for nom in noms.values():
            print(f"  {nom}")
        if linia is not None:
            print(f"  Creuen la línia: {linia.in_count} en un sentit, {linia.out_count} en l'altre")
        print(f"  Resultats a {desti}")


if __name__ == "__main__":
    main()
