"""Troba els ocells i altres objectes d'una foto amb RF-DETR i en fa retalls (RF-1 i RF-12)."""
from pathlib import Path

PESOS = Path(__file__).resolve().parent.parent / "models" / "rf-detr" / "medium_coco.pth"
OCELL, PERSONA = "ocell", "persona"
# El nostre nom i el número que té a COCO, amb què es va entrenar el detector.
TIPUS = {OCELL: 16, PERSONA: 1, "bicicleta": 2, "cotxe": 3, "moto": 4, "camió": 8, "barca": 9,
         "gat": 17, "gos": 18, "cavall": 19, "ovella": 20, "vaca": 21}
NOMS = {numero: nom for nom, numero in TIPUS.items()}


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


def solapament(a, b):
    """Part que comparteixen dues caixes: 0 si no es toquen, 1 si són la mateixa."""
    amplada = min(a[2], b[2]) - max(a[0], b[0])
    alcada = min(a[3], b[3]) - max(a[1], b[1])
    if amplada <= 0 or alcada <= 0:
        return 0
    comu = amplada * alcada
    return comu / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - comu)


def sense_repetits(objectes, minim=0.7):
    """Índexs dels objectes que valen, quan el detector dona dos noms a la mateixa caixa.

    objectes: [(tipus, caixa, confiança), ...]
    Es queda el nom més segur, però un ocell no es treu mai: és el que no es pot perdre.
    """
    queden = []
    for i in sorted(range(len(objectes)), key=lambda i: -objectes[i][2]):
        tipus, caixa, _ = objectes[i]
        if tipus == OCELL or not any(tipus != objectes[j][0] and solapament(caixa, objectes[j][1]) > minim
                                     for j in queden):
            queden.append(i)
    return sorted(queden)


def de_gran_a_petit(objectes):
    return sorted(objectes, key=lambda o: (o[1][2] - o[1][0]) * (o[1][3] - o[1][1]), reverse=True)


class Detector:
    def __init__(self, llindar=0.3):
        from rfdetr import RFDETRMedium  # triga a carregar: només quan cal

        self.model = RFDETRMedium(pretrain_weights=str(PESOS))
        self.llindar = llindar

    def deteccions(self, imatge):
        """Retorna [(tipus, caixa, confiança)] amb els objectes de TIPUS."""
        trobats = self.model.predict(imatge, threshold=self.llindar)
        objectes = [(NOMS[int(numero)], tuple(map(float, caixa)), float(confianca))
                    for numero, caixa, confianca in zip(trobats.class_id, trobats.xyxy, trobats.confidence)
                    if int(numero) in NOMS]
        return [objectes[i] for i in sense_repetits(objectes)]

    def ocells(self, imatge):
        """Retorna [(caixa, confiança)], de l'ocell més gran al més petit."""
        return [(caixa, confianca) for tipus, caixa, confianca in de_gran_a_petit(self.deteccions(imatge))
                if tipus == OCELL]
