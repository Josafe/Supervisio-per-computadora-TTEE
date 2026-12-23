"""Revisa una carpeta de fotos i separa els avisos de la cua de revisió (RF-4).

Crea una carpeta nova a resultats/ amb:
  taula.csv   una fila per ocell trobat
  avisos/     retalls dels ocells «inesperada» o «vigilada»
  cua/        retalls dels ocells «dubtosa», o «sense_data» si el resultat depèn del mes

El mes surt de la data de la foto (EXIF). Si no en té, es pot donar amb --mes.

Ús: .venv/Scripts/python scripts/revisa.py CARPETA [--mes 5]
"""
import argparse
import csv
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.avisos import carrega_llista, classifica  # noqa: E402
from fauna.detector import Detector, quadrat  # noqa: E402
from fauna.identificador import Identificador, carrega_vigilats, noms_possibles  # noqa: E402
from fauna.revisio import A_LA_CUA, AVISEN, resultat  # noqa: E402

EXTENSIONS = {".jpg", ".jpeg", ".png"}
CARPETES = {**dict.fromkeys(AVISEN, "avisos"), **dict.fromkeys(A_LA_CUA, "cua")}
COLUMNES = ["foto", "ocell", "mes", "proposada", "confianca", "resultat", "vigilada",
            "x1", "y1", "x2", "y2", "altres"]


def mes_de_la_foto(imatge):
    """Mes en què es va fer la foto, o None si no ho diu."""
    exif = imatge.getexif()
    data = exif.get_ifd(0x8769).get(0x9003) or exif.get(0x0132)  # DateTimeOriginal o DateTime
    try:
        return datetime.strptime(str(data)[:10], "%Y:%m:%d").month
    except ValueError:
        return None


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("carpeta", type=Path)
    opcions.add_argument("--mes", type=int, choices=range(1, 13), help="per a les fotos sense data")
    opcions = opcions.parse_args()
    fotos = sorted(f for f in opcions.carpeta.rglob("*") if f.suffix.lower() in EXTENSIONS)
    if not fotos:
        sys.exit(f"No hi ha cap foto a {opcions.carpeta}")

    llista, vigilats = carrega_llista(), carrega_vigilats()
    try:
        classifica("", 1, 0.0, llista)
    except NotImplementedError:
        sys.exit("Falta escriure classifica() a fauna/avisos.py")

    detector, identificador = Detector(), Identificador(noms_possibles(llista, vigilats))
    desti = ARREL / "resultats" / f"revisio_{datetime.now():%Y%m%d_%H%M%S}"
    for carpeta in ("avisos", "cua"):
        (desti / carpeta).mkdir(parents=True)

    recompte, amb_avis, amb_cua, sense_ocell, illegibles = Counter(), 0, 0, 0, []
    with (desti / "taula.csv").open("w", newline="", encoding="utf-8") as fitxer:
        taula = csv.DictWriter(fitxer, fieldnames=COLUMNES)
        taula.writeheader()
        for numero, foto in enumerate(fotos, 1):
            try:
                with Image.open(foto) as oberta:
                    mes = mes_de_la_foto(oberta) or opcions.mes
                    imatge = ImageOps.exif_transpose(oberta).convert("RGB")
            except (OSError, UnidentifiedImageError):
                illegibles.append(foto)
                continue
            caixes = [caixa for caixa, _ in detector.ocells(imatge)]
            retalls = [imatge.crop(quadrat(caixa, *imatge.size)) for caixa in caixes]
            resultats = set()
            for i, (caixa, retall, proposades) in enumerate(
                    zip(caixes, retalls, identificador.identifica(retalls)), 1):
                especie, confianca = proposades[0]
                que = resultat(especie, mes, confianca, llista, vigilats)
                resultats.add(que)
                recompte[que] += 1
                taula.writerow({
                    "foto": foto.relative_to(opcions.carpeta).as_posix(), "ocell": i, "mes": mes or "",
                    "proposada": especie, "confianca": round(confianca, 4), "resultat": que,
                    "vigilada": "si" if especie in vigilats else "no",
                    **{k: round(v) for k, v in zip(("x1", "y1", "x2", "y2"), caixa)},
                    "altres": "; ".join(nom for nom, _ in proposades[1:]),
                })
                if que in CARPETES:
                    nom = f"{numero:05d}_{i:02d}_{especie.replace(' ', '_')}_{confianca:.2f}.jpg"
                    retall.save(desti / CARPETES[que] / nom)
            sense_ocell += not caixes
            amb_avis += bool(resultats & AVISEN)
            amb_cua += not resultats & AVISEN and bool(resultats & A_LA_CUA)

    print(f"{len(fotos)} fotos, {sum(recompte.values())} ocells: {dict(recompte)}")
    print(f"Fotos amb avis: {amb_avis}. Fotos a la cua: {amb_cua}. Fotos sense cap ocell: {sense_ocell}")
    for foto in illegibles:
        print(f"No s'ha pogut obrir: {foto}")
    print(f"Resultats a {desti}")


if __name__ == "__main__":
    main()
