"""Un ocell que en toca un altre pot rebre el nom d'un de tercer, perquè al retall hi surten tots dos (RF-59).

Dos esplugabous borrosos que es tocaven van sortir com un pelicà, amb un 72 % (docs/resultats.md, 62).
"""
import numpy as np

from fauna.seguiment import SEGONS_PER_AVISAR, vota

TOCA = 0.2  # la part de la seva caixa que tapa la d'un altre
AL_VOLTANT = 0.5  # segons abans i després: quan es toquen, el detector de vegades en fa una sola caixa


def tocats(caixes):
    """Quines d'aquestes caixes en toquen una altra."""
    x1, y1, x2, y2 = np.asarray(caixes, dtype=float).reshape(-1, 4).T
    amples = np.minimum.outer(x2, x2) - np.maximum.outer(x1, x1)
    alts = np.minimum.outer(y2, y2) - np.maximum.outer(y1, y1)
    part = amples.clip(0) * alts.clip(0) / np.maximum((x2 - x1) * (y2 - y1), 1)[:, None]
    np.fill_diagonal(part, 0)
    return (part > TOCA).any(axis=1)


def noms_de_sols(ocells, fotogrames, fps, minima):
    """Les espècies que algun ocell d'un vídeo té prou segures només amb els moments en què no en tocava cap altre.

    ocells: {número: objecte}, com els dona passada.segueix(). fotogrames: {número: caixa} de cada un, només amb els ocells.
    """
    toquen = {numero: [] for numero in ocells}
    for i, caixes in enumerate(fotogrames):
        for numero, toca in zip(caixes, tocats(list(caixes.values()))):
            if toca:
                toquen[numero].append(i)
    noms = set()
    for numero, ocell in ocells.items():
        sol = [proposta for proposta, moment in zip(ocell["propostes"], ocell["moments"])
               if not any(abs(moment - i) <= AL_VOLTANT * fps for i in toquen[numero])]
        if sol and ocell["fotogrames"] / fps >= SEGONS_PER_AVISAR:
            especie, confianca = vota(sol)
            if confianca >= minima:
                noms.add(especie)
    return noms
