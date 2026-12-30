"""Quants animals s'inventa la prova en viu quan no n'hi ha cap: fotos de coses de casa i d'interiors (RF-49).

De cada foto se'n fan tres imatges seguides, com si algú aguantés el telèfon amb la mà, amb bona llum i amb poca llum. Es passen pel mateix
codi que fa servir l'aplicació, i el que quedaria a la pantalla ho diu web/src/noms.ts. Les fotos les baixa scripts/baixa_coses.py.
Desa el que ha sortit a resultats/inventats.json i es pot aturar i continuar.

Amb --animals es fa el mateix amb fotos on sí que n'hi ha: diu quants se'n perdrien si s'ensenyés menys.

Ús: .venv/Scripts/python scripts/mesura_inventats.py [--animals] [--processador] [--regles] [--fotos N]
  --processador: sense la targeta gràfica, amb pocs fils i poca prioritat, per si l'ordinador fa una altra feina.
"""
import argparse
import csv
import json
import os
import random
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ARREL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ARREL), str(ARREL / "scripts")]
SORTIDES = {False: ARREL / "resultats" / "inventats.json", True: ARREL / "resultats" / "animals_vistos.json"}
CONDICIONS, SEGUIDES, COSTAT, FILS = ("bona llum", "poca llum"), 3, 1024, 6
D_ANIMALS = 40  # fotos d'ocells, i les mateixes d'altres animals
SEGUR = .7  # com a web/src/text.ts
MINIMS = (0, .3, .4, .5, .6)  # seguretat a partir de la qual s'ensenya el que només ha trobat Grounding DINO
A_LA_PANTALLA = """
import { Noms } from './src/noms.ts'
let text = ''
for await (const tros of process.stdin) text += tros
const surt = {}
for (const [clau, seguides] of Object.entries(JSON.parse(text))) {
  const noms = new Noms()
  surt[clau] = seguides.map((vistos, i) => noms.mira(vistos, 500 * i)).at(-1)
}
console.log(JSON.stringify(surt))
"""


def llegeix(nom):
    with (ARREL / "imatges" / nom).open(encoding="utf-8", newline="") as fitxer:
        files = list(csv.DictReader(fitxer))
    random.Random(1).shuffle(files)  # per si s'atura a mitges
    return files


def fotos(animals):
    """[(fitxer, què és)]"""
    if not animals:
        return [(f["fitxer"], f["tema"]) for f in llegeix("coses.csv")]
    llistes = ("plantes_delta", "plantes_vigilades", "invasores_aquatiques", "aquatiques_arribades")
    plantes = {f["especie"] for nom in llistes for f in llegeix(ARREL / "dades" / f"{nom}.csv") if f["grup"] in ("planta", "alga")}
    altres = [f for f in llegeix("altres.csv") + llegeix("aquatiques.csv") if f["especie"] not in plantes]
    random.Random(1).shuffle(altres)
    parells = zip(llegeix("fotos.csv")[:D_ANIMALS], altres[:D_ANIMALS])
    return [(f["fitxer"], f["especie"]) for parell in parells for f in parell]


def mesura(animals, quantes):
    from PIL import Image

    from fauna.analisi import Analitzador
    from fauna.viu import LLINDAR, mira
    from mesura_condicions import CONDICIONS as FA
    from mesura_condicions import jpeg, ma

    sortida = SORTIDES[animals]
    fet = json.loads(sortida.read_text(encoding="utf-8")) if sortida.exists() else {}
    analitzador, inici, falten = Analitzador(LLINDAR), time.time(), [f for f, _ in fotos(animals)[:quantes] if f"{f}|{CONDICIONS[-1]}" not in fet]
    for numero, foto in enumerate(falten):
        with Image.open(ARREL / "imatges" / foto) as oberta:
            imatge = oberta.convert("RGB")
        imatge.thumbnail((COSTAT, COSTAT))
        for condicio in CONDICIONS:
            atzar = np.random.default_rng(numero)
            fet[f"{foto}|{condicio}"] = [mira(analitzador, jpeg(FA[condicio](ma(imatge, n, atzar), atzar)), tots=True) for n in range(SEGUIDES)]
        sortida.write_text(json.dumps(fet, ensure_ascii=False), encoding="utf-8")
        if numero % 5 == 0:
            print(numero + 1, "de", len(falten), round(time.time() - inici), "s", flush=True)


def natura(vistos):
    return [v for v in vistos if v["mena"] == "animal" or v["nom"] in ("ocell", "animal")]


def regles(animals):
    fet, que_es = json.loads(SORTIDES[animals].read_text(encoding="utf-8")), dict(fotos(animals))
    fet = {clau: seguides for clau, seguides in fet.items() if clau.split("|")[0] in que_es}  # sense les fotos que s'han tret
    pantalla = json.loads(subprocess.run(["node", "--input-type=module", "-e", A_LA_PANTALLA], cwd=ARREL / "web", input=json.dumps(fet), capture_output=True,
                                         text=True, encoding="utf-8", check=True).stdout)
    print(f"{len(fet) // len(CONDICIONS)} fotos {'amb un animal' if animals else 'sense cap animal'}, {SEGUIDES} imatges de cada una i condició")
    for condicio in CONDICIONS:
        claus = [c for c in fet if c.endswith(condicio)]
        abans = sum(any(v["especie"] for vistos in fet[c] for v in natura(vistos)) for c in claus)
        print(f"{condicio}: {len(claus)} escenes. Alguna imatge sola en diu el nom: {abans}")
        for minim in MINIMS:
            compte = Counter()
            for clau in claus:
                queden = [v for v in natura(pantalla[clau]) if v["rapid"] or (v["seguretat"] or 0) >= minim]
                segurs = [v for v in queden if (v["seguretat"] or 0) >= SEGUR]
                bo = que_es[clau.split("|")[0]]
                compte["en diu el nom" + (", i és el bo" if any(v["especie"] == bo for v in segurs) else "")] += bool(segurs)
                compte["només «per confirmar»" + (", i el bo hi és" if any(bo in [e for e, _ in v["podria_ser"]] for v in queden) else "")] += bool(queden) and not segurs
                compte["res"] += not queden
            print(f"   el lent, a partir de {minim}:", ", ".join(f"{que} {n}" for que, n in sorted(compte.items()) if n))


def main():
    opcions = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcions.add_argument("--animals", action="store_true")
    opcions.add_argument("--processador", action="store_true")
    opcions.add_argument("--regles", action="store_true")
    opcions.add_argument("--fotos", type=int)
    triades = opcions.parse_args()
    if triades.processador:
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
        import torch
        torch.set_num_threads(FILS)
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)  # per sota del normal
    if not triades.regles:
        mesura(triades.animals, triades.fotos)
    regles(triades.animals)


if __name__ == "__main__":
    main()
