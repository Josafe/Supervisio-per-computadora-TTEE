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
PLANTES_VIGILADES = LLISTA.with_name("plantes_vigilades.csv")
ARRIBADES = LLISTA.with_name("aquatiques_arribades.csv")  # són a Catalunya però no a les altres llistes: es reconeixen i no avisen
# {lloc: com acaben els seus fitxers}. Per afegir-ne un: scripts/llista_especies.py --zona
LLOCS = {EBRE: "delta", LLOBREGAT: "llobregat"}
FITXERS = (VIGILATS, ALTRES_VIGILATS, PLANTES_VIGILADES, ARRIBADES, *(LLISTA.with_name(f"{quins}_{acaba}.csv") for acaba in LLOCS.values() for quins in ("ocells", "altres", "plantes")))
# Invasores del catàleg que en un lloc ja es veuen cada dia: allà no avisen, si la càmera no ho demana (RF-33).
COMUNES = {LLOBREGAT: {"Estrilda astrild", "Myiopsitta monachus", "Psittacula krameri"}}
FRASES = ["a photo of {}.", "a photo of a {}.", "a photo of the {}, a type of bird."]
LOT, LOT_TEXT = 16, 64  # fotos i noms que es calculen d'un cop
PLANTA, ALGA = "planta", "alga"


def carrega_vigilats(cami=VIGILATS):
    """Espècies del catàleg espanyol d'exòtiques invasores."""
    with open(cami, encoding="utf-8", newline="") as fitxer:
        return {fila["especie"] for fila in csv.DictReader(fitxer)}


def noms_possibles(llista, vigilats):
    """Els ocells del Delta i, a més, els vigilats que encara no hi són."""
    return list(llista) + sorted(vigilats - set(llista))


def carrega_altres(cami=ALTRES, vigilats=ALTRES_VIGILATS):
    """Com carrega_llista(), però dels animals que no són ocells, o de les plantes. Cada un porta el seu «grup»."""
    llista = carrega_llista(cami)
    for cami in (cami, vigilats, ARRIBADES):
        with open(cami, encoding="utf-8", newline="") as fitxer:
            for fila in csv.DictReader(fitxer):
                if cami == ARRIBADES and (fila["grup"] == ALGA) == (vigilats == ALTRES_VIGILATS):
                    continue  # són les de l'altra llista
                llista.setdefault(fila["especie"], {"recents": 0, "mesos": [0] * 12})["grup"] = fila["grup"]
    return llista


Llistes = namedtuple("Llistes", "llista vigilats ocells altres plantes", defaults=((),))


def carrega_llistes(lloc=EBRE):
    """El que se sap de les espècies en un lloc.

    llista i vigilats: de tot, les observacions d'allà i el que hi avisa sempre. ocells, altres (animals) i plantes: els noms
    que es poden proposar, que són els de tots els llocs. Si no, el que és d'un altre lloc rebria el nom d'un que s'hi assembla.
    """
    aus, altres, plantes = ({l: carrega(LLISTA.with_name(f"{quins}_{acaba}.csv")) for l, acaba in LLOCS.items()}
                            for quins, carrega in (("ocells", carrega_llista), ("altres", carrega_altres),
                                                   ("plantes", lambda cami: carrega_altres(cami, PLANTES_VIGILADES))))
    vigilats = carrega_vigilats()
    noms_altres, noms_plantes = ({nom: dades["grup"] for llista in totes.values() for nom, dades in llista.items()} for totes in (altres, plantes))
    # Els que aquí no hi són també han de dir de quin grup són: no es jutgen com els ocells (RF-23).
    d_altres_llocs = {nom: {"recents": 0, "mesos": [0] * 12, "grup": grup} for nom, grup in (noms_altres | noms_plantes).items()}
    return Llistes({**d_altres_llocs, **plantes[lloc], **altres[lloc], **aus[lloc]},
                   (vigilats | carrega_vigilats(ALTRES_VIGILATS) | carrega_vigilats(PLANTES_VIGILADES)) - COMUNES.get(lloc, set()),
                   noms_possibles({nom: None for llista in aus.values() for nom in llista}, vigilats), list(noms_altres), list(noms_plantes))


def amplia(llistes, propis):
    """Les llistes de cada lloc amb els animals i les plantes afegits des de l'aplicació (RF-36). No se'n saben observacions: només si han d'avisar o no."""
    animals = [p for p in propis if p["mena"] == ANIMAL and p["cerca"]]
    aus, altres = ([p["cerca"] for p in animals if (p["grup"] == OCELL) == quins] for quins in (True, False))
    plantes = [p for p in propis if p["mena"] == PLANTA and p["cerca"]]
    entrades = {p["cerca"]: {"recents": 0, "mesos": [0] * 12, "propi": p["descripcio"], **({} if p["grup"] == OCELL else {"grup": p["grup"] or p["mena"]})}
                for p in animals + plantes}
    avisen = {p["cerca"] for p in animals if p["avisa"]}
    return {lloc: Llistes({**ll.llista, **entrades}, ll.vigilats | avisen, [*ll.ocells, *aus], [*ll.altres, *altres],
                           [*ll.plantes, *(p["cerca"] for p in plantes)]) for lloc, ll in llistes.items()}


class Identificador:
    def __init__(self, noms, altres=(), plantes=()):
        """noms: els ocells. altres: els animals que només es proposen quan es miren tots. plantes: també les algues."""
        import open_clip  # triguen a carregar: només quan calen
        import torch

        self.torch = torch
        self.aparell = "cuda" if torch.cuda.is_available() else "cpu"
        origen = f"local-dir:{MODEL.as_posix()}"
        self.model, _, self.prepara = open_clip.create_model_and_transforms(origen, device=self.aparell)
        self.model.eval()
        self.tokenitzador = open_clip.get_tokenizer(origen)
        self.pany, self.fets = Lock(), {}
        self.posa(noms, altres, plantes)

    def posa(self, noms, altres=(), plantes=()):
        """Canvia els noms que es poden proposar. Dels que ja hi eren no cal tornar a calcular res."""
        ocells = list(noms), self._text(noms, FRASES)
        with self.pany:
            self.ocells, self.altres, self.plantes, self.junts = ocells, list(altres), list(plantes), {}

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
            for i in range(0, len(noms), LOT_TEXT):
                lot = noms[i:i + LOT_TEXT]
                frases = self.tokenitzador([f.format(nom) for nom in lot for f in frases_model]).to(self.aparell)
                v = self.model.encode_text(frases, normalize=True).float().view(len(lot), len(frases_model), -1).mean(dim=1)
                vectors.append(v / v.norm(dim=1, keepdim=True))
        return self.torch.cat(vectors)

    def vectors_foto(self, imatges):
        vectors = []
        with self.torch.inference_mode(), self._calcula():
            for i in range(0, len(imatges), LOT):
                lot = self.torch.stack([self.prepara(imatge) for imatge in imatges[i:i + LOT]])
                vectors.append(self.model.encode_image(lot.to(self.aparell), normalize=True))
        return self.torch.cat(vectors).float()

    def identifica(self, imatges, quantes=5, tots=False, plantes=False):
        """Per a cada imatge, [(espècie, confiança)] de més a menys probable.

        tots: no només ocells, sinó qualsevol animal. plantes: animals i plantes alhora.
        """
        return [propostes for propostes, _ in self.identifica_i_vectors(imatges, quantes, tots, plantes)]

    def identifica_i_vectors(self, imatges, quantes=5, tots=False, plantes=False):
        """Com identifica(), però amb el vector de cada foto: [(propostes, vector)]."""
        if not imatges:
            return []
        with self.pany:
            noms, text = self.ocells
            if tots or plantes:
                if plantes not in self.junts:  # la tercera frase diu que és un ocell
                    mes = self.altres + (self.plantes if plantes else [])
                    self.junts[plantes] = noms + mes, self.torch.cat([text, self._text(mes, FRASES[:2])]) if mes else text
                noms, text = self.junts[plantes]
        with self.torch.inference_mode():
            vectors = self.vectors_foto(imatges)
            semblances = vectors @ text.T
            valors, posicions = (self.model.logit_scale.exp() * semblances).softmax(dim=1).topk(quantes, dim=1)
        return [([(noms[i], v) for i, v in zip(p, vs)], vector)
                for p, vs, vector in zip(posicions.tolist(), valors.tolist(), vectors.tolist())]
