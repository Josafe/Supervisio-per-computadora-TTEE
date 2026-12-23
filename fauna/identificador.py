"""Proposa l'espècie d'un ocell amb BioCLIP 2, sense entrenar-lo (RF-2).

El model converteix cada foto i cada nom científic en un vector. L'espècie proposada
és la del nom que s'assembla més a la foto.
"""
import csv
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
MODEL = ARREL / "models" / "bioclip-2"
VIGILATS = ARREL / "dades" / "ocells_vigilats.csv"
FRASES = ["a photo of {}.", "a photo of a {}.", "a photo of the {}, a type of bird."]
LOT = 16


def carrega_vigilats(cami=VIGILATS):
    """Espècies del catàleg espanyol d'exòtiques invasores."""
    with open(cami, encoding="utf-8", newline="") as fitxer:
        return {fila["especie"] for fila in csv.DictReader(fitxer)}


def noms_possibles(llista, vigilats):
    """Els ocells del Delta i, a més, els vigilats que encara no hi són."""
    return list(llista) + sorted(vigilats - set(llista))


class Identificador:
    def __init__(self, noms):
        import open_clip  # triguen a carregar: només quan calen
        import torch

        self.torch = torch
        self.aparell = "cuda" if torch.cuda.is_available() else "cpu"
        origen = f"local-dir:{MODEL.as_posix()}"
        self.model, _, self.prepara = open_clip.create_model_and_transforms(origen, device=self.aparell)
        self.model.eval()
        self.tokenitzador = open_clip.get_tokenizer(origen)
        self.noms = list(noms)
        self.text = self.vectors_text(self.noms)

    def _calcula(self):
        return self.torch.autocast(self.aparell, enabled=self.aparell == "cuda")

    def vectors_text(self, noms):
        """Un vector per espècie: la mitjana de les frases, de llargada 1."""
        vectors = []
        with self.torch.inference_mode(), self._calcula():
            for nom in noms:
                frases = self.tokenitzador([f.format(nom) for f in FRASES]).to(self.aparell)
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

    def identifica(self, imatges, quantes=5):
        """Per a cada imatge, [(espècie, confiança)] de més a menys probable."""
        if not imatges:
            return []
        with self.torch.inference_mode():
            semblances = self.vectors_foto(imatges) @ self.text.T
            valors, posicions = (self.model.logit_scale.exp() * semblances).softmax(dim=1).topk(quantes, dim=1)
        return [[(self.noms[i], v) for i, v in zip(p, vs)]
                for p, vs in zip(posicions.tolist(), valors.tolist())]
