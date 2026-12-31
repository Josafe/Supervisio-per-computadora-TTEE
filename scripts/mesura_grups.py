"""Mesura si el nombre d'ocells que troba el sistema en una foto serveix per dir quants n'hi ha (docs/resultats.md, 57).

Compara amb el recompte fet a ull abans, a dades/recompte_grups.csv i dades/recompte_videos.csv. Va amb el processador i no
amb la targeta gràfica: triga uns minuts, però no destorba l'aplicació ni res més.

    .venv/Scripts/python -X utf8 scripts/mesura_grups.py compta     troba els ocells i ho desa a resultats/grups.json
    .venv/Scripts/python -X utf8 scripts/mesura_grups.py anomena    hi afegeix l'espècie de cada un
    .venv/Scripts/python -X utf8 scripts/mesura_grups.py videos     quants n'hi ha alhora als vídeos, amb el seguiment
    .venv/Scripts/python -X utf8 scripts/mesura_grups.py            només torna a fer els números
"""
import argparse
import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
os.environ["CUDA_VISIBLE_DEVICES"] = ""
from PIL import Image, ImageOps  # noqa: E402

from fauna.detector import OCELL, quadrat  # noqa: E402
from fauna.recompte import alhora, llegeix_ocells  # noqa: E402

DESAT = ARREL / "resultats" / "grups.json"
MINIM = 0.2  # es desa des d'aquí, per poder provar llindars sense tornar a passar els models
FRANGES = ((1, 1), (2, 3), (4, 6), (7, 11), (12, 20), (21, 1000))


def fotos():
    """[(camí, ocells comptats, si és aproximat)]."""
    for full, carpeta, camp in (("recompte_grups.csv", "", "foto"), ("recompte_videos.csv", "videos_reals/fotogrames", "imatge")):
        with (ARREL / "dades" / full).open(encoding="utf-8", newline="") as fitxer:
            for fila in csv.DictReader(fitxer):
                yield ARREL / "imatges" / carpeta / fila[camp], llegeix_ocells(fila["ocells"]), fila["ocells"].startswith("~")


def obre(cami):
    with Image.open(cami) as oberta:
        return ImageOps.exif_transpose(oberta).convert("RGB")


def compta():
    from fauna.detector import Detector

    detector, tot = Detector(MINIM), []
    for cami, ocells, aproximat in fotos():
        imatge = obre(cami)
        fila = {"foto": cami.relative_to(ARREL).as_posix(), "ocells": ocells, "aproximat": aproximat, "mida": imatge.size}
        for nom, talls in (("normal", {}), ("trossos", {"costat": 640, "solapen": 128})):
            fila[nom] = [[*map(round, caixa), round(confianca, 3)]
                         for tipus, caixa, confianca in detector.deteccions(imatge, **talls) if tipus == OCELL]
        tot.append(fila)
        print(len(tot), cami.name, ocells, len(fila["normal"]), len(fila["trossos"]), flush=True)
    DESAT.write_text(json.dumps(tot), encoding="utf-8")


def anomena():
    from fauna.identificador import EBRE, Identificador, carrega_llistes

    llistes, tot = carrega_llistes(EBRE), json.loads(DESAT.read_text(encoding="utf-8"))
    identificador = Identificador(llistes.ocells, llistes.altres, llistes.plantes)
    for i, fila in enumerate(tot, 1):
        imatge = obre(ARREL / fila["foto"])
        seus = [c for c in fila["normal"] if c[4] >= 0.3]
        proposades = identificador.identifica([imatge.crop(quadrat(c[:4], *imatge.size)) for c in seus]) if seus else []
        fila["especies"] = [[(e, round(float(v), 3)) for e, v in p[:3]] for p in proposades]
        print(i, len(seus), flush=True)
    DESAT.write_text(json.dumps(tot), encoding="utf-8")


class SenseNoms:
    """Per seguir els ocells d'un vídeo sense dir de quina espècie són, que és la part lenta."""

    def __init__(self, detector):
        self.detector, self.identificador = detector, self

    def identifica(self, retalls):
        return [[("ocell", 1.0)] for _ in retalls]


def videos():
    """Quants n'hi ha alhora en un vídeo, amb el mateix seguiment que l'aplicació. Només els primers segons: va amb el processador."""
    import supervision as sv

    from fauna import passada
    from fauna.detector import Detector
    from fauna.filtres import Filtres

    filtres = Filtres()
    analitzador, tots = SenseNoms(Detector(filtres.llindar())), sv.get_video_frames_generator
    for nom, inici, quants, hi_ha in (("platja", 0, 150, "7"), ("arpella", 350, 200, "1"), ("gavia", 900, 150, "1 i un de mort"), ("cigonyes", 0, 150, "12 al segon 3,8")):
        video = ARREL / "imatges" / "videos_reals" / f"{nom}.webm"
        passada.sv.get_video_frames_generator = lambda cami: tots(cami, start=inici, end=inici + quants)
        fps = sv.VideoInfo.from_video_path(str(video)).fps
        objectes, fotogrames, _ = passada.segueix(video, analitzador, 5, filtres)
        comptes = [sum(objectes[int(n)]["tipus"] == OCELL for n in f.tracker_id) for f in fotogrames]
        print(f"{nom}: n'hi ha {hi_ha}. Alhora {alhora(comptes, fps)}, màxim d'un fotograma {max(comptes)}, números donats {len(objectes)}", flush=True)


def taula(tot):
    for nom in ("normal", "trossos"):
        for llindar in (0.3, 0.4, 0.5):
            print(f"\n{nom}, seguretat {llindar}: ocells | fotos | comptats | trobats | exacte | més d'un de diferència | en diu de més")
            for de, fins in FRANGES:
                files = [f for f in tot if de <= f["ocells"] <= fins]
                diu = [sum(c[4] >= llindar for c in f[nom]) for f in files]
                difs = [d - f["ocells"] for d, f in zip(diu, files)]
                if files:
                    print(f"  {de}-{fins} | {len(files)} | {sum(f['ocells'] for f in files)} | {sum(diu)} | {sum(d == 0 for d in difs)} | "
                          f"{sum(abs(d) > 1 for d in difs)} | {sum(d > 0 for d in difs)}")
    print("\nNoms diferents en un mateix grup, amb 0,3:")
    for f in tot:
        segurs = [e[0] for e in f.get("especies", []) if e]
        if len(segurs) > 1:
            noms = Counter(e for e, v in segurs if v >= 0.6)
            print(f"  {f['foto']}: {f['ocells']} ocells, {len(segurs)} trobats, segurs {dict(noms)}, dubtosos {sum(v < 0.6 for _, v in segurs)}")


def per_especie(tot):
    """El número que surt a la pantalla: els de la mateixa espècie, prou segurs. Sense les fotos amb més d'una espècie."""
    from fauna.recompte import SEGUR

    with (ARREL / "dades" / "recompte_grups.csv").open(encoding="utf-8") as fitxer:
        soles = {f"imatges/{f['foto']}" for f in csv.DictReader(fitxer) if not f["barreja"]}
    print("\nEl número de la pantalla: ocells | fotos | comptats | diu | exacte | en diu de més")
    for de, fins in ((1, 3), (4, 11), (12, 1000)):
        files = []
        for f in tot:
            if f["foto"] in soles and de <= f["ocells"] <= fins:
                especie = f["foto"].split("/")[1].replace("_", " ")
                segurs = [c for c in f["normal"] if c[4] >= 0.3]
                files.append((f["ocells"], sum(c[4] >= SEGUR and p[0][0] == especie and p[0][1] >= 0.6 for c, p in zip(segurs, f["especies"]))))
        print(f"  {de}-{fins} | {len(files)} | {sum(o for o, _ in files)} | {sum(n for _, n in files)} | {sum(o == n for o, n in files)} | {sum(n > o for o, n in files)}")


if __name__ == "__main__":
    opcions = argparse.ArgumentParser()
    opcions.add_argument("pas", nargs="?", choices=("compta", "anomena", "videos"), help="sense dir-ho, només fa els números")
    if pas := opcions.parse_args().pas:
        {"compta": compta, "anomena": anomena, "videos": videos}[pas]()
    tot = json.loads(DESAT.read_text(encoding="utf-8"))
    taula(tot)
    if all("especies" in f for f in tot):
        per_especie(tot)
