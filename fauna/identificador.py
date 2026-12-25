"""Proposa l'espècie d'un animal amb BioCLIP 2, sense entrenar-lo (RF-2).

El model converteix cada foto i cada nom científic en un vector. L'espècie proposada
és la del nom que s'assembla més a la foto.
"""
import csv
from collections import namedtuple
from pathlib import Path
from threading import Lock

from fauna.avisos import LLISTA, carrega_llista
from fauna.detector import ANIMAL, OCELL
from fauna.filtres import EBRE, LLOBREGAT

ARREL = Path(__file__).resolve().parent.parent
MODEL = ARREL / "models" / "bioclip-2"
VIGILATS = ARREL / "dades" / "ocells_vigilats.csv"
ALTRES, ALTRES_VIGILATS = LLISTA.with_name("altres_delta.csv"), LLISTA.with_name("altres_vigilats.csv")
# {lloc: com acaben els seus fitxers}. Per afegir-ne un: scripts/llista_especies.py --zona
LLOCS = {EBRE: "delta", LLOBREGAT: "llobregat"}
FITXERS = (VIGILATS, ALTRES_VIGILATS, *(LLISTA.with_name(f"{quins}_{acaba}.csv") for acaba in LLOCS.values() for quins in ("ocells", "altres")))
# Invasores del catàleg que en un lloc ja es veuen cada dia: allà no avisen, si la càmera no ho demana (RF-33).
COMUNES = {LLOBREGAT: {"Estrilda astrild", "Myiopsitta monachus", "Psittacula krameri"}}
FRASES = ["a photo of {}.", "a photo of a {}.", "a photo of the {}, a type of bird."]
LOT = 16


def carrega_vigilats(cami=VIGILATS):
    """Espècies del catàleg espanyol d'exòtiques invasores."""
    with open(cami, encoding="utf-8", newline="") as fitxer:
        return {fila["especie"] for fila in csv.DictReader(fitxer)}


def noms_possibles(llista, vigilats):
    """Els ocells del Delta i, a més, els vigilats que encara no hi són."""
    return list(llista) + sorted(vigilats - set(llista))


def carrega_altres(cami=ALTRES):
    """Com carrega_llista(), però dels animals que no són ocells. Cada un porta el seu «grup»."""
    llista = carrega_llista(cami)
    for cami in (cami, ALTRES_VIGILATS):
        with open(cami, encoding="utf-8", newline="") as fitxer:
            for fila in csv.DictReader(fitxer):
                llista.setdefault(fila["especie"], {"recents": 0, "mesos": [0] * 12})["grup"] = fila["grup"]
    return llista


Llistes = namedtuple("Llistes", "llista vigilats ocells altres")


def carrega_llistes(lloc=EBRE):
    """El que se sap de les espècies en un lloc.

    llista i vigilats: de tots els animals, les observacions d'allà i els que hi avisen sempre. ocells i altres: els noms
    que es poden proposar, que són els de tots els llocs. Si no, el que és d'un altre lloc rebria el nom d'un que s'hi assembla.
    """
    aus, altres = ({l: carrega(LLISTA.with_name(f"{quins}_{acaba}.csv")) for l, acaba in LLOCS.items()}
                   for quins, carrega in (("ocells", carrega_llista), ("altres", carrega_altres)))
    vigilats = carrega_vigilats()
    noms_altres = {nom: dades["grup"] for llista in altres.values() for nom, dades in llista.items()}
    # Els que aquí no hi són també han de dir de quin grup són: no es jutgen com els ocells (RF-23).
    d_altres_llocs = {nom: {"recents": 0, "mesos": [0] * 12, "grup": grup} for nom, grup in noms_altres.items()}
    return Llistes({**d_altres_llocs, **altres[lloc], **aus[lloc]},
                   (vigilats | carrega_vigilats(ALTRES_VIGILATS)) - COMUNES.get(lloc, set()),
                   noms_possibles({nom: None for llista in aus.values() for nom in llista}, vigilats), list(noms_altres))


def amplia(llistes, propis):
    """Les llistes de cada lloc amb els animals afegits des de l'aplicació (RF-36). No se'n saben observacions: només si han d'avisar o no."""
    animals = [p for p in propis if p["mena"] == ANIMAL and p["cerca"]]
    aus, altres = ([p["cerca"] for p in animals if (p["grup"] == OCELL) == quins] for quins in (True, False))
    entrades = {p["cerca"]: {"recents": 0, "mesos": [0] * 12, "propi": p["descripcio"], **({} if p["grup"] == OCELL else {"grup": p["grup"]})} for p in animals}
    avisen = {p["cerca"] for p in animals if p["avisa"]}
    return {lloc: Llistes({**ll.llista, **entrades}, ll.vigilats | avisen, [*ll.ocells, *aus], [*ll.altres, *altres]) for lloc, ll in llistes.items()}


class Identificador:
    def __init__(self, noms, altres=()):
        """noms: els ocells. altres: els animals que només es proposen quan es miren tots."""
        import open_clip  # triguen a carregar: només quan calen
        import torch

        self.torch = torch
        self.aparell = "cuda" if torch.cuda.is_available() else "cpu"
        origen = f"local-dir:{MODEL.as_posix()}"
        self.model, _, self.prepara = open_clip.create_model_and_transforms(origen, device=self.aparell)
        self.model.eval()
        self.tokenitzador = open_clip.get_tokenizer(origen)
        self.pany, self.fets = Lock(), {}
        self.posa(noms, altres)

    def posa(self, noms, altres=()):
        """Canvia els noms que es poden proposar. Dels que ja hi eren no cal tornar a calcular res."""
        ocells = list(noms), self._text(noms, FRASES)
        with self.pany:
            self.ocells, self.altres, self.tots = ocells, list(altres), None

    def _text(self, noms, frases):
        falten = [nom for nom in noms if (nom, frases[-1]) not in self.fets]
        if falten:
            self.fets.update(zip([(nom, frases[-1]) for nom in falten], self.vectors_text(falten, frases)))
        return self.torch.stack([self.fets[nom, frases[-1]] for nom in noms])

    def _calcula(self):
        return self.torch.autocast(self.aparell, enabled=self.aparell == "cuda")

    def vectors_text(self, noms, frases_model=FRASES):
        """Un vector per espècie: la mitjana de les frases, de llargada 1."""
        vectors = []
        with self.torch.inference_mode(), self._calcula():
            for nom in noms:
                frases = self.tokenitzador([f.format(nom) for f in frases_model]).to(self.aparell)
                v = self.model.encode_text(frases, normalize=True).mean(dim=0)
                vectors.append(v / v.norm())
        return self.torch.stack(vectors).float()

    def vectors_foto(self, imatges):
        vectors = []
        with self.torch.inference_mode(), self._calcula():
            for i in range(0, len(imatges), LOT):
                lot = self.torch.stack([self.prepara(imatge) for imatge in imatges[i:i + LOT]])
                vectors.append(self.model.encode_image(lot.to(self.aparell), normalize=True))
        return self.torch.cat(vectors).float()

    def identifica(self, imatges, quantes=5, tots=False):
        """Per a cada imatge, [(espècie, confiança)] de més a menys probable. tots: no només ocells."""
        if not imatges:
            return []
        with self.pany:
            if tots and self.tots is None:  # la tercera frase diu que és un ocell
                noms, text = self.ocells
                self.tots = noms + self.altres, self.torch.cat([text, self._text(self.altres, FRASES[:2])]) if self.altres else text
            noms, text = self.tots if tots else self.ocells
        with self.torch.inference_mode():
            semblances = self.vectors_foto(imatges) @ text.T
            valors, posicions = (self.model.logit_scale.exp() * semblances).softmax(dim=1).topk(quantes, dim=1)
        return [[(noms[i], v) for i, v in zip(p, vs)]
                for p, vs in zip(posicions.tolist(), valors.tolist())]
