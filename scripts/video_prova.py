"""Fa vídeos de prova a partir de les fotos: una de cada espècie.

La càmera passa per sobre de la foto, amb soroll i canvis de llum a cada fotograma.
No és un vídeo de veritat, perquè l'ocell no es mou, però serveix per comprovar el
seguiment i la votació. Els desa a imatges/videos/.

Ús: .venv/Scripts/python scripts/video_prova.py
"""
import csv
from pathlib import Path

import cv2
import numpy as np

IMATGES = Path(__file__).resolve().parent.parent / "imatges"
FOTOGRAMES, FPS, AMPLADA_MAXIMA = 45, 15, 960


def fotos_de_prova():
    """La segona foto de cada espècie, per no triar-les a mà."""
    per_especie = {}
    for llista in ("fotos.csv", "invasores.csv"):
        with (IMATGES / llista).open(encoding="utf-8", newline="") as fitxer:
            for foto in csv.DictReader(fitxer):
                per_especie.setdefault(foto["especie"], []).append(foto["fitxer"])
    return {especie: fitxers[1] for especie, fitxers in per_especie.items()}


def fes_video(foto, desti, atzar):
    imatge = cv2.imdecode(np.fromfile(foto, dtype=np.uint8), cv2.IMREAD_COLOR)
    alt, ample = imatge.shape[:2]
    finestra_x, finestra_y = int(ample * 0.8), int(alt * 0.8)
    escala = min(1, AMPLADA_MAXIMA / finestra_x)
    mida = (int(finestra_x * escala) // 2 * 2, int(finestra_y * escala) // 2 * 2)
    sortida = cv2.VideoWriter(str(desti), cv2.VideoWriter_fourcc(*"mp4v"), FPS, mida)
    if not sortida.isOpened():
        raise RuntimeError(f"No es pot escriure {desti}")
    for i in range(FOTOGRAMES):
        avenc = i / (FOTOGRAMES - 1)
        x, y = int((ample - finestra_x) * avenc), int((alt - finestra_y) * (1 - avenc))
        fotograma = cv2.resize(imatge[y:y + finestra_y, x:x + finestra_x], mida, interpolation=cv2.INTER_AREA)
        fotograma = fotograma * atzar.uniform(0.7, 1.2) + atzar.normal(0, 12, fotograma.shape)
        sortida.write(np.clip(fotograma, 0, 255).astype(np.uint8))
    sortida.release()


def main():
    (IMATGES / "videos").mkdir(exist_ok=True)
    atzar = np.random.default_rng(0)
    fotos = fotos_de_prova()
    for especie, fitxer in fotos.items():
        fes_video(IMATGES / fitxer, IMATGES / "videos" / f"{especie.replace(' ', '_')}.mp4", atzar)
    print(f"{len(fotos)} videos a {IMATGES / 'videos'}")


if __name__ == "__main__":
    main()
