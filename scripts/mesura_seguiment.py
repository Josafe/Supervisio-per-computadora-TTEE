"""Compara quants ocells hi ha en un vídeo amb quants números els dona el seguiment.

Fa servir vídeos que no s'han mirat per ajustar-lo, i ocells comptats a ull abans
(dades/recompte_seguiment.csv). Només troba i segueix: no mira l'espècie, perquè el
seguiment no la fa servir.

Crea una carpeta a resultats/ amb un .json per vídeo: les caixes i els números de cada fotograma.

Ús: .venv/Scripts/python scripts/mesura_seguiment.py [VIDEO ...] [--desti CARPETA]
"""
import argparse
import csv
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.detector import OCELL, Detector  # noqa: E402
from fauna.filtres import Filtres  # noqa: E402
from fauna.passada import info_video, segueix  # noqa: E402
from fauna.recompte import alhora  # noqa: E402
from fauna.seguiment import SEGONS_PER_AVISAR  # noqa: E402


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("videos", nargs="*", help="noms del full; si no se'n diu cap, tots")
    opcions.add_argument("--carpeta", type=Path, default=ARREL / "imatges" / "videos_reals" / "nous")
    opcions.add_argument("--desti", type=Path, default=ARREL / "resultats" / f"mesura_seguiment_{datetime.now():%Y%m%d_%H%M%S}")
    opcions = opcions.parse_args()
    with (ARREL / "dades" / "recompte_seguiment.csv").open(encoding="utf-8", newline="") as fitxer:
        files = {fila["fitxer"]: fila for fila in csv.DictReader(fitxer)}
    if dolents := [v for v in opcions.videos if v not in files]:
        sys.exit(f"Sense comptar: {', '.join(dolents)}")
    videos = opcions.videos or list(files)
    if falten := [v for v in videos if not (opcions.carpeta / v).is_file()]:
        sys.exit(f"No hi són: {', '.join(falten)}")
    opcions.desti.mkdir(parents=True, exist_ok=True)

    filtres = Filtres()  # els de sempre: el que es mesura és el sistema
    analitzador = SimpleNamespace(detector=Detector(filtres.llindar()),
                                  identificador=SimpleNamespace(identifica=lambda retalls: [[] for _ in retalls]))
    for video in videos:
        cami, fps = opcions.carpeta / video, info_video(opcions.carpeta / video).fps
        objectes, fotogrames, _ = segueix(cami, analitzador, 5, filtres)
        ocells = {n for n, objecte in objectes.items() if objecte["tipus"] == OCELL}
        caixes = [[[int(n), [round(v) for v in caixa], round(float(c), 3)]
                   for n, caixa, c in zip(f.tracker_id, f.xyxy, f.confidence) if int(n) in ocells] for f in fotogrames]
        dura = Counter(n for f in caixes for n, *_ in f)
        fila = files[video]
        junts = alhora([len(f) for f in caixes], fps)
        (opcions.desti / f"{cami.stem}.json").write_text(json.dumps({"fps": fps, "caixes": caixes}), encoding="utf-8")
        n_hi_ha = "no es poden comptar" if not fila["minim"] else fila["minim"] if fila["minim"] == fila["maxim"] else f"{fila['minim']} a {fila['maxim']}"
        print(f"{video}: n'hi ha {n_hi_ha}; números {len(ocells)}, de mig segon o més "
              f"{sum(d / fps >= SEGONS_PER_AVISAR for d in dura.values())}; alhora {fila['alhora'] or '?'}, en diu {junts}", flush=True)


if __name__ == "__main__":
    main()
