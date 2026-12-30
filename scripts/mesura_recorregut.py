"""Compara maneres de recórrer el paisatge amb una càmera que gira i fa zoom, sense càmera ni models (RF-51).

És un càlcul: hi ha ocells en un camp pla, cada un amb la seva mida i el seu lloc, que arriben i se'n van. La probabilitat de trobar-los i de
saber-ne el nom segons els píxels surt de docs/resultats.md, 37 i 48. Els temps de la càmera són suposats: cal canviar-los pels d'una de veritat.
No hi ha canyís que els tapi, ni boira, ni ocells que passen volant: amb una càmera de veritat en sortiran menys.

Ús: .venv/Scripts/python scripts/mesura_recorregut.py [--tot]
"""
import csv
import math
import random
import sys
from bisect import bisect
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import accumulate
from pathlib import Path
from statistics import mean, stdev

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.recorregut import BUSCA, Mirada, Optica, Recorregut, fila, per_franges  # noqa: E402

HORES, PROVES = 3, 24
DES, FINS, A_PROP, LLUNY = -90, 90, 10, 600  # graus i metres
OPTICA = Optica()
# Llarg de l'ocell en píxels -> part que se'n troba, amb scripts/mesura_petits.py i un llindar de 0,3. De 130 amunt, suposat.
TROBA = {"com ara": [(0, 0), (16, 0), (24, .04), (32, .07), (40, .20), (60, .37), (90, .57), (130, .84), (200, .95)],
         "a trossos de 640": [(0, 0), (12, 0), (16, .01), (24, .07), (32, .21), (40, .50), (60, .63), (90, .83), (130, .94), (200, .97)]}
# Part que rep el nom bo, i el dolent, amb un 80 % o més de seguretat. Mesurat.
BO = [(0, 0), (12, 0), (16, .023), (24, .195), (32, .377), (48, .615), (64, .713), (128, .81), (300, .88)]
DOLENT = [(0, 0), (12, 0), (16, .003), (24, .021), (32, .018), (48, .024), (64, .019), (128, .016), (300, .007)]


@dataclass(frozen=True)
class Motor:
    gir: float = 60  # graus per segon
    zoom: float = 4  # segons d'una punta a l'altra
    enfoca: float = 1  # segons, després de cada moviment
    mira: float = 1.5  # segons: tres imatges separades 0,4 segons, i el que triguen els models

    def triga(self, a, b):
        gira = math.hypot(b.pan - a.pan, b.tilt - a.tilt) / self.gir
        amplia = self.zoom * abs(math.log(b.focal / a.focal)) / math.log(OPTICA.focal_max / OPTICA.focal_min)
        return max(gira, amplia) + self.enfoca + self.mira


def corba(punts, x):
    i = bisect([p[0] for p in punts], x)
    if i == len(punts):
        return punts[-1][1]
    (x1, y1), (x2, y2) = punts[i - 1], punts[i]
    return y1 + (y2 - y1) * (x - x1) / (x2 - x1)


def ocells_del_delta():
    """[(espècie, metres)] i els pesos: l'arrel de les observacions, perquè els comuns no ho siguin tot."""
    with (ARREL / "dades" / "fitxes.csv").open(encoding="utf-8", newline="") as fitxer:
        llargs = {f["especie"]: float(f["llargada"]) / 100 for f in csv.DictReader(fitxer) if f["llargada"]}
    with (ARREL / "dades" / "ocells_delta.csv").open(encoding="utf-8", newline="") as fitxer:
        files = [(f["especie"], int(f["des_de_2016"])) for f in csv.DictReader(fitxer) if f["especie"] in llargs]
    return [(e, llargs[e]) for e, _ in files], list(accumulate(math.sqrt(n) for _, n in files))


@dataclass
class Ocell:
    metres: float
    distancia: float
    pan: float
    tilt: float
    arriba: float
    marxa: float
    # Cada ocell té la seva sort, sempre la mateixa: mirar-lo deu cops no el fa més fàcil.
    es_troba: float
    te_nom: float


def paisatge(atzar, alhora, estada, alcada):
    especies, pesos = ocells_del_delta()
    segons, ocells = HORES * 3600, []
    moment = -3 * estada
    while moment < segons:
        moment += atzar.expovariate(alhora / estada)
        distancia = math.sqrt(atzar.uniform(A_PROP ** 2, LLUNY ** 2))  # tants per metre quadrat a prop com lluny
        ocells.append(Ocell(atzar.choices(especies, cum_weights=pesos)[0][1], distancia, atzar.uniform(DES, FINS), -math.degrees(math.atan(alcada / distancia)),
                            moment, moment + atzar.expovariate(1 / estada), atzar.random(), atzar.random()))
    return [o for o in ocells if o.marxa > 0 and o.arriba < segons]


def caixa(mirada, ocell):
    """On surt a la imatge, de 0 a 1, o None. Fa 0,5 d'alt per cada 1 de llarg."""
    ample, alt = OPTICA.camp(mirada.focal)
    if abs(ocell.pan - mirada.pan) > ample or abs(ocell.tilt - mirada.tilt) > alt:
        return None
    pan, tilt, centre = math.radians(ocell.pan - mirada.pan), math.radians(ocell.tilt), math.radians(mirada.tilt)
    fons = math.cos(tilt) * math.cos(pan) * math.cos(centre) + math.sin(tilt) * math.sin(centre)
    x = math.cos(tilt) * math.sin(pan) / fons / math.tan(math.radians(ample / 2))
    y = (math.sin(tilt) * math.cos(centre) - math.cos(tilt) * math.cos(pan) * math.sin(centre)) / fons / math.tan(math.radians(alt / 2))
    if max(abs(x), abs(y)) > 1:
        return None
    llarg = OPTICA.pixels(ocell.metres, ocell.distancia, mirada.focal)
    meitat = llarg / OPTICA.ample / 2, llarg / OPTICA.alt / 4
    return (x + 1) / 2 - meitat[0], (1 - y) / 2 - meitat[1], (x + 1) / 2 + meitat[0], (1 - y) / 2 + meitat[1]


def prova(dades):
    """Una tarda. Retorna quina part dels ocells s'ha trobat i anomenat, i què ha costat."""
    llavor, mirades, acosta, motor, alhora, estada, alcada, falses, detector = dades
    atzar = random.Random(llavor)
    ocells, ara = paisatge(atzar, alhora, estada, alcada), 0.0
    recorregut, on = Recorregut(OPTICA, mirades, acosta), mirades[0]
    trobats, bons, dolents, primera, acostades = set(), set(), set(), None, 0
    while ara < HORES * 3600:
        mirada, a_prop = recorregut.seguent(ara)
        ara += motor.triga(on, mirada)
        on, caixes, acostades = mirada, [], acostades + a_prop
        for i, ocell in enumerate(ocells):
            if ocell.arriba <= ara < ocell.marxa and (c := caixa(mirada, ocell)):
                pixels = OPTICA.pixels(ocell.metres, ocell.distancia, mirada.focal)
                if ocell.es_troba >= corba(TROBA[detector], pixels):
                    continue
                trobats.add(i)
                if ocell.te_nom < corba(BO, pixels):
                    bons.add(i)
                elif ocell.te_nom > 1 - corba(DOLENT, pixels):
                    dolents.add(i)
                else:
                    caixes.append(c)
        if not a_prop:
            while atzar.random() < falses / (1 + falses):  # una fulla o una pedra que sembla un ocell
                x, y, m = atzar.uniform(.05, .9), atzar.uniform(.05, .9), atzar.uniform(12, 60) / OPTICA.ample
                caixes.append((x, y, x + m, y + m))
        recorregut.ha_vist(mirada, caixes, ara)
        if recorregut.voltes and primera is None:
            primera = ara
    franges = [(0, 100), (100, 200), (200, 400), (400, LLUNY)]
    per_franja = [mean([i in bons for i, o in enumerate(ocells) if a <= o.distancia < b] or [0]) for a, b in franges]
    n = len(ocells)
    return [len(trobats) / n, len(bons) / n, len(dolents) / n, *per_franja, (primera or HORES * 3600) / 60, acostades / HORES]


def maneres(alcada, busca):
    curt, llarg = OPTICA.focal_min, OPTICA.focal_max
    mig = OPTICA.focal_per(busca, 0.3, 200)
    dalt, alt = -math.degrees(math.atan(alcada / LLUNY)), OPTICA.camp(llarg)[1]
    files = math.ceil((math.degrees(math.atan(alcada / A_PROP)) + dalt) / (alt * .9))
    tot = [m for i in range(files) for m in fila(OPTICA, dalt - alt * (.4 + .9 * i), llarg, DES, FINS)]
    alt = OPTICA.camp(mig)[1]
    files = math.ceil((math.degrees(math.atan(alcada / A_PROP)) + dalt) / (alt * .9))
    igual = [m for i in range(files) for m in fila(OPTICA, dalt - alt * (.4 + .9 * i), mig, DES, FINS)]
    franges = per_franges(OPTICA, alcada, LLUNY, A_PROP, DES, FINS, busca)
    return {"Quieta, sense zoom": ([Mirada(0, dalt - OPTICA.camp(curt)[1] * .4, curt)], False),
            "Tot amb el màxim zoom": (tot, False),
            "Zoom mitjà": (igual, False), "Zoom mitjà, i s'acosta": (igual, True),
            "Per franges": (franges, False), "Per franges, i s'acosta": (franges, True)}


MILLOR = "Per franges, i s'acosta"


def compara(fils, titol, quines=(MILLOR,), motor=Motor(), alhora=30, estada=600, alcada=10, falses=1, detector="a trossos de 640", busca=BUSCA):
    print(f"\n{titol}")
    for nom, (mirades, acosta) in maneres(alcada, busca).items():
        if quines and nom not in quines:
            continue
        surt = list(fils.map(prova, [(k, mirades, acosta, motor, alhora, estada, alcada, falses, detector) for k in range(PROVES)]))
        c = [mean(x) for x in zip(*surt)]
        print(f"{nom:26} {len(mirades):7} | {c[0]:6.0%} | {c[1]:5.0%} (±{2 * stdev(s[1] for s in surt) / PROVES ** .5:.0%}) | {c[2]:5.1%} | "
              + " ".join(f"{x:4.0%}" for x in c[3:7]) + f" | {c[7]:6.1f} | {c[8]:5.0f}", flush=True)


def main():
    amb = ["Zoom mitjà, i s'acosta", MILLOR]
    print("mirades | trobats | nom bo (±) | nom dolent | nom bo a <100, <200, <400, <600 m | minuts la 1a volta | acostaments/h")
    with ProcessPoolExecutor(6) as fils:
        for detector in TROBA:
            for busca in (24, 32, 40, 60, 90):
                compara(fils, f"Buscant a {busca} píxels, detector {detector}", detector=detector, busca=busca)
        compara(fils, "30 ocells alhora, que s'hi estan 10 minuts, des de 10 metres d'alt", None)
        if "--tot" not in sys.argv:
            return
        compara(fils, "S'hi estan 2 minuts", amb, estada=120)
        compara(fils, "S'hi estan 30 minuts", amb, estada=1800)
        compara(fils, "Des de 4 metres d'alt", amb, alcada=4)
        compara(fils, "Des de 20 metres d'alt", amb, alcada=20)
        compara(fils, "Una càmera lenta: gira a 20 graus per segon i triga 3 segons a enfocar", amb, motor=Motor(20, 8, 3, 1.5))
        compara(fils, "Cinc caixes falses per imatge", amb, falses=5)
        compara(fils, "150 ocells alhora", amb, alhora=150)


if __name__ == "__main__":
    main()
