"""Mesura quant ajuda el cant quan una imatge és dubtosa, i quant pot enganyar (docs/resultats.md, 21).

Agafa les fotos etiquetades en què el model no està prou segur i les ajunta amb el que se sent a les gravacions de
dades/cants.csv. Dels ocells d'aquestes fotos no hi ha gravacions: la seguretat del seu cant és una de les que ha
tret el model quan sí que sentia l'espècie bona. És una simulació, no una prova amb vídeos reals.

Ús: python scripts/mesura_ajuda.py
"""
import csv
import random
import sys
from pathlib import Path

from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))

from fauna import so  # noqa: E402
from fauna.filtres import Filtres  # noqa: E402
from fauna.identificador import Identificador, carrega_llistes  # noqa: E402

VEGADES = 20
MINIMA = Filtres().confianca_minima


def llegeix(nom):
    with (ARREL / nom).open(encoding="utf-8", newline="") as fitxer:
        return list(csv.DictReader(fitxer))


def main():
    llistes, atzar = carrega_llistes(), random.Random(1)
    oient = so.Oient([*llistes.ocells, *llistes.altres])
    cants = [(c["especie"], dict(oient.escolta(ARREL / "imatges" / "cants" / c["fitxer"]).sentides()))
             for c in llegeix("dades/cants.csv")]
    bones = [sentides[especie] for especie, sentides in cants if especie in sentides]

    identificador = Identificador(llistes.ocells, llistes.altres)
    fotos = [f for nom in ("fotos", "invasores") for f in llegeix(f"imatges/{nom}.csv")]
    imatges = [Image.open(ARREL / "imatges" / f["fitxer"]).convert("RGB") for f in fotos]
    vots = [(f["especie"], dict(p)) for f, p in zip(fotos, identificador.identifica(imatges))]
    dubtoses = [(especie, v) for especie, v in vots if max(v.values()) < MINIMA]
    hi_surt = sum(especie in v for especie, v in dubtoses)
    print(f"{len(fotos)} fotos d'ocells, {len(dubtoses)} de dubtoses; en {hi_surt} la imatge proposa la bona")

    def prova(que, sentides_de):
        be = malament = 0
        for especie, v in dubtoses * VEGADES:
            quina, confianca = so.ajuda(v, sentides_de(especie))
            if confianca >= MINIMA:
                be += quina == especie
                malament += quina != especie
        print(f"  {que:42} ben resoltes {be / VEGADES:5.1f}   mal resoltes {malament / VEGADES:5.1f}")

    altres = [(quina, v, especie) for especie, v in dubtoses for quina in v if quina != especie]
    for so.UN_ALTRE in (0.1, 0.2, 0.3, 0.5):
        print(f"UN_ALTRE = {so.UN_ALTRE}")
        prova("canta l'ocell que es veu", lambda e: {**atzar.choice(cants)[1], e: atzar.choice(bones)})
        prova("canta qualsevol altre animal", lambda e: {n: c for n, c in atzar.choice(cants)[1].items() if n != e})
        enganys = 0
        for quina, v, _ in altres:
            enganys += so.ajuda(v, {quina: 0.9})[1] >= MINIMA
        print(f"  canta fort una altra de les que la imatge proposa: s'equivoca en {enganys} de {len(altres)}")


if __name__ == "__main__":
    main()
