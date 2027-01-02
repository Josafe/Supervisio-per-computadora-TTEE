"""Mesura si se sent l'animal amb vent, aigua i soroll de fons, i si netejar el so hi ajuda (docs/resultats.md, 44).

De cada gravació de dades/cants.csv i dades/cants_ocells.csv es queda el tros de 3 segons on l'animal se sent més clar, si hi arriba al 50 %.
Hi barreja sorolls inventats, igual de forts que la gravació o molt més, i el passa pel model sense tocar i amb cada neteja.
Els sorolls són inventats. Amb sorolls gravats: scripts/mesura_sorolls_reals.py.

Amb --regla mira quan s'ha de dir un nom: amb un sol tros prou clar, o amb dos de menys clars. Fa servir els 15 segons del voltant.

Ús: python scripts/mesura_soroll.py [--regla] [--cada 5]
--cada: una de cada quantes gravacions, perquè no trigui. Els números dels documents són amb --cada 1 (cinc minuts) i --regla --cada 3 (dos).
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))

from fauna.identificador import carrega_llistes  # noqa: E402
from fauna.so import MOSTRES, TROS, Oient, trossos  # noqa: E402

SENT = 0.5
FREQ = np.fft.rfftfreq(TROS, 1 / MOSTRES)


def rms(x):
    return np.sqrt((x ** 2).mean()) + 1e-12


def acolorit(atzar, pes):
    so = np.fft.irfft(np.fft.rfft(atzar.standard_normal(TROS)) * pes, TROS)
    return (so / rms(so)).astype(np.float32)


def vent(atzar):
    """Greu, amb una cua que arriba als aguts, i a ratxes."""
    so = acolorit(atzar, 1 / np.maximum(FREQ, 30) ** 1.5)
    ratxa = np.fft.irfft(np.fft.rfft(atzar.standard_normal(TROS)) * (FREQ < 2), TROS)
    so = so * np.exp(ratxa / ratxa.std() * 0.7)
    return so / rms(so)


SOROLLS = {
    "vent": vent,
    "fons": lambda atzar: acolorit(atzar, 1 / np.maximum(FREQ, 30) ** 0.5),  # fulles, trànsit de lluny
    "aigua": lambda atzar: acolorit(atzar, np.clip(FREQ / 400, 0, 1) * (FREQ < 9000)),  # onades, pluja, una sèquia
}


def passa_alts(tall):
    def neteja(x):
        return np.fft.irfft(np.fft.rfft(x) / (1 + (tall / np.maximum(FREQ, 1e-3)) ** 8), TROS).astype(np.float32)
    return neteja


def porta(x, finestra=1024, salt=256, minim=0.1, abans=None):
    """Baixa cada freqüència fins que només queda el que surt del soroll de sempre d'aquella freqüència.

    abans: el so de just abans, sense l'animal. Si hi és, el soroll de sempre s'aprèn d'allà.
    """
    han = np.hanning(finestra + 1)[:-1]

    def quadres(so):
        ple = np.pad(so, finestra)
        inicis = np.arange(0, len(ple) - finestra, salt)
        return ple, inicis, np.fft.rfft(ple[inicis[:, None] + np.arange(finestra)] * han)

    ple, inicis, espectre = quadres(x)
    potencia = np.abs(espectre) ** 2
    if abans is None:
        soroll = np.percentile(potencia[4:-4], 30, axis=0) / 0.357  # el percentil 30 d'un soroll és 0,357 cops la seva mitjana
    else:
        soroll = (np.abs(quadres(abans)[2][4:-4]) ** 2).mean(0)
    guany = np.maximum(1 - 1.5 * soroll / (potencia + 1e-20), minim)
    guany = (np.pad(guany, ((1, 1), (0, 0)), "edge")[:-2] + guany + np.pad(guany, ((1, 1), (0, 0)), "edge")[2:]) / 3
    fora, pes = np.zeros(len(ple)), np.zeros(len(ple))
    for i, quadre in zip(inicis, np.fft.irfft(espectre * guany, finestra)):
        fora[i:i + finestra] += quadre * han
        pes[i:i + finestra] += han ** 2
    return (fora / np.maximum(pes, 1e-3))[finestra:-finestra].astype(np.float32)


NETEGES = {"cru": lambda x: x, "sense greus 200": passa_alts(200), "sense greus 600": passa_alts(600), "porta": porta}


REGLES = {  # notes: un tros per segon, i cada un en dura tres
    "un de 0,5, cada 3 s": lambda n: (n[::3] >= 0.5).any(0),
    "un de 0,5, cada segon": lambda n: (n >= 0.5).any(0),
    "o dos de 0,35": lambda n: (n >= 0.5).any(0) | ((n >= 0.35).sum(0) >= 2),
    "o dos de 0,25": lambda n: (n >= 0.5).any(0) | ((n >= 0.25).sum(0) >= 2),
    "o tres de 0,25": lambda n: (n >= 0.5).any(0) | ((n >= 0.25).sum(0) >= 3),
    "un de 0,25": lambda n: (n >= 0.25).any(0),
}


def mira_regles(oient, notes, cants):
    """15 segons de cada gravació, repetint-la si és més curta, tallats a trossos de 3 segons que comencen cada segon."""
    llargues = []
    for cant in cants:
        so = np.concatenate(list(trossos(ARREL / "imatges" / "cants" / cant["fitxer"]))[:20])
        nets = np.resize(so, 5 * TROS)
        llargues.append((oient.noms.index(cant["especie"]), nets))
    print(f"{len(llargues)} gravacions de 15 segons. En quantes es diu l'animal, i quants noms que no surten ni al 10 % sense soroll:\n")
    print(f"{'':16}" + "".join(f"{n:>23}" for n in REGLES))
    a_trossos = lambda so: [so[i:i + TROS] for i in range(0, len(so) - TROS + 1, MOSTRES)]  # noqa: E731
    ja_hi_son = None
    for nom, soroll, db in (("sense soroll", None, 0), ("vent +15 dB", "vent", 15), ("fons +0 dB", "fons", 0), ("aigua +0 dB", "aigua", 0), ("només soroll", None, None)):
        atzar, sons = np.random.default_rng(7), []
        for _, so in llargues:
            brut = np.concatenate([SOROLLS[soroll or list(SOROLLS)[len(sons) % 3]](atzar) for _ in range(5)])
            if db is None:
                so = 0.05 * brut
            elif soroll:
                so = so + brut * rms(so) * 10 ** (db / 20)
            sons += a_trossos(so / max(1, np.abs(so).max()))
        seves = notes(sons).reshape(len(llargues), -1, len(oient.noms))
        ja_hi_son = seves.max(1) >= 0.1 if ja_hi_son is None else ja_hi_son
        textos = []
        for regla in REGLES.values():
            diuen = np.stack([regla(n) for n in seves])
            mes = diuen.sum() if db is None else (diuen & ~ja_hi_son).sum()
            textos.append(f"{sum(d[k] for d, (k, _) in zip(diuen, llargues)):>4} +{mes:<3}")
        print(f"{nom:16}" + "".join(f"{x:>23}" for x in textos), flush=True)


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--regla", action="store_true")
    opcions.add_argument("--cada", type=int, default=5)
    triades = opcions.parse_args()
    inici = time.perf_counter()
    cants = []
    for llista in ("cants", "cants_ocells"):
        with (ARREL / "dades" / f"{llista}.csv").open(encoding="utf-8", newline="") as fitxer:
            cants += csv.DictReader(fitxer)
    cants = cants[::triades.cada]
    llistes = carrega_llistes()
    oient = Oient([*llistes.ocells, *llistes.altres])

    def notes(sons):
        tot = [oient.sessio.run(["predictions"], {"input": np.stack(sons[i:i + 16]).astype(np.float32)})[0][:, oient.columnes]
               for i in range(0, len(sons), 16)]
        return np.concatenate(tot)

    if triades.regla:
        mira_regles(oient, notes, cants)
        print(f"\n{time.perf_counter() - inici:.0f} s")
        return
    trien = []  # (espècie, columna, tros, noms que ja hi surten sense soroll)
    for cant in cants:
        sons = list(trossos(ARREL / "imatges" / "cants" / cant["fitxer"]))[:40]
        k, seves = oient.noms.index(cant["especie"]), notes(sons)
        i = int(seves[:, k].argmax())
        if seves[i, k] >= SENT:
            trien.append((cant["especie"], k, sons[i], seves[i] >= 0.1))
    bones, ja_hi_son = np.array([t[1] for t in trien]), np.stack([t[3] for t in trien])
    print(f"{len(trien)} trossos on se sent l'animal amb un {SENT:.0%} o més. Quants se'n senten encara, i quants noms de més surten:\n")

    def mira(nom, sons):
        per_neteja = {n: notes([f(s) for s in sons]) for n, f in NETEGES.items()}
        per_neteja["cru o 200"] = np.maximum(per_neteja["cru"], per_neteja["sense greus 200"])
        per_neteja["cru o porta"] = np.maximum(per_neteja["cru"], per_neteja["porta"])
        textos = []
        for quina, seves in per_neteja.items():
            encerts = (seves[np.arange(len(trien)), bones] >= SENT).sum()
            mes = ((seves >= SENT) & ~ja_hi_son).sum()
            textos.append(f"{encerts:>4} +{mes:<3}")
            suma.setdefault(quina, np.zeros(2, int))
            suma[quina] += (encerts, mes)
        print(f"{nom:24}" + "".join(f"{t:>17}" for t in textos), flush=True)

    suma = {}
    print(f"{'':24}" + "".join(f"{n:>17}" for n in [*NETEGES, "cru o 200", "cru o porta"]))
    mira("sense soroll", [t[2] for t in trien])
    mira("fluix (-40 dB, 16 bits)", [np.round(t[2] / np.abs(t[2]).max() * 0.01 * 32767) / 32767 for t in trien])
    for nom, soroll in SOROLLS.items():
        for db in (0, 10, 20):
            atzar = np.random.default_rng(db)
            sons = []
            for _, _, tros, _ in trien:
                barreja = tros + soroll(atzar) * rms(tros) * 10 ** (db / 20)
                sons.append(barreja / max(1, np.abs(barreja).max()))
            mira(f"{nom} +{db} dB", sons)
            if nom == "vent" and db:  # el micròfon no pot amb la ratxa i la retalla
                mira(f"{nom} +{db} dB, saturat", [np.clip(s / np.abs(s).max() * 4, -1, 1) for s in sons])
    print(f"{'TOT':24}" + "".join(f"{f'{a} +{b}':>17}" for a, b in suma.values()))
    print(f"\n{time.perf_counter() - inici:.0f} s")


if __name__ == "__main__":
    main()
