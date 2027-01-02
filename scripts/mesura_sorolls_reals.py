"""Repeteix la prova del soroll amb sorolls gravats de debò (docs/resultats.md, 63). Abans: python scripts/baixa_sorolls.py

Sense res: barreja cada soroll de dades/sorolls.csv amb els cants, i compta quants animals se senten encara, sense tocar el so i amb cada neteja.
--sol: el soroll sense cap cant, a veure quins noms en surten amb la regla de l'aplicació. Els desa a resultats/sorolls_sols.csv.
--regla: la regla de l'aplicació, amb els cants que no van servir per triar-la (els de mesura_soroll.py --regla --cada 3).

Ús: python scripts/mesura_sorolls_reals.py [--sol | --regla] [--cada 1] [--tipus pluja onades]
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np
from mesura_soroll import ARREL, NETEGES, REGLES, SENT, porta, rms

from fauna.identificador import carrega_llistes
from fauna.so import MOSTRES, TROS, Oient, trossos

ABANS = 2 * MOSTRES  # dels segons d'abans s'aprèn com és el soroll
REGLA = REGLES["o dos de 0,25"]  # la de l'aplicació (web/src/escolta.ts)
VENT = ("vent", "vent fort")
QUINZE = 5 * TROS


def llegeix(nom):
    with (ARREL / "dades" / f"{nom}.csv").open(encoding="utf-8", newline="") as fitxer:
        return list(csv.DictReader(fitxer))


def so_de(cami, segons=None):
    so = np.concatenate(list(trossos(cami)))
    return so[:round(segons * MOSTRES)] if segons else so


def sorolls():
    """{tipus: [(fitxer, so)]}"""
    tots = {}
    for f in llegeix("sorolls"):
        tots.setdefault(f["tipus"], []).append((f["fitxer"], so_de(ARREL / "imatges" / "sorolls" / f["fitxer"], float(f["segons"]))))
    return tots


def un_tros(seus, atzar, mida):
    """Un tros a l'atzar d'una gravació a l'atzar. Si és més curta, es repeteix."""
    while True:
        _, so = seus[atzar.integers(len(seus))]
        so = np.resize(so, max(mida, len(so)))
        inici = atzar.integers(len(so) - mida + 1)
        if rms(so[inici + mida - TROS:inici + mida]) > 1e-4:  # no hi ha res
            return so[inici:inici + mida]


def a_trossos(so):
    """Com a l'aplicació: trossos de 3 segons que comencen cada segon."""
    return [so[i:i + TROS] for i in range(0, max(1, len(so) - TROS + 1), MOSTRES)]


def barreja(so, soroll, db, mida=None):
    """El soroll, tan fort com el so més els dB. mida: amb quina part del soroll es mesura com és de fort."""
    guany = rms(so) * 10 ** (db / 20) / rms(soroll[-(mida or len(soroll)):])
    suma = soroll * guany
    suma[-len(so):] += so
    return suma / max(1, np.abs(suma).max())


def tria(notes, oient, cants):
    """De cada cant, el tros on se sent més clar, si hi arriba: (espècie, so, noms que ja hi surten). Es desa, perquè triga."""
    desat = ARREL / "resultats" / f"trossos_clars_{len(cants)}.npz"
    if desat.exists():
        with np.load(desat) as d:
            return list(zip(d["especies"], d["sons"], d["ja_hi_son"]))
    trien = []
    for cant in cants:
        sons = list(trossos(ARREL / "imatges" / "cants" / cant["fitxer"]))[:40]
        k, seves = oient.noms.index(cant["especie"]), notes(sons)
        i = int(seves[:, k].argmax())
        if seves[i, k] >= SENT:
            trien.append((k, sons[i], seves[i] >= 0.1))
    especies, sons, ja_hi_son = map(np.stack, zip(*trien))
    np.savez(desat, especies=especies, sons=sons, ja_hi_son=ja_hi_son)
    return trien


def amb_cants(notes, oient, tots, trien):
    bones, ja_hi_son = np.array([t[0] for t in trien]), np.stack([t[2] for t in trien])
    neteges = ("cru", "sense greus 200", "porta")
    suma = {n: np.zeros(2, int) for n in (*neteges, "après")}
    print(f"{len(trien)} trossos on se sent l'animal amb un {SENT:.0%} o més. Quants se'n senten encara, i quants noms de més:\n")
    print(f"{'':24}" + "".join(f"{n:>17}" for n in suma), flush=True)

    def mira(nom, sons, abans=None):
        quins = {n: [NETEGES[n](s) for s in sons] for n in neteges}
        if abans:
            quins["après"] = [porta(s, abans=a) for s, a in zip(sons, abans)]
        textos = []
        for quina, seus in quins.items():
            seves = notes(seus)
            compte = np.array([(seves[np.arange(len(trien)), bones] >= SENT).sum(), ((seves >= SENT) & ~ja_hi_son).sum()])
            textos.append(f"{compte[0]:>4} +{compte[1]:<3}")
            if nom != "sense soroll":
                suma[quina] += compte
        print(f"{nom:24}" + "".join(f"{t:>17}" for t in textos), flush=True)

    mira("sense soroll", [t[1] for t in trien])
    for tipus, seus in tots.items():
        for db in (0, 10, 20) if tipus in VENT else (0, 10):
            atzar = np.random.default_rng(7)
            # Dels sorolls de 3 segons no hi ha «abans».
            sons = [barreja(t[1], un_tros(seus, atzar, TROS if tipus in VENT else ABANS + TROS), db, TROS) for t in trien]
            mira(f"{tipus[:18]} +{db} dB", [s[-TROS:] for s in sons], None if tipus in VENT else [s[:ABANS] for s in sons])
    print(f"{'TOT el soroll':24}" + "".join(f"{f'{a} +{b}':>17}" for a, b in suma.values()))


def sol(notes, oient, tots):
    surten, minuts = [], 0
    for tipus, seus in tots.items():
        for fitxer, so in seus:
            minuts += len(so) / MOSTRES / 60
            peces = a_trossos(np.pad(so, (0, max(0, TROS - len(so)))))
            seves = notes(peces)
            for inici in range(0, len(seves), 13):  # 15 segons cada cop
                tros = seves[inici:inici + 13]
                for k in np.flatnonzero(REGLA(tros)):
                    surten.append({"tipus": tipus, "fitxer": fitxer, "segon": inici + int(tros[:, k].argmax()), "especie": oient.noms[k], "nota": round(float(tros[:, k].max()), 2)})
        seus_noms = [s for s in surten if s["tipus"] == tipus]
        print(f"{tipus:22} {len(seus):>3} gravacions, {len(seus_noms)} noms: " + ", ".join(f"{s['especie']} {s['nota']:.0%} ({s['fitxer'].split('/')[-1][:13]} {s['segon']}s)" for s in seus_noms), flush=True)
    print(f"\n{len(surten)} noms en {minuts:.0f} minuts")
    with (ARREL / "resultats" / "sorolls_sols.csv").open("w", encoding="utf-8", newline="") as fitxer:
        sortida = csv.DictWriter(fitxer, ["tipus", "fitxer", "segon", "especie", "nota"])
        sortida.writeheader()
        sortida.writerows(surten)


def amb_regla(notes, oient, tots, cants):
    llargs = [(oient.noms.index(c["especie"]), np.resize(so_de(ARREL / "imatges" / "cants" / c["fitxer"])[:60 * MOSTRES], QUINZE)) for c in cants]
    print(f"{len(llargs)} gravacions de 15 segons que no van servir per triar la regla. En quantes es diu l'animal, i quants noms que no surten ni al 10 % sense soroll:\n", flush=True)
    ja_hi_son = None
    for tipus, db in ((None, 0), *((t, 15 if t in VENT else 0) for t in tots)):
        atzar = np.random.default_rng(7)
        sons = [barreja(so, un_tros(tots[tipus], atzar, QUINZE).copy(), db) if tipus else so for _, so in llargs]
        seves = notes([t for so in sons for t in a_trossos(so)]).reshape(len(llargs), -1, len(oient.noms))
        ja_hi_son = seves.max(1) >= 0.1 if ja_hi_son is None else ja_hi_son
        diuen = np.stack([REGLA(n) for n in seves])
        print(f"{f'{tipus} +{db} dB' if tipus else 'sense soroll':30}{sum(d[k] for d, (k, _) in zip(diuen, llargs)):>4} +{(diuen & ~ja_hi_son).sum()}", flush=True)


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--sol", action="store_true")
    opcions.add_argument("--regla", action="store_true")
    opcions.add_argument("--cada", type=int, default=1)
    opcions.add_argument("--tipus", nargs="*")
    triades = opcions.parse_args()
    inici = time.perf_counter()
    llistes = carrega_llistes()
    oient = Oient([*llistes.ocells, *llistes.altres])

    def notes(sons):
        tot = [oient.sessio.run(["predictions"], {"input": np.stack(sons[i:i + 16]).astype(np.float32)})[0][:, oient.columnes] for i in range(0, len(sons), 16)]
        return np.concatenate(tot)

    tots = {t: s for t, s in sorolls().items() if not triades.tipus or t in triades.tipus}
    cants = [*llegeix("cants"), *llegeix("cants_ocells")]
    if triades.sol:
        sol(notes, oient, tots)
    elif triades.regla:
        amb_regla(notes, oient, tots, [c for i, c in enumerate(cants) if i % 3][::triades.cada])
    else:
        amb_cants(notes, oient, tots, tria(notes, oient, cants[::triades.cada]))
    print(f"\n{time.perf_counter() - inici:.0f} s")


if __name__ == "__main__":
    main()
