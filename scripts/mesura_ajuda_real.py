"""Mesura l'ajuda del cant ajuntant fotos i gravacions de debò de gavines, xatracs i gambes (docs/resultats.md, 22).

Cada foto dubtosa s'ajunta amb cada gravació de la seva espècie, i també amb les de les altres de dades/cants_ocells.csv,
que és el que passaria si cantés un veí semblant. Les fotos es miren senceres i també encongides, perquè l'ocell
quedi com si fos lluny. Les fotos i els sons no són del mateix moment ni del mateix ocell.

Ús: python scripts/mesura_ajuda_real.py
"""
import csv
import sys
from pathlib import Path

from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))

from fauna import so  # noqa: E402
from fauna.filtres import Filtres  # noqa: E402
from fauna.identificador import Identificador, carrega_llistes  # noqa: E402

COSTATS = (None, 64, 40, 28)  # píxels del costat llarg; None: la foto sencera
PESOS = (0.05, 0.1, 0.2, 0.3, 0.5)
MINIMA = Filtres().confianca_minima


def llegeix(nom):
    with (ARREL / nom).open(encoding="utf-8", newline="") as fitxer:
        return list(csv.DictReader(fitxer))


def encongeix(imatge, costat):
    copia = imatge.copy()
    if costat:
        copia.thumbnail((costat, costat))
    return copia


def main():
    llistes = carrega_llistes()
    oient = so.Oient([*llistes.ocells, *llistes.altres])
    cants = [(c["especie"], dict(oient.escolta(ARREL / "imatges" / "cants" / c["fitxer"]).sentides()))
             for c in llegeix("dades/cants_ocells.csv")]
    identificador = Identificador(llistes.ocells, llistes.altres)
    fotos = [f for f in llegeix("imatges/fotos.csv") if f["especie"] in {e for e, _ in cants}]
    imatges = [Image.open(ARREL / "imatges" / f["fitxer"]).convert("RGB") for f in fotos]

    dubtoses = []
    for costat in COSTATS:
        vots = [dict(p) for p in identificador.identifica([encongeix(i, costat) for i in imatges])]
        fluixes = [(costat, f["especie"], v) for f, v in zip(fotos, vots) if max(v.values()) < MINIMA]
        segures = [(f["especie"], max(v, key=v.get)) for f, v in zip(fotos, vots) if max(v.values()) >= MINIMA]
        dubtoses += fluixes
        print(f"{costat or 'sencera'}: {len(fotos)} fotos, {len(segures)} segures ({sum(a == b for a, b in segures)} bones), "
              f"{len(fluixes)} dubtoses ({sum(e in v for _, e, v in fluixes)} proposen la bona)")

    print("\nDe cada 100 dubtoses, amb totes les gravacions possibles:")
    print("                   canta ella: bé   mal   canta una de semblant: bé   mal")
    pes_actual = so.UN_ALTRE
    for nom, grup, pes in [*((f"{c or 'sencera'}, pes {pes_actual}", [d for d in dubtoses if d[0] == c], pes_actual) for c in COSTATS),
                           *((f"totes, pes {pes}", dubtoses, pes) for pes in PESOS)]:
        so.UN_ALTRE = pes
        xifres = []
        for mateixa in (True, False):
            be = malament = 0
            for _, especie, v in grup:
                sons = [s for quina, s in cants if (quina == especie) == mateixa]
                finals = [so.ajuda(v, s) for s in sons]
                be += sum(c >= MINIMA and e == especie for e, c in finals) / len(sons)
                malament += sum(c >= MINIMA and e != especie for e, c in finals) / len(sons)
            xifres += [100 * be / len(grup), 100 * malament / len(grup)]
        print("{:<19}{:14.1f}{:6.1f}{:27.1f}{:6.1f}".format(nom, *xifres))


if __name__ == "__main__":
    main()
