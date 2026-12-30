"""Què fa una càmera que recorre el paisatge amb cada imatge (RF-51): què es dona per bo, i on cal acostar-se.

El detector mira a trossos petits, perquè els ocells llunyans fan pocs píxels. Així també marca fulles i pedres: per això un nom només
es dona per bo si l'ocell fa prou píxels, i la resta es torna a mirar de prop. No desa res: ho diu a qui li ho demana.
"""
from fauna.detector import COCO_ANIMALS, quadrat
from fauna.filtres import Filtres
from fauna.identificador import ALGA, PLANTA

COSTAT, SOLAPEN = 640, 96  # docs/resultats.md, 48
SEGUR, PIXELS = 0.8, 48  # com per desar sol el que es veu amb el telèfon (docs/resultats.md, 37)
ES_PLANTA = 0.5  # si és tan segur que és una planta, no cal acostar-s'hi


class Guaita:
    def __init__(self, analitzador, imatge, troba):
        """imatge(): la que veu la càmera ara mateix. troba(mirada, objecte): es crida amb cada animal que té nom."""
        self.analitzador, self.imatge, self.troba = analitzador, imatge, troba

    def objectes(self, imatge):
        """[{"caixa" (de 0 a 1), "pixels", "confianca", "propostes", "que"}]. «que» és "segur", "planta" o "dubte"."""
        # Un senglar pot sortir com a vaca, i un ocell lluny, com a gos: el tipus no compta, només l'espècie.
        trobats = [(caixa, confianca) for tipus, caixa, confianca in self.analitzador.detector.deteccions(imatge, COSTAT, SOLAPEN) if tipus in COCO_ANIMALS]
        retalls = [imatge.crop(quadrat(caixa, *imatge.size)) for caixa, _ in trobats]
        (ample, alt), llista = imatge.size, self.analitzador.jutgen(Filtres())[0]
        surten = []
        for (caixa, confianca), propostes in zip(trobats, self.analitzador.identificador.identifica(retalls, plantes=True)):
            (especie, seguretat), pixels = propostes[0], max(caixa[2] - caixa[0], caixa[3] - caixa[1])
            planta = llista.get(especie, {}).get("grup") in (PLANTA, ALGA)
            que = "planta" if planta and seguretat >= ES_PLANTA else "segur" if not planta and seguretat >= SEGUR and pixels >= PIXELS else "dubte"
            surten.append({"caixa": (caixa[0] / ample, caixa[1] / alt, caixa[2] / ample, caixa[3] / alt), "pixels": pixels,
                           "confianca": confianca, "propostes": propostes, "que": que})
        return surten

    def mira(self, mirada, a_prop):
        """Per a recorregut.recorre(): les caixes del que encara no se sap què és."""
        vistos = self.objectes(self.imatge())
        for objecte in vistos:
            if objecte["que"] == "segur":
                self.troba(mirada, objecte)
        return [o["caixa"] for o in vistos if o["que"] == "dubte"]
