"""Revisa vídeos: segueix cada objecte, vota l'espècie dels ocells i separa avisos i cua.

Per cada vídeo crea una carpeta a resultats/ amb:
  taula.csv     una fila per objecte seguit: els ocells i els altres tipus que mirin els filtres
  avisos/ cua/  el millor retall de cada objecte que avisa o que s'ha de revisar
  video.mp4     el vídeo amb les caixes, els noms i el camí de cada objecte, i les persones tapades

Un ocell que surt del pla i torna rep un número nou: el nombre d'ocells és aproximat.

Ús: .venv/Scripts/python scripts/revisa_video.py VIDEO [VIDEO ...] [--mes 5]
        [--cada 5] [--filtres general]

Les regles, les zones i la línia surten dels filtres, que es preparen amb scripts/panell.py.
L'hora del vídeo no se sap: el filtre d'hores no hi descarta res.
"""
import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import supervision as sv
from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.analisi import Analitzador  # noqa: E402
from fauna.detector import NOMS, OCELL, TIPUS, quadrat  # noqa: E402
from fauna.filtres import DESCARTAT, carrega, escriu, per_que_descarta  # noqa: E402
from fauna.persones import a_prop, persones, tapa  # noqa: E402
from fauna.revisio import CARPETES  # noqa: E402
from fauna.seguiment import crea_seguidor, vota  # noqa: E402


def seguits_de(objectes, seguidor):
    """Passa els objectes d'un sol tipus al seguidor i en retorna [(número, caixa, confiança)]."""
    if objectes:
        deteccions = sv.Detections(xyxy=np.array([caixa for _, caixa, _ in objectes], dtype=np.float32),
                                   confidence=np.array([confianca for *_, confianca in objectes], dtype=np.float32))
    else:
        deteccions = sv.Detections(xyxy=np.empty((0, 4), dtype=np.float32), confidence=np.empty(0, dtype=np.float32))
    seguits = seguidor.update(deteccions)
    return [(int(n), tuple(map(float, caixa)), float(confianca))
            for n, caixa, confianca in zip(seguits.tracker_id, seguits.xyxy, seguits.confidence)
            if n != -1]  # -1: encara no n'està segur


def segueix(video, analitzador, cada, filtres, mes=None, linia=None):
    """Primera passada. Retorna (objectes seguits, caixes de cada fotograma, persones de cada fotograma)."""
    info = sv.VideoInfo.from_video_path(str(video))
    # Un seguidor per tipus: si no, un gos podria heretar el número d'un ocell que passa per davant.
    seguidors = {tipus: crea_seguidor(info.fps, regla.confianca)
                 for tipus, regla in filtres.objectes.items() if filtres.es_mira(tipus)}
    objectes, numeros, fotogrames, persones_vistes = {}, {}, [], []
    for i, fotograma in enumerate(sv.get_video_frames_generator(str(video))):
        imatge = Image.fromarray(fotograma[:, :, ::-1].copy())  # el vídeo ve en BGR
        trobats = analitzador.detector.deteccions(imatge)
        persones_vistes.append(persones(trobats))
        es_miren = [o for o in trobats if not per_que_descarta(*o, imatge.size, filtres, mes)]

        caixes, a_mirar = [], []
        for tipus, seguidor in seguidors.items():
            for numero, caixa, confianca in seguits_de([o for o in es_miren if o[0] == tipus], seguidor):
                numero = numeros.setdefault((tipus, numero), len(numeros))
                objecte = objectes.setdefault(numero, {
                    "tipus": tipus, "propostes": [], "fotogrames": 0, "primer_segon": round(i / info.fps, 1),
                    "millor": (0, None, None, None)})
                caixes.append((numero, tipus, caixa, confianca))
                # Mirar tots els fotogrames és lent i són gairebé iguals: un de cada uns quants.
                if objecte["fotogrames"] % cada == 0:
                    lloc = quadrat(caixa, *imatge.size)
                    retall = imatge.crop(lloc)
                    if tipus == OCELL:
                        a_mirar.append((objecte, retall))
                    if confianca > objecte["millor"][0]:
                        objecte["millor"] = (confianca, retall, lloc, i)
                objecte["fotogrames"] += 1
        for (objecte, _), proposta in zip(a_mirar, analitzador.identificador.identifica([r for _, r in a_mirar])):
            objecte["propostes"].append(proposta)
        fotogrames.append(per_dibuixar(caixes))
        if linia is not None:
            linia.trigger(fotogrames[-1])
    return objectes, fotogrames, persones_vistes


def per_dibuixar(caixes):
    if not caixes:
        return sv.Detections(xyxy=np.empty((0, 4)), confidence=np.empty(0), class_id=np.empty(0, dtype=int),
                             tracker_id=np.empty(0, dtype=int))
    numeros, tipus, llocs, confiances = zip(*caixes)
    return sv.Detections(xyxy=np.array(llocs), confidence=np.array(confiances),
                         class_id=np.array([TIPUS[t] for t in tipus]), tracker_id=np.array(numeros))


def dibuixa(video, desti, fotogrames, noms, persones_vistes, linia=None):
    """Segona passada: ara que ja se sap l'espècie de cada ocell, la dibuixa a tot el vídeo."""
    info = sv.VideoInfo.from_video_path(str(video))
    per_objecte = {"color_lookup": sv.ColorLookup.TRACK}
    caixes, cami = sv.BoxAnnotator(**per_objecte), sv.TraceAnnotator(trace_length=60, **per_objecte)
    etiquetes, dibuix_linia = sv.LabelAnnotator(**per_objecte), sv.LineZoneAnnotator()
    with sv.VideoSink(str(desti), info) as sortida:
        for i, (fotograma, seguits) in enumerate(zip(sv.get_video_frames_generator(str(video)), fotogrames)):
            fotograma = fotograma.copy()
            tapades = a_prop(persones_vistes, i, marge_persones(info.fps))
            if tapades:
                fotograma = np.array(tapa(Image.fromarray(fotograma), tapades))
            if len(seguits):
                fotograma = cami.annotate(caixes.annotate(fotograma, seguits), seguits)
                fotograma = etiquetes.annotate(fotograma, seguits, [noms[int(n)] for n in seguits.tracker_id])
            if linia is not None:
                fotograma = dibuix_linia.annotate(fotograma, linia)
            sortida.write_frame(fotograma)


def marge_persones(fps):
    """Quants fotogrames abans i després es tapa una persona: un terç de segon."""
    return max(1, round(fps / 3))


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("videos", type=Path, nargs="+")
    opcions.add_argument("--mes", type=int, choices=range(1, 13))
    opcions.add_argument("--cada", type=int, default=5, help="identifica un de cada N fotogrames")
    opcions.add_argument("--filtres", default="general", help="nom dels filtres desats")
    opcions = opcions.parse_args()
    if opcions.cada < 1:
        sys.exit("--cada ha de ser 1 o més")
    for video in opcions.videos:
        if not video.is_file():
            sys.exit(f"No existeix el vídeo {video}")

    try:
        filtres = carrega(opcions.filtres)
    except (OSError, ValueError) as error:
        sys.exit(f"No es poden obrir els filtres «{opcions.filtres}»: {error}")
    analitzador = Analitzador(filtres.llindar())

    for video in opcions.videos:
        info = sv.VideoInfo.from_video_path(str(video))
        linia = None
        if filtres.linia:
            amplada, alcada = info.resolution_wh
            x1, y1, x2, y2 = filtres.linia
            linia = sv.LineZone(sv.Point(x1 * amplada, y1 * alcada), sv.Point(x2 * amplada, y2 * alcada),
                                triggering_anchors=(sv.Position.CENTER,))
        objectes, fotogrames, persones_vistes = segueix(video, analitzador, opcions.cada, filtres, opcions.mes, linia)
        desti = ARREL / "resultats" / f"video_{video.stem}_{datetime.now():%Y%m%d_%H%M%S}"
        for carpeta in ("avisos", "cua"):
            (desti / carpeta).mkdir(parents=True)
        escriu(desti / "filtres.json", filtres)

        noms = {}
        with (desti / "taula.csv").open("w", newline="", encoding="utf-8") as fitxer:
            taula = csv.writer(fitxer)
            taula.writerow(["numero", "objecte", "primer_segon", "fotogrames", "vots", "proposada", "confianca",
                            "resultat", "mes", "retall"])
            for numero, objecte in objectes.items():
                tipus, (seguretat, retall_net, lloc, i) = objecte["tipus"], objecte["millor"]
                especie, confianca = vota(objecte["propostes"]) if tipus == OCELL else (tipus, seguretat)
                que = analitzador.decideix(tipus, (especie, confianca), opcions.mes, filtres)
                if objecte["fotogrames"] / info.fps < filtres.objectes[tipus].segons_minims:
                    que = DESCARTAT  # es veu massa poc
                noms[numero] = f"#{numero} {especie} {confianca:.2f} {que}"
                retall = ""
                if que in CARPETES:
                    retall = f"{CARPETES[que]}/{numero:04d}_{especie.replace(' ', '_')}_{confianca:.2f}.jpg"
                    tapades = a_prop(persones_vistes, i, marge_persones(info.fps))
                    tapa(retall_net, tapades, lloc[:2]).save(desti / retall)
                taula.writerow([numero, tipus, objecte["primer_segon"], objecte["fotogrames"], len(objecte["propostes"]),
                                especie, round(confianca, 4), que, opcions.mes or "", retall])
        dibuixa(video, desti / "video.mp4", fotogrames, noms, persones_vistes, linia)

        print(f"\n{video.name}: {len(fotogrames)} fotogrames, {len(objectes)} objectes seguits")
        for nom in noms.values():
            print(f"  {nom}")
        if linia is not None:
            creuen = sorted({*linia.in_count_per_class, *linia.out_count_per_class})
            if not creuen:
                print("  Cap objecte ha creuat la línia")
            for tipus in creuen:
                print(f"  Creuen la línia ({NOMS[int(tipus)]}): {linia.in_count_per_class.get(tipus, 0)} en un sentit, "
                      f"{linia.out_count_per_class.get(tipus, 0)} en l'altre")
        print(f"  Resultats a {desti}")


if __name__ == "__main__":
    main()
