"""Quina part dels ocells es troba quan fan de 16 a 130 píxels en una imatge de 1.920 x 1.080 (RF-51).

Cada ocell es retalla d'una foto, es redueix i es posa sobre canyís, arròs o aigua. A cada escena hi ha també un tros de planta posat de la
mateixa manera: el que s'hi trobi és culpa d'haver-l'hi enganxat. No és el mateix que un ocell llunyà de veritat.
Ús: .venv/Scripts/python scripts/mesura_petits.py [--requadre]
  --requadre: amb el tros de foto que envolta l'ocell, i no només la seva silueta. Serveix per saber si el resultat depèn d'això.
"""
import argparse
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ARREL), str(ARREL / "scripts")]
from mesura_condicions import jpeg, llegeix  # noqa: E402

AMPLE, ALT, QUANTS, LLINDARS = 1920, 1080, 70, (0.1, 0.2, 0.3, 0.4)
LLARGS = (16, 24, 32, 40, 60, 90, 130)
# Canyís, arròs, balca i nenúfars, sense horitzó ni cap animal: repassats a ull.
FONS = (
    "Phragmites_australis/5938151231", "Phragmites_australis/5938196686", "Oryza_sativa/6519973631", "Typha_latifolia/5938099021",
    "Typha_latifolia/5938447455", "Arundo_donax/5938317279", "Arundo_donax/6130180774", "Nymphaea_alba/6234320336",
    "Nymphaea_alba/6253325366", "Nymphaea_alba/6320077674", "Nymphaea_alba/6320199947", "Nymphaea_alba/6353248365",
    "Iris_pseudacorus/6133349824", "Iris_pseudacorus/6147298350", "Iris_pseudacorus/6147692460")


def obre(cami):
    with Image.open(cami) as imatge:
        return imatge.convert("RGB")


def escena(foto):
    """La foto repetida com en un mirall fins a omplir la imatge: així no perd detall."""
    x = np.asarray(foto)
    x = np.concatenate([x, x[:, ::-1]], 1)
    x = np.concatenate([x, x[::-1]], 0)
    return Image.fromarray(np.tile(x, (ALT // x.shape[0] + 1, AMPLE // x.shape[1] + 1, 1))[:ALT, :AMPLE])


def silueta(foto, caixa):
    """On hi ha l'ocell i no el fons, de 0 a 255. None si no se sap separar. Es mira en petit: després encara es redueix més."""
    escala = 200 / max(caixa[2] - caixa[0], caixa[3] - caixa[1])
    x1, y1, x2, y2 = (round(v * escala) for v in caixa)
    petita = np.asarray(foto.resize([round(v * escala) for v in foto.size], Image.LANCZOS))[:, :, ::-1].copy()
    mascara = np.zeros(petita.shape[:2], np.uint8)
    cv2.setRNGSeed(1)
    cv2.grabCut(petita, mascara, (x1, y1, x2 - x1, y2 - y1), np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_RECT)
    dins = np.isin(mascara, (cv2.GC_FGD, cv2.GC_PR_FGD))
    part = dins.sum() / ((x2 - x1) * (y2 - y1))
    return Image.fromarray((dins * 255).astype(np.uint8)).resize(foto.size, Image.BILINEAR) if 0.2 < part < 0.85 else None


def enganxa(fons, foto, caixa, llarg, centre, forma=None):
    """Posa el que hi ha a la caixa: la forma o, si no n'hi ha, amb un marge que s'esvaeix. Retorna on ha quedat."""
    x1, y1, x2, y2 = caixa
    marge, escala = 0.35 * max(x2 - x1, y2 - y1), llarg / max(x2 - x1, y2 - y1)
    fora = [round(v) for v in (max(0, x1 - marge), max(0, y1 - marge), min(foto.width, x2 + marge), min(foto.height, y2 + marge))]
    petit = foto.crop(fora).resize([max(3, round((fora[i + 2] - fora[i]) * escala)) for i in (0, 1)], Image.LANCZOS)
    dins = [(x1 - fora[0]) * escala, (y1 - fora[1]) * escala, (x2 - fora[0]) * escala, (y2 - fora[1]) * escala]

    def rampa(quants, a, b):
        i = np.arange(quants) + 0.5
        return np.clip(np.minimum((i / max(a, 1)), (quants - i) / max(quants - b, 1)), 0, 1)
    mascara = np.minimum.outer(rampa(petit.height, dins[1], dins[3]), rampa(petit.width, dins[0], dins[2]))
    if forma:
        mascara = np.asarray(forma.crop(fora).resize(petit.size, Image.LANCZOS)) / 255
    x, y = round(centre[0] - petit.width / 2), round(centre[1] - petit.height / 2)
    fons.paste(petit, (x, y), Image.fromarray((mascara * 255).astype(np.uint8)))
    return x + dins[0], y + dins[1], x + dins[2], y + dins[3]


def es_ell(caixa, lloc):
    llarg = max(lloc[2] - lloc[0], lloc[3] - lloc[1])
    fa = max(caixa[2] - caixa[0], caixa[3] - caixa[1])
    lluny = max(abs(caixa[i] + caixa[i + 2] - lloc[i] - lloc[i + 2]) / 2 for i in (0, 1))
    return lluny < llarg / 2 and 0.4 < fa / llarg < 2.5


def per_trossos(detector, imatge, costat, minim):
    """RF-DETR amb trossos més petits que els de l'aplicació: cada ocell hi surt més gran."""
    from fauna.detector import COCO, OCELL, ajunta

    def talls(llarg):
        quants = max(1, -(-(llarg - 96) // (costat - 96)))
        return [round(i * (llarg - costat) / max(1, quants - 1)) for i in range(quants)]
    trossos = [(x, y, x + costat, y + costat) for y in talls(ALT) for x in talls(AMPLE)]
    trobats = detector.numeros([imatge.crop(t) for t in trossos], minim)
    situats = [(t, [(OCELL, (c[0] + t[0], c[1] + t[1], c[2] + t[0], c[3] + t[1]), s) for n, c, s in objectes if n == COCO[OCELL]])
               for t, objectes in zip(trossos, trobats)]
    return [(c, s) for _, c, s in ajunta([], situats, (AMPLE, ALT))]


def main():
    opcions = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcions.add_argument("--requadre", action="store_true")
    requadre = opcions.parse_args().requadre
    from fauna.animals import DetectorAnimals
    from fauna.detector import COCO, OCELL, Detector

    atzar, detector, animals = random.Random(51), Detector(min(LLINDARS)), DetectorAnimals()
    fons = [obre(ARREL / "imatges" / f"{f}.jpg") for f in FONS]
    ocells, files = [], [f for f in llegeix("fotos.csv") if (ARREL / "imatges" / f["fitxer"]).is_file()]
    atzar.shuffle(files)
    for fila in files:
        foto = obre(ARREL / "imatges" / fila["fitxer"])
        bons = [c for n, c, s in detector.numeros([foto], 0.6)[0] if n == COCO[OCELL]]
        # Un de sol i sencer, i prou gros per reduir-lo
        if len(bons) == 1 and max(bons[0][2] - bons[0][0], bons[0][3] - bons[0][1]) > 120 and bons[0][0] > 3 and bons[0][1] > 3 \
                and bons[0][2] < foto.width - 3 and bons[0][3] < foto.height - 3 \
                and (forma := silueta(foto, bons[0])):
            ocells.append((foto, bons[0], None if requadre else forma))
        if len(ocells) == QUANTS:
            break
    print(len(ocells), "ocells,", len(fons), "fons", flush=True)

    maneres = {
        "RF-DETR, com ara": lambda i: [(c, s) for t, c, s in detector.deteccions(i) if t == OCELL],
        "RF-DETR, trossos de 640": lambda i: per_trossos(detector, i, 640, min(LLINDARS)),
        "RF-DETR, trossos de 480": lambda i: per_trossos(detector, i, 480, min(LLINDARS)),
        "Grounding DINO": lambda i: [(c, s) for _, c, s in animals.deteccions(i, 0.15)],
    }
    feina = [(o, llarg) for o in ocells for llarg in LLARGS]
    atzar.shuffle(feina)
    escenes, seguretats, enganys, falses, temps = 0, defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(float)
    for i in range(0, len(feina), 5):
        imatge, posats = escena(atzar.choice(fons)), []
        llocs = [(320 + 640 * a + atzar.uniform(-150, 150), 270 + 540 * b + atzar.uniform(-120, 120)) for a in range(3) for b in range(2)]
        atzar.shuffle(llocs)
        for ((foto, caixa, forma), llarg), lloc in zip(feina[i:i + 5], llocs):
            posats.append((llarg, enganxa(imatge, foto, caixa, llarg, lloc, forma)))
        planta, llarg = atzar.choice(fons), atzar.choice(LLARGS)
        engany = enganxa(imatge, planta, (planta.width * .3, planta.height * .35, planta.width * .7, planta.height * .65), llarg, llocs[5])
        imatge, escenes = jpeg(imatge), escenes + 1
        for nom, mira in maneres.items():
            inici = time.perf_counter()
            trobats = mira(imatge)
            temps[nom] += time.perf_counter() - inici
            for llarg, lloc in posats:
                seguretats[nom, llarg].append(max([s for c, s in trobats if es_ell(c, lloc)], default=0))
            enganys[nom].append(max([s for c, s in trobats if es_ell(c, engany)], default=0))
            falses[nom].append([s for c, s in trobats if not any(es_ell(c, lloc) for _, lloc in posats) and not es_ell(c, engany)])
        if i == 0:
            imatge.save(ARREL / "resultats" / f"petits{'_requadre' * requadre}.jpg")
    for nom in maneres:
        print(f"\n{nom}: {temps[nom] / escenes * 1000:.0f} ms per imatge\nllindar | " + " | ".join(f"{x} px" for x in LLARGS) + " | tros sense ocell | caixes falses per imatge: mitjana, mediana")
        for llindar in LLINDARS:
            sobren = [sum(s >= llindar for s in imatge) for imatge in falses[nom]]
            print(f"{llindar:7} | " + " | ".join(f"{np.mean([s >= llindar for s in seguretats[nom, x]]):4.0%}" for x in LLARGS)
                  + f" | {np.mean([s >= llindar for s in enganys[nom]]):4.0%} | {np.mean(sobren):.2f}, {np.median(sobren):.0f}")


if __name__ == "__main__":
    main()
