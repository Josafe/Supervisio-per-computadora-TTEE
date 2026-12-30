"""Una càmera simulada recorre un paisatge dibuixat, amb els models de veritat: què hi troba, i què s'inventa (RF-51).

El paisatge són files de canyís, arròs i nenúfars, una darrere l'altra fins a 400 metres, i ocells retallats de fotos, cada un a la seva
distància i amb la seva mida. La càmera s'hi mou per ONVIF, amb scripts/camera_simulada_ptz.py. És una volta sencera, amb els ocells quiets.
No hi ha res que els tapi, ni boira, ni vent: amb una càmera de veritat anirà pitjor.

Compara els trossos petits amb els de 1.280 píxels de la resta de l'aplicació, sobre els mateixos paisatges.
Ús: .venv/Scripts/python scripts/mesura_guaita.py [--voltes N]
"""
import argparse
import csv
import math
import random
import sys
import time
from collections import Counter
from pathlib import Path
from threading import Event

import numpy as np
from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ARREL), str(ARREL / "scripts")]
from camera_simulada_ptz import CameraPtz  # noqa: E402
from mesura_condicions import jpeg, llegeix  # noqa: E402
from mesura_petits import FONS, enganxa, es_ell, obre, silueta  # noqa: E402
from mesura_recorregut import OPTICA, Ocell, caixa  # noqa: E402

from fauna import guaita  # noqa: E402
from fauna.ptz import Ptz  # noqa: E402
from fauna.recorregut import Mirada, Recorregut, per_franges, recorre  # noqa: E402

ALCADA, A_PROP, LLUNY, DES, FINS, OCELLS = 10, 10, 400, -45, 45, 40
CANYES = 2.2  # metres
CEL = (186, 203, 219)


class Paisatge:
    def __init__(self, atzar, fotos):
        self.fons = [obre(ARREL / "imatges" / f"{f}.jpg") for f in FONS]
        self.fons = [f.crop((0, round(f.height * .35), f.width, f.height)) for f in self.fons]
        self.files, distancia = [], 700
        while distancia > 8:
            self.files.append((distancia, atzar.choice(self.fons)))
            distancia /= 1.18
        self.ocells = []
        for _ in range(OCELLS):
            distancia, (especie, metres, foto, on, forma) = math.sqrt(atzar.uniform(A_PROP ** 2, LLUNY ** 2)), atzar.choice(fotos)
            ocell = Ocell(metres, distancia, atzar.uniform(DES, FINS), -math.degrees(math.atan(ALCADA / distancia)), 0, 0, 0, 0)
            self.ocells.append((especie, ocell, foto, on, forma))

    def imatge(self, mirada):
        vista = Image.new("RGB", (OPTICA.ample, OPTICA.alt), CEL)
        per_radian = OPTICA.ample * mirada.focal / OPTICA.sensor
        for distancia, foto in self.files:
            baix = OPTICA.alt / 2 + per_radian * math.tan(math.radians(mirada.tilt + math.degrees(math.atan(ALCADA / distancia))))
            alt = round(OPTICA.pixels(CANYES, distancia, mirada.focal))
            if alt < 2 or baix < 0 or baix - alt > OPTICA.alt or alt > 6000:
                continue
            ample = max(2, round(alt * foto.width / foto.height))
            x = np.asarray(foto.resize((ample, alt), Image.LANCZOS))
            x = np.concatenate([x, x[:, ::-1]], 1)
            inici = round(math.radians(mirada.pan) * per_radian - OPTICA.ample / 2) % x.shape[1]
            quants = (inici + OPTICA.ample) // x.shape[1] + 1
            fila = np.tile(x, (1, quants, 1))[:, inici:inici + OPTICA.ample]
            vista.paste(Image.fromarray(fila), (0, round(baix - alt)))
        for _, ocell, foto, on, forma in self.ocells:
            if c := caixa(mirada, ocell):
                centre = (c[0] + c[2]) / 2 * OPTICA.ample, (c[1] + c[3]) / 2 * OPTICA.alt
                enganxa(vista, foto, on, OPTICA.pixels(ocell.metres, ocell.distancia, mirada.focal), centre, forma)
        return jpeg(vista)

    def quin(self, mirada, objecte):
        """El número de l'ocell que hi ha en aquesta caixa, o None."""
        mida = OPTICA.ample, OPTICA.alt, OPTICA.ample, OPTICA.alt
        for i, (_, ocell, *_) in enumerate(self.ocells):
            c = caixa(mirada, ocell)
            if c and es_ell([v * m for v, m in zip(objecte["caixa"], mida)], [v * m for v, m in zip(c, mida)]):
                return i
        return None


def fotos_d_ocells(detector, atzar, quantes=60):
    from fauna.detector import COCO, OCELL
    with (ARREL / "dades" / "fitxes.csv").open(encoding="utf-8", newline="") as fitxer:
        llargs = {f["especie"]: float(f["llargada"]) / 100 for f in csv.DictReader(fitxer) if f["llargada"]}
    files, surten = [f for f in llegeix("fotos.csv") if f["especie"] in llargs], []
    atzar.shuffle(files)
    for fila in files:
        foto = obre(ARREL / "imatges" / fila["fitxer"])
        bons = [c for n, c, _ in detector.numeros([foto], 0.6)[0] if n == COCO[OCELL]]
        if len(bons) == 1 and max(bons[0][2] - bons[0][0], bons[0][3] - bons[0][1]) > 200 and bons[0][0] > 3 and bons[0][1] > 3 \
                and bons[0][2] < foto.width - 3 and bons[0][3] < foto.height - 3 and (forma := silueta(foto, bons[0])):
            surten.append((fila["especie"], llargs[fila["especie"]], foto, bons[0], forma))
        if len(surten) == quantes:
            break
    return surten


def volta(analitzador, fotos, llavor):
    paisatge, plega, compte = Paisatge(random.Random(llavor), fotos), Event(), Counter()
    camera = CameraPtz(velocitat=1000)
    ptz = Ptz(camera.adreca, optica=OPTICA).connecta()
    espera = ptz.espera
    ptz.espera = lambda mirada, plega: espera(mirada, plega, enfoca=0)
    recorregut = Recorregut(OPTICA, per_franges(OPTICA, ALCADA, LLUNY, A_PROP, DES, FINS))
    trobats, bons, dolents, falsos, errors = set(), set(), set(), [], []
    ull = guaita.Guaita(analitzador, lambda: paisatge.imatge(ptz.on_es()[0]), recorregut, lambda *_: None)
    objectes = ull.objectes

    def mira(mirada, a_prop):
        def apunta(imatge):
            vistos, gent = objectes(imatge)
            for o in vistos:
                i, (especie, seguretat) = paisatge.quin(mirada, o), o["propostes"][0]
                compte["ocell" if i is not None else "fals", o["que"]] += 1
                if i is not None:
                    trobats.add(i)
                    if o["que"] == "segur":
                        de_veritat = paisatge.ocells[i][0]
                        (bons if especie == de_veritat else dolents).add(i)
                        if especie != de_veritat:
                            errors.append(f"{de_veritat} -> {especie} {seguretat:.2f}, {o['pixels']:.0f} px")
                elif o["que"] == "segur":
                    falsos.append(f"{especie} {seguretat:.2f}, {o['pixels']:.0f} px")
            compte["acostaments" if a_prop else "mirades"] += 1
            compte["acostaments a res"] += a_prop and not any(paisatge.quin(mirada, o) is not None for o in vistos)
            return vistos, gent
        ull.objectes = apunta
        dubtes = ull.mira(mirada, a_prop)
        if recorregut.voltes and not recorregut.pendents and not dubtes:
            plega.set()
        return dubtes if not recorregut.voltes or a_prop or recorregut.numero == 0 else []
    try:
        recorre(ptz, recorregut, mira, plega)
    finally:
        camera.tanca()
    return paisatge, trobats, bons, dolents, falsos, errors, compte


def main():
    opcions = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcions.add_argument("--voltes", type=int, default=4)
    voltes = opcions.parse_args().voltes
    from fauna.analisi import Analitzador
    from fauna.detector import SOLAPEN, TROS
    analitzador, maneres = Analitzador(0.3), {"trossos petits": (guaita.COSTAT, guaita.SOLAPEN), "com ara": (TROS, SOLAPEN)}
    fotos, tot = fotos_d_ocells(analitzador.detector, random.Random(51)), {manera: Counter() for manera in maneres}
    for llavor in range(voltes):
        for manera, (guaita.COSTAT, guaita.SOLAPEN) in maneres.items():
            inici = time.time()
            paisatge, trobats, bons, dolents, falsos, errors, compte = volta(analitzador, fotos, llavor)
            tot[manera] += compte + Counter({"ocells": OCELLS, "trobats": len(trobats), "nom bo": len(bons), "nom dolent": len(dolents), "noms on no hi ha res": len(falsos)})
            for a, b in ((0, 100), (100, 200), (200, LLUNY)):
                hi_son = {i for i, (_, o, *_) in enumerate(paisatge.ocells) if a <= o.distancia < b}
                tot[manera] += Counter({f"de {a} a {b} m": len(hi_son), f"de {a} a {b} m, nom bo": len(hi_son & bons)})
            print(f"volta {llavor}, {manera}, {time.time() - inici:.0f} s. Noms on no hi ha res: {falsos}. Noms canviats: {errors}", flush=True)
    for nom, distancia, focal in (("lluny", 250, 90), ("a_prop", 40, 15)):
        paisatge.imatge(Mirada(0, -math.degrees(math.atan(ALCADA / distancia)), focal)).save(ARREL / "resultats" / f"guaita_{nom}.jpg")
    for manera, compte in tot.items():
        print(f"\n{manera}")
        for que, n in compte.items():
            print(f"   {que if isinstance(que, str) else ', '.join(que)}: {n}")


if __name__ == "__main__":
    main()
