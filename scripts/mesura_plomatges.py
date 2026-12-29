"""Mesura si BioCLIP 2 pot dir el sexe, l'edat, el plomatge i la raça (docs/resultats.md, 41).

De cada foto de dades/fotos_plomatges.csv es retalla l'au més gran i se'n calcula el vector, com a la prova en viu. Per a cada espècie s'aprèn
una regla senzilla amb una part de les fotos i es prova amb la resta, cinc cops. Les fotos d'un mateix autor sempre van juntes.
Les que tenen alguna cosa a la columna «treta» no compten. Els vectors es guarden a imatges/plomatges.

Ús: python scripts/mesura_plomatges.py
     python scripts/mesura_plomatges.py --tapades   (amb les aus tapades de gris: si encara encerta, mira el paisatge i no l'ocell)
     python scripts/mesura_plomatges.py --desa      (i amb totes les fotos fa dades/plomatges.json, el que fa servir la prova en viu, RF-47)
"""
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ARREL), str(ARREL / "scripts")]

from fauna.plomatges import MINIM, REGLES, SEGUR  # noqa: E402
from llista_plomatges import DESTI, IMATGES, fitxer  # noqa: E402

PARTS, REPETICIONS, ENCERT, RESPON = 5, 5, 0.9, 0.5
EN_DUBTE = {"Gallinula chloropus"}  # amb l'au tapada encara encerta: potser mira el paisatge (docs/resultats.md, 42)


def retalls(fotos, tapades=False):
    """{foto: retall de l'au més gran}. Sense les que no en tenen cap o és massa petita. Amb «tapades», totes les aus són un quadre gris."""
    from PIL import Image

    from fauna.detector import Detector, quadrat
    detector, trobats = Detector(), {}
    for foto in fotos:
        cami = fitxer(foto)
        if not cami.exists():
            continue
        with Image.open(cami) as imatge:
            imatge = imatge.convert("RGB")
        ocells = detector.ocells(imatge)
        if ocells:
            (x1, y1, x2, y2), _ = ocells[0]
            if max(x2 - x1, y2 - y1) >= MINIM:
                if tapades:
                    for caixa, _ in ocells:
                        imatge.paste((128, 128, 128), tuple(round(n) for n in caixa))
                trobats[foto["pagina"]] = imatge.crop(quadrat(ocells[0][0], *imatge.size))
    return trobats


def vectors(fotos):
    """{pàgina: vector}. Només es calculen els que falten."""
    import torch
    memoria = IMATGES / "plomatges" / "vectors.pt"
    fets = torch.load(memoria) if memoria.exists() else {}
    falten = [f for f in fotos if f["pagina"] not in fets and fitxer(f).exists()]
    if falten:
        from fauna.identificador import Identificador
        trobats = retalls(falten)
        carpeta = IMATGES / "plomatges" / "retalls"
        carpeta.mkdir(exist_ok=True)
        fets |= {f["pagina"]: None for f in falten}
        if trobats:
            nous = Identificador(["Gallus gallus"]).vectors_foto(list(trobats.values())).cpu()
            fets |= dict(zip(trobats, nous))
        for f in falten:
            if f["pagina"] in trobats:
                trobats[f["pagina"]].save(carpeta / fitxer(f).name, quality=90)
        torch.save(fets, memoria)
    return {pagina: v for pagina, v in fets.items() if v is not None}


def apren(x, y, quantes, pes=1e-2):
    """Una regressió logística sobre els vectors. Cada etiqueta pesa el mateix, encara que en tingui menys fotos."""
    import torch
    mitjana = x.mean(0)
    x = (x - mitjana) * 10
    w, b = torch.zeros(x.shape[1], quantes, requires_grad=True), torch.zeros(quantes, requires_grad=True)
    pesos = len(y) / (quantes * torch.bincount(y, minlength=quantes).clamp(min=1).float())
    optim = torch.optim.LBFGS([w, b], max_iter=60, line_search_fn="strong_wolfe")

    def pas():
        optim.zero_grad()
        error = torch.nn.functional.cross_entropy(x @ w + b, y, weight=pesos) + pes * (w ** 2).sum()
        error.backward()
        return error
    optim.step(pas)
    def regla(nou):
        return (((nou - mitjana) * 10) @ w + b).softmax(1).detach()
    regla.mitjana, regla.w, regla.b = mitjana, w.detach(), b.detach()
    return regla


def en_dues(regla):
    """La mateixa regla, quan només hi ha dues etiquetes, en una sola suma: (pesos, biaix) de la segona."""
    pesos = 10 * (regla.w[:, 1] - regla.w[:, 0])
    return pesos, regla.b[1] - regla.b[0] - regla.mitjana @ pesos


def parts(autors, llavor):
    """A quina part va cada foto. Les d'un autor, totes a la mateixa."""
    tots = sorted(set(autors))
    random.Random(llavor).shuffle(tots)
    mida, part = [0] * PARTS, {}
    for autor in sorted(tots, key=Counter(autors).get, reverse=True):
        part[autor] = mida.index(min(mida))
        mida[part[autor]] += autors.count(autor)
    return [part[a] for a in autors]


def prova(x, y, autors, quantes):
    """[(probabilitat, si encerta, etiqueta de veritat)] de fotos que la regla no havia vist, amb REPETICIONS repartiments."""
    import torch
    fets = []
    for llavor in range(REPETICIONS):
        on = torch.tensor(parts(autors, llavor))
        for part in range(PARTS):
            fora = on == part
            if not fora.any() or len(set(y[~fora].tolist())) < quantes:
                continue
            p = apren(x[~fora], y[~fora], quantes)(x[fora])
            valor, quin = p.max(1)
            fets += list(zip(valor.tolist(), (quin == y[fora]).tolist(), y[fora].tolist(), quin.tolist()))
    return fets


def resum(fets, llindar):
    diu = [f for f in fets if f[0] >= llindar]
    return (sum(f[1] for f in diu) / len(diu) if diu else 0), (len(diu) / len(fets) if fets else 0)


def main():
    import torch
    with DESTI.open(encoding="utf-8", newline="") as llista:
        fotos = [f for f in csv.DictReader(llista)]
    v = vectors(fotos)
    if "--tapades" in sys.argv[1:]:
        from fauna.identificador import Identificador
        trobats = retalls([f for f in fotos if f["pagina"] in v and not f["treta"]], tapades=True)
        v = dict(zip(trobats, Identificador(["Gallus gallus"]).vectors_foto(list(trobats.values())).cpu()))
    grups = defaultdict(list)
    for f in fotos:
        if f["pagina"] in v and not f.get("treta"):
            grups[f["prova"], f["especie"]].append(f)
    bones = {}
    print("prova | espècie | fotos | encert, sempre | encert i respon al 70 % | al 80 % | al 90 % | pitjor etiqueta al 80 %")
    for (que, especie), seves in grups.items():
        noms = sorted({f["etiqueta"] for f in seves})
        x, y = torch.stack([v[f["pagina"]] for f in seves]), torch.tensor([noms.index(f["etiqueta"]) for f in seves])
        fets = prova(x, y, [f["autor"] for f in seves], len(noms))
        talls = [resum(fets, t) for t in (0.7, 0.8, 0.9)]
        encert, respon = resum(fets, SEGUR)
        if encert >= ENCERT and respon >= RESPON and len(noms) == 2 and especie not in EN_DUBTE:
            pesos, biaix = en_dues(apren(x, y, 2))
            bones[especie] = {"prova": que, "etiquetes": noms, "pesos": [round(p, 4) for p in pesos.tolist()], "biaix": round(biaix.item(), 4)}
        # De cada cosa que diu, quantes vegades l'encerta: que no amagui que una de les dues falla.
        pitjor = min((resum([(p, be, e, q) for p, be, e, q in fets if q == i], 0.8)[0], nom) for i, nom in enumerate(noms))
        comptes = Counter(f["etiqueta"] for f in seves)
        print(que, especie, " ".join(f"{n} {comptes[n]}" for n in noms), f"{resum(fets, 0)[0]:.0%}",
              *(f"{e:.0%} / {r:.0%}" for e, r in talls), f"{pitjor[1]} {pitjor[0]:.0%}", sep=" | ")
    if "--desa" in sys.argv[1:]:
        REGLES.write_text("{\n" + ",\n".join(f"{json.dumps(e)}: {json.dumps(r, ensure_ascii=False)}" for e, r in bones.items()) + "\n}\n", encoding="utf-8")
        print(f"{len(bones)} regles a {REGLES.name}: {', '.join(bones)}")


if __name__ == "__main__":
    main()
