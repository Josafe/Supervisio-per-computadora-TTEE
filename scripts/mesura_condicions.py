"""Mesura quan la prova en viu s'inventa el nom d'un ocell: amb poca llum, contrallum, moviment o massa zoom (RF-49).

De cada foto d'un ocell se'n fan unes quantes imatges seguides, com si algú aguantés el telèfon amb la mà, i es passen pels
models de la prova en viu. També es miren fotos de plantes: allà, tot ocell és inventat.
Desa el que ha sortit a resultats/condicions.pkl, i les regles es comparen amb --regles, sense tornar a mirar cap imatge.

Ús: .venv/Scripts/python scripts/mesura_condicions.py [--regles]
"""
import csv
import io
import pickle
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
SORTIDA = ARREL / "resultats" / "condicions.pkl"
SEMBLA, SEGUR, POTSER = 0.3, 0.7, 0.05  # com a la pantalla: fauna/viu.py i web/src/text.ts
OCELLS, PLANTES, SEGUIDES, COSTAT = 80, 40, 3, 1024


def llegeix(cami):
    with (ARREL / "imatges" / cami).open(encoding="utf-8", newline="") as fitxer:
        return list(csv.DictReader(fitxer))


def fosc(guany, soroll):
    """Menys llum i soroll del sensor; com el telèfon, després ho aclareix en part."""
    def fes(imatge, atzar):
        x = np.asarray(imatge, np.float32) / 255 * guany
        x = x + atzar.normal(0, 1, x.shape) * np.sqrt(x * soroll ** 2 + (soroll / 4) ** 2)
        return Image.fromarray((np.clip(x * min(3, 0.6 / guany), 0, 1) * 255).astype(np.uint8))
    return fes


def corba(funcio):
    def fes(imatge, _):
        return Image.fromarray((np.clip(funcio(np.asarray(imatge, np.float32) / 255), 0, 1) * 255).astype(np.uint8))
    return fes


def mogut(pixels):
    def fes(imatge, _):
        x = np.asarray(imatge, np.float32)
        return Image.fromarray(np.mean([np.roll(x, k, axis=1) for k in range(pixels)], axis=0).astype(np.uint8))
    return fes


CONDICIONS = {
    "bona llum": lambda imatge, _: imatge,
    "poca llum": fosc(0.12, 0.05),
    "molt fosc": fosc(0.04, 0.05),
    "contrallum": corba(lambda x: np.where(x < 0.7, x * 0.25, 0.175 + (x - 0.7) * 2.75)),
    "massa llum": corba(lambda x: x * 2.2),
    "boira": corba(lambda x: 0.55 + 0.25 * x),
    "mogut": mogut(14),
    # El zoom que fa el mateix telèfon estira els píxels: l'ocell sembla gros i no té detall.
    "zoom, 64 píxels de veritat": 64, "zoom, 32 píxels de veritat": 32, "zoom, 20 píxels de veritat": 20,
}


def estira(retall, caixa, llarg, atzar):
    """La foto, com si l'ocell hagués fet «llarg» píxels al sensor i el telèfon l'hagués ampliat."""
    escala = llarg / max(caixa[2] - caixa[0], caixa[3] - caixa[1])
    petita = retall.resize([max(8, round(c * escala)) for c in retall.size], Image.BOX)
    x = np.asarray(petita, np.float32)
    petita = Image.fromarray(np.clip(x + atzar.normal(0, 3, x.shape), 0, 255).astype(np.uint8))
    return petita.resize(retall.size, Image.BICUBIC)


def ma(imatge, n, atzar):
    """La mateixa escena, un moment després."""
    ample, alt = imatge.size
    if n:
        zoom, dx, dy = atzar.uniform(0.92, 1), atzar.uniform(0, 1), atzar.uniform(0, 1)
        x, y = ample * (1 - zoom) * dx, alt * (1 - zoom) * dy
        imatge = imatge.crop([round(c) for c in (x, y, x + ample * zoom, y + alt * zoom)])
    return imatge


def jpeg(imatge):
    fitxer = io.BytesIO()
    imatge.save(fitxer, "JPEG", quality=80)
    return Image.open(fitxer).convert("RGB")


def prepara(foto, caixa, numero):
    """Totes les imatges d'una foto: {condició: les seguides}."""
    with Image.open(ARREL / "imatges" / foto["fitxer"]) as oberta:
        imatge = oberta.convert("RGB")
    imatge.thumbnail((COSTAT, COSTAT))
    caixa = caixa or (0, 0, imatge.width / 3, imatge.height / 3)
    fetes = {}
    for nom, condicio in CONDICIONS.items():
        atzar = np.random.default_rng(numero)
        vistes = [ma(imatge, n, atzar) for n in range(SEGUIDES)]
        fetes[nom] = [jpeg(estira(v, caixa, condicio, atzar) if isinstance(condicio, int) else condicio(v, atzar)) for v in vistes]
    return fetes


def qualitat(retall):
    grisos = retall.convert("L").resize((224, 224), Image.BICUBIC)
    x, suau = np.asarray(grisos, np.float32), np.asarray(grisos.filter(ImageFilter.GaussianBlur(2)), np.float32)
    return {"mida": retall.size, "llum": float(x.mean()), "contrast": float(x.std()), "detall": float(np.abs(x - suau).mean())}


def mesura():
    from fauna.analisi import Analitzador
    from fauna.detector import COCO, OCELL, quadrat
    from fauna.viu import LLINDAR

    def gros(trobats):
        ocells = [t for t in trobats if t[0] == COCO[OCELL]]
        return max(ocells, key=lambda t: (t[1][2] - t[1][0]) * (t[1][3] - t[1][1]), default=None)

    analitzador = Analitzador(LLINDAR)
    fotos, plantes = llegeix("fotos.csv"), llegeix("aquatiques.csv")
    llista = analitzador.llistes["ebre"].llista
    plantes = [f for f in plantes if llista.get(f["especie"], {}).get("grup") in ("planta", "alga")]
    for quines in (fotos, plantes):
        random.Random(1).shuffle(quines)
    escenes = [(f, True) for f in fotos[:OCELLS]] + [(f, False) for f in plantes[:PLANTES]]
    # Primer una mica de cada, per si s'atura a mitges.
    escenes.sort(key=lambda e: random.Random(e[0]["fitxer"]).random())
    files = []
    with ThreadPoolExecutor(1) as fil:  # només una foto per endavant: les seves 30 imatges ja són 100 MB
        def seguent(numero):
            if numero >= len(escenes):
                return None
            foto, es_ocell = escenes[numero]
            with Image.open(ARREL / "imatges" / foto["fitxer"]) as oberta:
                imatge = oberta.convert("RGB")
            imatge.thumbnail((COSTAT, COSTAT))
            primera = gros(analitzador.detector.numeros([imatge], LLINDAR)[0])
            return prepara(foto, primera and primera[1], numero) if primera or not es_ocell else {}

        feina = fil.submit(seguent, 0)
        for numero, (foto, es_ocell) in enumerate(escenes):
            fetes = feina.result()
            feina = fil.submit(seguent, numero + 1)
            if not fetes:
                continue
            vistes = [(nom, v) for nom, seguides in fetes.items() for v in seguides]
            trobats = [gros(t) for t in analitzador.detector.numeros([v for _, v in vistes], LLINDAR)]
            retalls = [v.crop(quadrat(t[1], *v.size)) for (_, v), t in zip(vistes, trobats) if t]
            identificats = iter(zip(retalls, analitzador.identificador.identifica_i_vectors(retalls, plantes=True)))
            seguides = {nom: [] for nom in fetes}
            for (nom, _), trobat in zip(vistes, trobats):
                if trobat:
                    retall, (propostes, _) = next(identificats)
                    seguides[nom].append({"caixa": trobat[1], "confianca": trobat[2], "propostes": propostes, **qualitat(retall)})
                else:
                    seguides[nom].append(None)
            files += [{"especie": foto["especie"] if es_ocell else None, "fitxer": foto["fitxer"], "condicio": nom, "seguides": s} for nom, s in seguides.items()]
            if numero % 10 == 0:
                print(numero, "de", len(escenes), flush=True)
                SORTIDA.write_bytes(pickle.dumps(files))
    SORTIDA.write_bytes(pickle.dumps(files))
    print(len(files), "escenes desades")


def mitjana(seguides):
    """Com web/src/noms.ts: ([(espècie, seguretat)], en quantes imatges s'ha trobat)."""
    vistes, suma = [s for s in seguides if s], defaultdict(float)
    for vista in vistes:
        for especie, valor in vista["propostes"][:3]:
            if valor >= POTSER:
                suma[especie] += valor / len(vistes)
    return sorted(suma.items(), key=lambda p: -p[1]), len(vistes)


def regles():
    """Què es veuria a la pantalla: abans, cada imatge sola; ara, la mitjana i res que només surti un cop."""
    files = pickle.loads(SORTIDA.read_bytes())
    ocells, plantes = [f for f in files if f["especie"]], [f for f in files if not f["especie"]]
    print(f"{len({f['fitxer'] for f in ocells})} fotos d'ocells i {len({f['fitxer'] for f in plantes})} de plantes, {SEGUIDES} imatges de cada una i condició")
    print(f"{'':28}| abans, per imatge: segur bé, mal, «potser» bé, mal | ara, per ocell: segur bé, mal, dubta i hi és, dubta i no hi és, res")
    for nom in [*CONDICIONS, "totes"]:
        abans, ara = Counter(), Counter()
        for f in ocells:
            if nom not in (f["condicio"], "totes"):
                continue
            for especie, valor in (s["propostes"][0] for s in f["seguides"] if s):
                if valor >= SEMBLA:
                    abans["segur" if valor >= SEGUR else "potser", especie == f["especie"]] += 1
            noms, vist = mitjana(f["seguides"])
            if vist < 2 or not noms:
                ara["res"] += 1
            elif noms[0][1] >= SEGUR:
                ara["segur", noms[0][0] == f["especie"]] += 1
            else:
                ara["dubta", f["especie"] in [e for e, _ in noms[:3]]] += 1
        columnes = [("segur", True), ("segur", False), ("potser", True), ("potser", False)]
        print(f"{nom:28}|", *(f"{abans[c]:5}" for c in columnes), "|", *(f"{ara[c]:5}" for c in [("segur", True), ("segur", False), ("dubta", True), ("dubta", False), "res"]))
    amb = [f for f in plantes if any(f["seguides"])]
    print(f"Plantes: d'ocell, alguna caixa en {len(amb)} de {len(plantes)} escenes; en dues imatges o més, {sum(mitjana(f['seguides'])[1] >= 2 for f in amb)}")


if __name__ == "__main__":
    if "--regles" not in sys.argv:
        mesura()
    regles()
