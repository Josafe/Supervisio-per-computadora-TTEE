"""Mira si a la foto de cada fitxa hi surt l'animal que diu (RF-35). Les que no, s'apunten a mà a dades/fotos_tretes.csv.

Ús:  .venv/Scripts/python scripts/comprova_fitxes.py resultats/fotos_fitxes.csv
"""
import csv
import sys
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))

from PIL import Image

from fauna.fitxes import carrega_fitxes, fitxer_foto
from fauna.identificador import Identificador, carrega_llistes

QUANTES = 20


def main():
    especies = [e for e, f in carrega_fitxes().items() if f["foto"] and fitxer_foto(e).exists()]
    llistes = carrega_llistes()
    identificador, files = Identificador(llistes.ocells, llistes.altres), []
    for i in range(0, len(especies), 64):
        lot = especies[i:i + 64]
        imatges = [Image.open(fitxer_foto(e)).convert("RGB") for e in lot]
        for especie, propostes in zip(lot, identificador.identifica(imatges, QUANTES, tots=True)):
            noms = [nom for nom, _ in propostes]
            files.append({"especie": especie, "lloc": noms.index(especie) + 1 if especie in noms else "", "primera": noms[0],
                          "confianca": f"{propostes[0][1]:.2f}"})
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fitxer:
        sortida = csv.DictWriter(fitxer, files[0])
        sortida.writeheader()
        sortida.writerows(sorted(files, key=lambda f: f["lloc"] or QUANTES + 1, reverse=True))
    for fins in (1, 5, QUANTES):
        print(f"l'espècie és entre les {fins} primeres: {sum(1 for f in files if f['lloc'] and f['lloc'] <= fins)} de {len(files)}")


if __name__ == "__main__":
    main()
