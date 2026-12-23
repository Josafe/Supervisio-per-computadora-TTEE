"""Troba els ocells d'una foto amb RF-DETR i en fa retalls (RF-1)."""
from pathlib import Path

PESOS = Path(__file__).resolve().parent.parent / "models" / "rf-detr" / "medium_coco.pth"
OCELL = 16  # número de la classe «bird» a COCO


def quadrat(caixa, amplada, alcada, marge=0.2):
    """Converteix una caixa en un quadrat amb marge que no surt de la foto.

    És quadrat perquè BioCLIP 2 només mira el quadrat central: si el retall fos
    allargat, es perdrien els extrems de l'ocell.
    """
    x1, y1, x2, y2 = caixa
    costat = max(x2 - x1, y2 - y1) * (1 + 2 * marge)

    def tram(centre, limit):
        mida = min(costat, limit)
        inici = min(max(centre - mida / 2, 0), limit - mida)
        return round(inici), round(inici + mida)

    esquerra, dreta = tram((x1 + x2) / 2, amplada)
    dalt, baix = tram((y1 + y2) / 2, alcada)
    return esquerra, dalt, max(dreta, esquerra + 1), max(baix, dalt + 1)


class Detector:
    def __init__(self, llindar=0.3):
        from rfdetr import RFDETRMedium  # triga a carregar: només quan cal

        self.model = RFDETRMedium(pretrain_weights=str(PESOS))
        self.llindar = llindar

    def deteccions(self, imatge):
        """Retorna un sv.Detections només amb els ocells."""
        trobats = self.model.predict(imatge, threshold=self.llindar)
        return trobats[trobats.class_id == OCELL]

    def ocells(self, imatge):
        """Retorna [(caixa, confiança)], de l'ocell més gran al més petit."""
        trobats = self.deteccions(imatge)
        caixes = [(tuple(map(float, caixa)), float(confianca))
                  for caixa, confianca in zip(trobats.xyxy, trobats.confidence)]
        return sorted(caixes, key=lambda o: (o[0][2] - o[0][0]) * (o[0][3] - o[0][1]), reverse=True)
