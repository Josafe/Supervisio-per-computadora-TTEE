"""Tot el camí d'una càmera que recorre el paisatge, amb els models de veritat: es mou, n'arriba el vídeo tard, i es desa el que troba (RF-51).

El paisatge és el de scripts/mesura_guaita.py, però més estret, i la càmera i el vídeo són simulats. Els ocells no es mouen: a la segona volta no
s'hauria de desar res que ja s'hagués desat a la primera. La base de dades és d'usar i llençar.
Ús: .venv/Scripts/python scripts/mesura_patrulla.py [--voltes N] [--retard SEGONS]
"""
import argparse
import random
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from threading import Event

import numpy as np

ARREL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ARREL), str(ARREL / "scripts")]
import mesura_guaita  # noqa: E402
from camera_simulada import CameraViva  # noqa: E402
from camera_simulada_ptz import CameraPtz  # noqa: E402
from mesura_guaita import A_PROP, ALCADA, LLUNY, OPTICA, Paisatge, fotos_d_ocells  # noqa: E402

from fauna.basedades import BaseDades  # noqa: E402
from fauna.cua import Treballador  # noqa: E402
from fauna.filtres import Filtres  # noqa: E402
from fauna.guaita import Patrulla  # noqa: E402
from fauna.ptz import Abast, Ptz  # noqa: E402
from fauna.recorregut import Recorregut, per_franges  # noqa: E402
from fauna.video import CameraAmbVideo, Video  # noqa: E402

DES, FINS, OCELLS = -12, 12, 25
ALTRE_LLOC = 6  # diferència mitjana, de 0 a 255, entre la imatge agafada i la que tocava


def petita(imatge):
    return np.asarray(imatge.convert("L").resize((64, 36)), np.int16)


def main():
    opcions = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcions.add_argument("--voltes", type=int, default=2)
    opcions.add_argument("--retard", type=float, default=1.0)
    triades = opcions.parse_args()
    from fauna.analisi import Analitzador
    analitzador, compte = Analitzador(0.3), Counter()
    fotos = fotos_d_ocells(analitzador.detector, random.Random(51))
    mesura_guaita.DES, mesura_guaita.FINS, mesura_guaita.OCELLS = DES, FINS, OCELLS
    paisatge, plega = Paisatge(random.Random(7), fotos), Event()
    camera = CameraPtz(velocitat=1)
    ptz = Ptz(camera.adreca, optica=OPTICA).connecta()
    vista = Abast()
    viva = CameraViva(camera.on, lambda on: paisatge.imatge(vista.cap_a_graus(*on, OPTICA)), retard=triades.retard)
    video = Video(viva.adreca)
    espera = ptz.espera
    ptz.espera = lambda mirada, plega: espera(mirada, plega, enfoca=0)
    recorregut = Recorregut(OPTICA, per_franges(OPTICA, ALCADA, LLUNY, A_PROP, DES, FINS))

    def imatge():
        toca = petita(paisatge.imatge(ptz.on_es()[0]))
        with video.hi_ha:
            de_seguida = video.ultima and petita(video.ultima.to_image())
        bona = video.imatge()
        compte["imatges"] += 1
        compte["sense imatge"] += bona is None
        compte["d'un altre lloc"] += bona is not None and np.abs(petita(bona) - toca).mean() > ALTRE_LLOC
        compte["d'un altre lloc, si no s'esperés el vídeo"] += de_seguida is not None and np.abs(de_seguida - toca).mean() > ALTRE_LLOC
        return bona

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as carpeta:
        bd = BaseDades(Path(carpeta) / "resultats" / "fauna.db")
        treballador = Treballador(bd, Path(carpeta) / "entrades", Path(carpeta) / "resultats", lambda: analitzador)
        desats = []
        patrulla = Patrulla(treballador, bd.crea_camera("Mirador simulat", Filtres()), CameraAmbVideo(ptz, video), imatge, recorregut)
        mira, troba, apunta = patrulla.guaita.mira, patrulla.guaita.troba, treballador.apunta
        ara_mira = []

        def mira_i_compta(mirada, a_prop):
            ara_mira[:] = [mirada]
            compte["acostaments"] += a_prop
            dubtes = mira(mirada, a_prop)
            if recorregut.voltes >= triades.voltes and not recorregut.pendents and not dubtes:
                plega.set()
            return dubtes

        def troba_i_compta(mirada, imatge, gent, objectes):
            compte["ja decidits, amb repeticions"] += len(objectes)
            troba(mirada, imatge, gent, objectes)

        def apunta_i_compta(*dades):
            noves = apunta(*dades)
            for f in noves:
                x1, y1, x2, y2 = (f[k] / m for k, m in zip(("x1", "y1", "x2", "y2"), (OPTICA.ample, OPTICA.alt) * 2))
                i = paisatge.quin(ara_mira[0], {"caixa": (x1, y1, x2, y2)})
                desats.append((recorregut.voltes, f["resultat"], f["proposada"], f["confianca"], i))
            return noves
        patrulla.guaita.mira, patrulla.guaita.troba, treballador.apunta = mira_i_compta, troba_i_compta, apunta_i_compta
        inici = time.time()
        try:
            patrulla.engega(plega)
        finally:
            video.tanca()
            viva.tanca()
            camera.tanca()
        print(f"{triades.voltes} voltes, {time.time() - inici:.0f} s, {len(recorregut.mirades)} mirades per volta, vídeo {triades.retard} s tard, {OCELLS} ocells")
        for que, n in compte.items():
            print(f"   {que}: {n}")
        for vol, que, especie, confianca, i in desats:
            print(f"   volta {vol}: {que}, {especie} {confianca:.2f}, és {'res' if i is None else paisatge.ocells[i][0]} (ocell {i})")
        total, _ = bd.objectes(limit=500)
        print(f"   desats {total}, a Repàs {bd.casos()[1]}, ocells desats més d'un cop "
              f"{sum(n > 1 for i, n in Counter(d[4] for d in desats).items() if i is not None)}, de res {sum(d[4] is None for d in desats)}")


if __name__ == "__main__":
    main()
