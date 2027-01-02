"""Passa una foto, un vídeo o una gravació pel sistema i en desa els retalls. Ho fan servir els scripts i l'API.

Cada objecte és una fila: un diccionari amb les claus de COLUMNES_FOTO o COLUMNES_VIDEO.
"""
import json
from collections import Counter
from contextlib import contextmanager

import cv2
import numpy as np
import supervision as sv
from PIL import Image

from fauna import so
from fauna.analisi import motius
from fauna.detector import COCO, NOMS, OCELL, quadrat
from fauna.filtres import ANIMALS, DESCARTAT, per_que_descarta
from fauna.fotos import ERRORS, obre_foto
from fauna.junts import noms_de_sols
from fauna.persones import a_prop, part_tapada, persones, tapa
from fauna.recompte import SEGUR, alhora
from fauna.reflexos import Seguits, es_simetric
from fauna.revisio import AVISEN, CARPETES, DUBTOSA, INESPERADA
from fauna.seguiment import SEGONS_PER_AVISAR, crea_seguidor, es_pot_seguir, reparteix, vota

TAPAT = 0.5  # d'un ocell dubtós més tapat que això ningú no en podria dir res
MASSA_PETIT = 45  # píxels del retall: 32 d'ocell i el marge. De més petit, una persona tampoc en sabria dir res (docs/resultats.md, 61)
MARGE_SO = 3  # segons abans i després de veure un ocell en què el seu cant l'ajuda
COLUMNES_FOTO = ["foto", "numero", "objecte", "data", "mes", "proposada", "confianca", "resultat", "vigilada",
                 "x1", "y1", "x2", "y2", "altres", "retall", "alhora"]
COLUMNES_VIDEO = ["video", "numero", "objecte", "primer_segon", "fotogrames", "vots", "proposada", "confianca",
                  "resultat", "data", "mes", "retall", "so", "alhora"]


class Illegible(Exception):
    """El fitxer no és una foto o un vídeo que es pugui obrir. No ha d'aturar la resta."""


def prepara(desti):
    """Crea la carpeta de resultats, que no pot existir."""
    for carpeta in ("avisos", "cua"):
        (desti / carpeta).mkdir(parents=True)


def es_podra_repassar(retall, gent, origen, analitzador):
    """Si val la pena que algú miri aquest ocell dubtós: es veu, no és una taca amb el seu reflex, i de prop continua semblant un ocell."""
    return not es_simetric(retall) and part_tapada(retall.size, gent, origen) < TAPAT and analitzador.detector.confirma(retall)


def mira_foto(foto, nom, numero_foto, analitzador, filtres, desti, mes=None):
    """Retorna (files, quants se n'han descartat). mes: per si la foto no té data."""
    try:
        imatge, data, hora = obre_foto(foto)
    except ERRORS as error:
        raise Illegible("no es pot obrir la foto") from error
    mes = data.month if data else mes

    def per_que_no(objectes):
        return motius(objectes, imatge.size, mes, hora, filtres)

    trobats, gent = analitzador.mira(imatge, per_que_no, tots=filtres.mira == ANIMALS)
    miren = [o for o, per_que in zip(trobats, per_que_no(trobats)) if not per_que]
    # El detector busca més avall de les regles per trobar persones: allò no compta com a trobat.
    trobats = [o for o in trobats if filtres.es_mira(o["tipus"])
               and o["confianca"] >= filtres.objectes[o["tipus"]].confianca]
    junts = Counter(o["propostes"][0][0] for o in miren if o["tipus"] == OCELL and o["confianca"] >= SEGUR
                    and o["propostes"][0][1] >= filtres.confianca_minima)
    files = []
    for i, objecte in enumerate(miren, 1):
        proposades = objecte["propostes"] or [(objecte["tipus"], objecte["confianca"])]
        especie, confianca = proposades[0]
        que = analitzador.decideix(objecte["tipus"], proposades[0], mes, filtres)
        retall, lloc = "", quadrat(objecte["caixa"], *imatge.size)
        net = imatge.crop(lloc)
        if objecte["tipus"] == OCELL and que == DUBTOSA and not es_podra_repassar(net, gent, lloc[:2], analitzador):
            que = DESCARTAT
        if que in CARPETES:
            retall = f"{CARPETES[que]}/{numero_foto:05d}_{i:02d}_{especie.replace(' ', '_')}_{confianca:.2f}.jpg"
            tapa(net, gent, lloc[:2]).save(desti / retall)
        files.append({
            "foto": nom, "numero": i, "objecte": objecte["tipus"], "data": data or "", "mes": mes or "",
            "proposada": especie, "confianca": round(confianca, 4), "resultat": que,
            "vigilada": "si" if especie in analitzador.jutgen(filtres)[1] else "no",
            **{k: round(v) for k, v in zip(("x1", "y1", "x2", "y2"), objecte["caixa"])},
            "altres": "; ".join(altra for altra, _ in proposades[1:]), "retall": retall,
            "alhora": junts[especie] if objecte["tipus"] == OCELL and confianca >= filtres.confianca_minima and junts[especie] else "",
        })
    return files, len(trobats) - len(files)


def mira_so(cami, nom, prefix, analitzador, escolta, filtres, desti, mes=None, vistes=()):
    """Una fila per cada espècie que se sent en una gravació o en un vídeo.

    escolta: el que n'ha tret analitzador.escolta. vistes: les espècies que el mateix vídeo ja ensenya prou bé.
    """
    files, a_desar = [], {}
    for numero, (especie, confianca) in enumerate(escolta.sentides(), 1):
        if especie in vistes:
            continue
        que = analitzador.decideix(so.CANT, (especie, confianca), mes, filtres)
        tros, retall = escolta.per_desar(especie), ""
        if que in CARPETES and tros is not None:
            retall = f"{CARPETES[que]}/{prefix}so_{especie.replace(' ', '_')}_{confianca:.2f}.jpg"
            a_desar[retall] = tros
        files.append({"video": nom, "numero": numero, "objecte": so.CANT,
                      "primer_segon": so.SEGONS * (escolta.millor(especie) if tros is None else tros), "fotogrames": "",
                      "vots": escolta.vegades(especie), "proposada": especie, "confianca": round(confianca, 4),
                      "resultat": que, "data": "", "mes": mes or "", "retall": retall,
                      "so": json.dumps({"audio": so_de(retall)}) if retall else ""})
    desa_trossos(cami, a_desar, desti)
    return files


def so_de(retall):
    return retall.removesuffix(".jpg") + ".wav"


def desa_trossos(cami, a_desar, desti, dibuix=True):
    """a_desar: {retall: número de tros}. Es tallen tots alhora: llegir el fitxer és lent."""
    trossos = so.talla(cami, a_desar.values())
    for retall, tros in a_desar.items():
        so.desa(trossos[tros], desti / so_de(retall), dibuix)


def info_video(video):
    try:
        info = sv.VideoInfo.from_video_path(str(video))
    except Exception as error:  # cada versió de supervision en dona un de diferent
        raise Illegible("no es pot obrir el vídeo") from error
    if not (info.fps and info.width and info.height):
        raise Illegible("no es pot obrir el vídeo")
    return info


def mira_video(video, nom, prefix, analitzador, filtres, desti, mes=None, cada=5, avanca=lambda: None, escolta=None, hora=None):
    """Retorna (files, fotogrames, {tipus: (creuen en un sentit, en l'altre)}).

    prefix: comença el nom dels fitxers que es desen, per si n'hi ha més d'un a la carpeta.
    avanca: es crida un cop per fotograma analitzat.
    hora: la de quan es va gravar, si se sap.
    escolta: què s'hi sent (so.Escolta). Ajuda a decidir els ocells que amb la imatge sola serien dubtosos.
    """
    if filtres.mira == ANIMALS:
        raise Illegible("per mirar tots els animals només valen fotos")
    info = info_video(video)
    linia = None
    if filtres.linia:
        (amplada, alcada), (x1, y1, x2, y2) = info.resolution_wh, filtres.linia
        linia = sv.LineZone(sv.Point(x1 * amplada, y1 * alcada), sv.Point(x2 * amplada, y2 * alcada),
                            triggering_anchors=(sv.Position.CENTER,))
    objectes, fotogrames, gent = segueix(video, analitzador, cada, filtres, mes, linia, avanca, hora)
    files, etiquetes, a_desar, segurs = [], {}, {}, {}
    ocells = {numero: objecte for numero, objecte in objectes.items() if objecte["tipus"] == OCELL}
    noms_segurs = noms_de_sols(ocells, [{int(n): caixa for n, caixa in zip(f.tracker_id, f.xyxy) if int(n) in ocells} for f in fotogrames],
                               info.fps, filtres.confianca_minima)
    for numero, objecte in objectes.items():
        tipus, (seguretat, net, lloc, i) = objecte["tipus"], objecte["millor"]
        especie, confianca = vota(objecte["propostes"]) if tipus == OCELL else (tipus, seguretat)
        ajuda, moment = "", (objecte["primer_segon"] - MARGE_SO, objecte["ultim_segon"] + MARGE_SO)
        sentida = None
        if escolta is not None and tipus == OCELL and confianca < filtres.confianca_minima:
            vots = reparteix(objecte["propostes"])
            sentides = [(nom_sentit, nota) for nom_sentit, nota in escolta.sentides(*moment) if nom_sentit in vots]
            if sentides:
                ajuda = {"abans": [especie, round(confianca, 4)], "sentides": [[e, round(n, 4)] for e, n in sentides[:3]]}
                especie, confianca = so.ajuda(vots, dict(sentides))
                sentida = especie if especie in dict(sentides) else sentides[0][0]
        if tipus == OCELL and confianca >= filtres.confianca_minima:
            segurs[numero] = especie
        que = analitzador.decideix(tipus, (especie, confianca), mes, filtres)
        segons = objecte["fotogrames"] / info.fps
        if tipus == OCELL and que in AVISEN and segons < SEGONS_PER_AVISAR:
            que = DUBTOSA  # s'ha vist un moment: no avisa, però tampoc es perd
        # Una vigilada avisa sempre. I si l'ha ajudat el cant, el nom no surt només de la imatge.
        es_toquen = tipus == OCELL and que == INESPERADA and sentida is None and especie not in noms_segurs
        if es_toquen:
            que = DUBTOSA  # tocava un altre ocell, i cap de sol no té aquest nom: que ho miri una persona
            segurs.pop(numero, None)
        if segons < filtres.objectes[tipus].segons_minims:
            que = DESCARTAT  # es veu massa poc
        gent_a_prop = a_prop(gent, i, marge_persones(info.fps))
        # Un de petit que té nom i és dubtós perquè només s'ha vist un moment no es perd. En una foto, cap (docs/resultats.md, 3).
        no_es_veu = confianca < filtres.confianca_minima and max(net.size) < MASSA_PETIT
        if tipus == OCELL and que == DUBTOSA and not es_toquen and (no_es_veu or not es_podra_repassar(net, gent_a_prop, lloc[:2], analitzador)):
            que = DESCARTAT
        etiquetes[numero] = f"#{numero} {especie} {confianca:.2f} {que}"
        retall = ""
        if que in CARPETES:
            retall = f"{CARPETES[que]}/{prefix}{numero:04d}_{especie.replace(' ', '_')}_{confianca:.2f}.jpg"
            tapa(net, gent_a_prop, lloc[:2]).save(desti / retall)
            tros = escolta.per_desar(sentida, *moment) if sentida else None
            if tros is not None:
                a_desar[retall], ajuda["audio"] = tros, so_de(retall)
        files.append({"video": nom, "numero": numero, "objecte": tipus, "primer_segon": objecte["primer_segon"],
                      "fotogrames": objecte["fotogrames"], "vots": len(objecte["propostes"]), "proposada": especie,
                      "confianca": round(confianca, 4), "resultat": que, "data": "", "mes": mes or "", "retall": retall,
                      "so": ajuda and json.dumps(ajuda)})
    per_fotograma = [Counter(segurs.get(int(n)) for n in f.tracker_id) for f in fotogrames]
    junts = {especie: alhora([f[especie] for f in per_fotograma], info.fps) for especie in set(segurs.values())}
    for fila, numero in zip(files, objectes):
        fila["alhora"] = junts.get(segurs.get(numero)) or ""
    desa_trossos(video, a_desar, desti, dibuix=False)
    dibuixa(video, desti / f"{prefix}video.mp4", fotogrames, etiquetes, gent, linia)
    creuen = {} if linia is None else {
        NOMS[int(t)]: (linia.in_count_per_class.get(t, 0), linia.out_count_per_class.get(t, 0))
        for t in {*linia.in_count_per_class, *linia.out_count_per_class}}
    return files, len(fotogrames), creuen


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


def segueix(video, analitzador, cada, filtres, mes=None, linia=None, avanca=lambda: None, hora=None):
    """Primera passada. Retorna (objectes seguits, caixes de cada fotograma, persones de cada fotograma)."""
    info = sv.VideoInfo.from_video_path(str(video))
    # Un seguidor per tipus: si no, un gos podria heretar el número d'un ocell que passa per davant.
    seguidors = {tipus: crea_seguidor(info.fps, regla.confianca)
                 for tipus, regla in filtres.objectes.items() if filtres.es_mira(tipus)}
    objectes, numeros, fotogrames, persones_vistes, reflexos = {}, {}, [], [], Seguits(info.fps)
    for i, fotograma in enumerate(sv.get_video_frames_generator(str(video))):
        matriu = fotograma[:, :, ::-1].copy()  # el vídeo ve en BGR
        imatge = Image.fromarray(matriu)
        trobats = analitzador.detector.deteccions(imatge)
        persones_vistes.append(persones(trobats))
        es_miren = [(tipus, caixa, confianca) for tipus, caixa, confianca in trobats if tipus in seguidors
                    and not per_que_descarta(tipus, caixa, es_pot_seguir(confianca, filtres.objectes[tipus].confianca),
                                             imatge.size, filtres, mes, hora)]
        # Abans de seguir-los: si no, el número salta de l'ocell al seu reflex.
        ocells = [o for o in es_miren if o[0] == OCELL]
        fora = [ocells[j] for j in reflexos.mira(matriu, [caixa for _, caixa, _ in ocells])]
        es_miren = [o for o in es_miren if o not in fora]

        caixes, a_mirar = [], []
        for tipus, seguidor in seguidors.items():
            for numero, caixa, confianca in seguits_de([o for o in es_miren if o[0] == tipus], seguidor):
                numero = numeros.setdefault((tipus, numero), len(numeros))
                objecte = objectes.setdefault(numero, {
                    "tipus": tipus, "propostes": [], "moments": [], "fotogrames": 0, "primer_segon": round(i / info.fps, 1),
                    "millor": (0, None, None, None)})
                caixes.append((numero, tipus, caixa, confianca))
                # Mirar tots els fotogrames és lent i són gairebé iguals: un de cada uns quants.
                if objecte["fotogrames"] % cada == 0:
                    lloc = quadrat(caixa, *imatge.size)
                    retall = imatge.crop(lloc)
                    if tipus == OCELL:
                        a_mirar.append((objecte, retall))
                        objecte["moments"].append(i)
                    if confianca > objecte["millor"][0]:
                        objecte["millor"] = (confianca, retall, lloc, i)
                objecte["fotogrames"] += 1
                objecte["ultim_segon"] = i / info.fps
        for (objecte, _), proposta in zip(a_mirar, analitzador.identificador.identifica([r for _, r in a_mirar])):
            objecte["propostes"].append(proposta)
        fotogrames.append(per_dibuixar(caixes))
        if linia is not None:
            linia.trigger(fotogrames[-1])
        avanca()
    return objectes, fotogrames, persones_vistes


def per_dibuixar(caixes):
    if not caixes:
        return sv.Detections(xyxy=np.empty((0, 4)), confidence=np.empty(0), class_id=np.empty(0, dtype=int),
                             tracker_id=np.empty(0, dtype=int))
    numeros, tipus, llocs, confiances = zip(*caixes)
    return sv.Detections(xyxy=np.array(llocs), confidence=np.array(confiances),
                         class_id=np.array([COCO[t] for t in tipus]), tracker_id=np.array(numeros))


@contextmanager
def obre_sortida(desti, info):
    """Un vídeo per escriure, en H.264 si es pot: és el que saben reproduir els navegadors.

    El codificador és el de Windows. Si no hi és, o no admet la mida, es desa en MPEG-4 Part 2,
    que s'ha de mirar amb un reproductor.
    """
    sortida = cv2.VideoWriter(str(desti), cv2.CAP_MSMF, cv2.VideoWriter_fourcc(*"H264"), info.fps, info.resolution_wh)
    if not sortida.isOpened():
        sortida = cv2.VideoWriter(str(desti), cv2.VideoWriter_fourcc(*"mp4v"), info.fps, info.resolution_wh)
    try:
        yield sortida
    finally:
        sortida.release()


def dibuixa(video, desti, fotogrames, noms, persones_vistes, linia=None):
    """Segona passada: ara que ja se sap l'espècie de cada ocell, la dibuixa a tot el vídeo."""
    info = sv.VideoInfo.from_video_path(str(video))
    per_objecte = {"color_lookup": sv.ColorLookup.TRACK}
    caixes, cami = sv.BoxAnnotator(**per_objecte), sv.TraceAnnotator(trace_length=60, **per_objecte)
    etiquetes, dibuix_linia = sv.LabelAnnotator(**per_objecte), sv.LineZoneAnnotator()
    with obre_sortida(desti, info) as sortida:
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
            sortida.write(fotograma)


def marge_persones(fps):
    """Quants fotogrames abans i després es tapa una persona: un terç de segon."""
    return max(1, round(fps / 3))
