"""Compara els vídeos amb la regla dels reflexos i de les taques (RF-58) i sense.

Cada vídeo es mira dues vegades amb el sistema sencer i les mateixes deteccions: l'única cosa que canvia és la regla.
Els ocells s'han comptat a ull abans (dades/recompte_reflexos.csv).

Crea una carpeta a resultats/ amb el que troba el detector a cada fotograma, les caixes que la regla treu i, per cada passada,
la taula i els retalls de Repàs. Si es torna a cridar amb el mateix --desti, no torna a buscar el que ja ha trobat.

Ús: .venv/Scripts/python scripts/mesura_reflexos.py [VIDEO ...] [--desti CARPETA] [--processador]
"""
import argparse
import csv
import json
import os
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))


class Repeteix:
    """El detector, que recorda què ha trobat a cada fotograma perquè les dues passades mirin el mateix."""

    def __init__(self, detector, trobats):
        self.confirma, self.detector, self.trobats, self.i = detector.confirma, detector, trobats, 0

    def deteccions(self, imatge):
        if self.i == len(self.trobats):
            self.trobats.append([(tipus, [float(v) for v in caixa], float(c)) for tipus, caixa, c in self.detector.deteccions(imatge)])
        self.i += 1
        return [(tipus, tuple(caixa), c) for tipus, caixa, c in self.trobats[self.i - 1]]


class Recorda:
    """L'identificador, que no torna a mirar un retall igual."""

    def __init__(self, identificador):
        self.identificador, self.vistos = identificador, {}

    def identifica(self, retalls):
        claus = [(r.size, r.tobytes()) for r in retalls]
        nous = {clau: retall for clau, retall in zip(claus, retalls) if clau not in self.vistos}
        if nous:
            self.vistos.update(zip(nous, self.identificador.identifica(list(nous.values()))))
        return [self.vistos[clau] for clau in claus]


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("videos", nargs="*", help="noms del full; si no se'n diu cap, tots")
    opcions.add_argument("--carpeta", type=Path, default=ARREL / "imatges" / "videos_reals" / "reflexos")
    opcions.add_argument("--desti", type=Path, default=ARREL / "resultats" / f"mesura_reflexos_{datetime.now():%Y%m%d_%H%M%S}")
    opcions.add_argument("--processador", action="store_true", help="sense la targeta gràfica: va unes deu vegades més a poc a poc")
    opcions = opcions.parse_args()
    if opcions.processador:
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
    from fauna import passada
    from fauna.analisi import Analitzador
    from fauna.filtres import Filtres
    from fauna.reflexos import Seguits
    with (ARREL / "dades" / "recompte_reflexos.csv").open(encoding="utf-8", newline="") as fitxer:
        files = {fila["fitxer"]: fila for fila in csv.DictReader(fitxer)}
    videos = opcions.videos or list(files)
    if dolents := [v for v in videos if v not in files or not (opcions.carpeta / v).is_file()]:
        sys.exit(f"Sense comptar, o no hi són: {', '.join(dolents)}")
    opcions.desti.mkdir(parents=True, exist_ok=True)

    filtres = Filtres()  # els de sempre: el que es mesura és el sistema
    analitzador = Analitzador(filtres.llindar())
    detector, analitzador.identificador = analitzador.detector, Recorda(analitzador.identificador)
    for video in videos:
        desades, tretes = opcions.desti / f"{Path(video).stem}.json", []
        analitzador.detector = Repeteix(detector, json.loads(desades.read_text(encoding="utf-8")) if desades.is_file() else [])
        analitzador.identificador.vistos.clear()

        class Apunta(Seguits):
            def mira(self, imatge, caixes):
                surten = super().mira(imatge, caixes)
                tretes.append([caixes[j] for j in sorted(surten)])
                return surten
        sense = {"Seguits": lambda fps: SimpleNamespace(mira=lambda imatge, caixes: set()), "es_simetric": lambda retall: False, "MASSA_PETIT": 0}
        for nom, canvis in ("sense", sense), ("amb", {"Seguits": Apunta}):
            analitzador.detector.i, desti = 0, opcions.desti / f"{Path(video).stem}_{nom}"
            if desti.exists():
                shutil.rmtree(desti)
            passada.prepara(desti)
            with mock.patch.multiple(passada, **canvis):
                objectes, _, _ = passada.mira_video(opcions.carpeta / video, video, "", analitzador, filtres, desti, mes=5)
            if nom == "sense":
                desades.write_text(json.dumps(analitzador.detector.trobats), encoding="utf-8")
            with (desti / "taula.csv").open("w", encoding="utf-8", newline="") as fitxer:
                taula = csv.DictWriter(fitxer, fieldnames=passada.COLUMNES_VIDEO)
                taula.writeheader()
                taula.writerows(objectes)
            quants = {o["proposada"]: o["alhora"] for o in objectes if o["alhora"]}
            print(f"{video}, {nom}: {len(objectes)} números, {dict(Counter(o['resultat'] for o in objectes))}, alhora {quants}, "
                  f"n'hi ha {files[video]['alhora'] or '?'}", flush=True)
        (opcions.desti / f"{Path(video).stem}_tretes.json").write_text(json.dumps(tretes), encoding="utf-8")
        print(f"  la regla treu {sum(map(len, tretes))} caixes de {sum(t[0] == 'ocell' for f in analitzador.detector.trobats for t in f)}", flush=True)


if __name__ == "__main__":
    main()
