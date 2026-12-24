"""Mesura si BirdNET+ 3.0.1 reconeix granotes, gripaus i ocells de nit pel so (docs/resultats.md, 20 a 22).

De cada gravació de dades/cants.csv, o de la llista que es digui, en mira tots els trossos de 3 segons i es queda la seguretat més alta de cada
espècie. Compara dues llistes de noms: tots els del model i només els del Delta. Escriu resultats/cants.csv.

Ús: python scripts/mesura_cants.py [cants_ocells]
"""
import csv
import sys
import time
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))

from fauna.identificador import carrega_llistes  # noqa: E402
from fauna.so import MINIM, MODEL, SEGONS, Oient  # noqa: E402

LLINDARS = (0.1, 0.25, 0.5, 0.75)


def main():
    quina = sys.argv[1] if len(sys.argv) > 1 else "cants"
    with (ARREL / "dades" / f"{quina}.csv").open(encoding="utf-8", newline="") as fitxer:
        cants = list(csv.DictReader(fitxer))
    with (MODEL / "noms.csv").open(encoding="utf-8-sig", newline="") as fitxer:
        oient = Oient([fila["scientific_name"] for fila in csv.DictReader(fitxer)])
    llistes = carrega_llistes()
    delta = {*llistes.ocells, *llistes.altres}
    files, segons, sense_desar, inici = [], 0, 0, time.perf_counter()
    for cant in cants:
        escolta = oient.escolta(ARREL / "imatges" / "cants" / cant["fitxer"])
        segons += SEGONS * len(escolta.notes)
        notes = sorted(zip(escolta.notes.max(0).tolist(), escolta.noms), reverse=True)
        del_delta = [(n, nom) for n, nom in notes if nom in delta]
        bona = next(n for n, nom in notes if nom == cant["especie"])
        altres = [(round(n, 2), nom) for n, nom in del_delta if nom != cant["especie"] and n >= min(LLINDARS)]
        sense_desar += bona >= MINIM and escolta.per_desar(cant["especie"]) is None
        files.append({"fitxer": cant["fitxer"], "especie": cant["especie"], "segons": SEGONS * len(escolta.notes),
                      "seguretat": round(bona, 3), "primera": notes[0][1], "primera_delta": del_delta[0][1],
                      "altres_delta": "; ".join(f"{nom} {n}" for n, nom in altres)})
    temps = time.perf_counter() - inici

    with (ARREL / "resultats" / f"{quina}.csv").open("w", newline="", encoding="utf-8") as fitxer:
        sortida = csv.DictWriter(fitxer, fieldnames=list(files[0]))
        sortida.writeheader()
        sortida.writerows(files)

    print(f"{'espècie':26}{'primera':>9}{'del Delta':>11}" + "".join(f"{f'≥ {ll}':>8}" for ll in LLINDARS))
    for nom in [*dict.fromkeys(f["especie"] for f in files), "TOTES"]:
        grup = [f for f in files if nom in (f["especie"], "TOTES")]
        xifres = [sum(f["primera"] == f["especie"] for f in grup), sum(f["primera_delta"] == f["especie"] for f in grup),
                  *(sum(f["seguretat"] >= ll for f in grup) for ll in LLINDARS)]
        print(f"{nom:26}{xifres[0]:>6}/{len(grup)}{xifres[1]:>8}/{len(grup)}" + "".join(f"{x:>8}" for x in xifres[2:]))
    for ll in LLINDARS:
        altres = sum(float(a.rsplit(" ", 1)[1]) >= ll for f in files for a in f["altres_delta"].split("; ") if a)
        print(f"altres espècies del Delta amb {ll} o més: {altres}")
    print(f"sentides però sense cap tros per desar, perquè s'hi sent una veu: {sense_desar}")
    print(f"{segons / 60:.0f} minuts de so en {temps:.0f} s, sense targeta gràfica")


if __name__ == "__main__":
    main()
