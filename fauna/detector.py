"""Troba els ocells i altres objectes d'una foto amb RF-DETR i en fa retalls (RF-1 i RF-12)."""
from math import ceil
from pathlib import Path
from threading import Lock

PESOS = Path(__file__).resolve().parent.parent / "models" / "rf-detr" / "medium_coco.pth"
OCELL, PERSONA = "ocell", "persona"
ANIMAL = "animal"  # qualsevol, quan es miren tots: aquest no el troba RF-DETR, sinó fauna/animals.py (RF-23)
IDENTIFICABLES = (OCELL, ANIMAL)  # d'aquests se'n diu l'espècie
# El nostre nom i el número que té a COCO, amb què es va entrenar el detector.
COCO = {OCELL: 16, PERSONA: 1, "bicicleta": 2, "cotxe": 3, "moto": 4, "camió": 8, "barca": 9,
         "gat": 17, "gos": 18, "cavall": 19, "ovella": 20, "vaca": 21}
COCO_ANIMALS = (OCELL, "gat", "gos", "cavall", "ovella", "vaca")
NOMS = {numero: nom for nom, numero in COCO.items()}
TIPUS = (OCELL, ANIMAL, *(nom for nom in COCO if nom != OCELL))
# El detector redueix cada imatge a 576 píxels: en una de gran, els ocells petits desapareixen (RF-21).
TROS, SOLAPEN = 1280, 256
# Un ocell gros ampliat s'ha de tornar a veure. Els petits no: ni els de veritat passarien (docs/resultats.md, 29).
SEGONA_MIRADA, SEGONA_CONFIANCA = 250, 0.3
ALHORA = 4  # quantes imatges mira la targeta gràfica de cop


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


def trossos(amplada, alcada, costat=TROS, solapen=SOLAPEN):
    """Els trossos en què es mira una imatge, com a caixes. Cap, si no passa de costat."""
    def talls(llarg):
        if llarg <= costat:
            return [(0, llarg)]
        quants = ceil((llarg - solapen) / (costat - solapen))
        inicis = [round(i * (llarg - costat) / (quants - 1)) for i in range(quants)]
        return [(inici, inici + costat) for inici in inicis]

    if max(amplada, alcada) <= costat:
        return []
    return [(x1, y1, x2, y2) for y1, y2 in talls(alcada) for x1, x2 in talls(amplada)]


def tallat(caixa, tros, mida, marge=2):
    """Si l'objecte toca una vora del tros que no és vora de la imatge: segurament continua a fora."""
    return (any(tros[i] > 0 and caixa[i] <= tros[i] + marge for i in (0, 1))
            or any(tros[i + 2] < mida[i] and caixa[i + 2] >= tros[i + 2] - marge for i in (0, 1)))


def area(caixa):
    return (caixa[2] - caixa[0]) * (caixa[3] - caixa[1])


def a_dins(a, b):
    """Part de la caixa més petita que queda dins de l'altra, de 0 a 1."""
    amplada = min(a[2], b[2]) - max(a[0], b[0])
    alcada = min(a[3], b[3]) - max(a[1], b[1])
    petita = min(area(a), area(b))
    return amplada * alcada / petita if amplada > 0 and alcada > 0 and petita > 0 else 0


def ajunta(sencera, per_tros, mida):
    """Ajunta el que s'ha trobat a la imatge sencera i a cada tros, sense comptar res dues vegades.

    sencera: [(tipus, caixa, confiança), ...]. per_tros: [(tros, objectes), ...], amb les caixes
    ja situades a la imatge sencera.
    """
    if not per_tros:
        return list(sencera)
    candidats = [(None, objecte) for objecte in sencera]
    candidats += [(tros, objecte) for tros, objectes in per_tros for objecte in objectes
                  # Un ocell tallat es veu sencer al tros del costat o a la imatge sencera. Una
                  # persona tallada es queda: s'ha de tapar tota (RF-13).
                  if objecte[0] == PERSONA or not tallat(objecte[1], tros, mida)]
    # L'única excepció: mig ocell pot semblar una persona. Es treu si és tota dins d'un ocell més segur.
    ocells = [objecte for _, objecte in candidats if objecte[0] == OCELL]
    candidats = [(tros, objecte) for tros, objecte in candidats
                 if not (objecte[0] == PERSONA and tros and tallat(objecte[1], tros, mida)
                         and any(area(o[1]) >= area(objecte[1]) and a_dins(objecte[1], o[1]) > 0.9
                                 and o[2] > objecte[2] for o in ocells))]
    queden = []
    # Primer els més segurs: una caixa dubtosa no pot fer fora la bona.
    for tros, (tipus, caixa, confianca) in sorted(candidats, key=lambda c: -c[1][2]):
        # En una mateixa mirada, dues caixes que se solapen poden ser dos ocells: només és el mateix
        # si l'una és dins de l'altra, com el coll i el cos.
        iguals = [i for i, (d_on, altre) in enumerate(queden)
                  if altre[0] == tipus and a_dins(caixa, altre[1]) > (0.9 if d_on == tros else 0.5)]
        if not iguals:
            queden.append((tros, (tipus, caixa, confianca)))
            continue
        d_on, (_, altra, segura) = queden[iguals[0]]
        if tipus == PERSONA:
            unio = (*map(min, caixa[:2], altra[:2]), *map(max, caixa[2:], altra[2:]))
            queden[iguals[0]] = (d_on, (tipus, unio, segura))
        elif len(iguals) == 1:  # si en són més, és una caixa per a tot un grup que ja s'ha vist per separat
            queden[iguals[0]] = (d_on, (tipus, max(caixa, altra, key=area), segura))
    return [objecte for _, objecte in queden]


def de_gran_a_petit(objectes):
    return sorted(objectes, key=lambda o: area(o[1]), reverse=True)


class Detector:
    def __init__(self, llindar=0.3):
        from rfdetr import RFDETRMedium  # triga a carregar: només quan cal

        self.model = RFDETRMedium(pretrain_weights=str(PESOS))
        self.llindar = llindar
        self.pany = Lock()  # el fan servir la cua d'anàlisis i les proves en viu

    def deteccions(self, imatge, costat=TROS, solapen=SOLAPEN, llindar=None, noms=NOMS):
        """Retorna [(tipus, caixa, confiança)] amb els objectes de COCO. Amb trossos més petits en troba de més petits, però s'enganya més.

        llindar: per no dependre del de l'anàlisi que s'estigui fent, que és el que val si no se'n diu cap.
        noms: quins objectes de COCO es volen, pel seu número.
        """
        talls = trossos(*imatge.size, costat, solapen)
        sencera, *per_tros = self._mira([imatge, *map(imatge.crop, talls)], llindar, noms)
        situats = [(tros, [(tipus, (x1 + tros[0], y1 + tros[1], x2 + tros[0], y2 + tros[1]), confianca)
                           for tipus, (x1, y1, x2, y2), confianca in objectes])
                   for tros, objectes in zip(talls, per_tros)]
        objectes = ajunta(sencera, situats, imatge.size)
        return [objectes[i] for i in sense_repetits(objectes)]

    def _mira(self, imatges, llindar=None, noms=NOMS):
        """El que troba el model a cada imatge. Si no es diu res, només dels tipus que coneixen els filtres."""
        return [[(noms[numero], caixa, confianca) for numero, caixa, confianca in trobats if numero in noms]
                for trobats in self.numeros(imatges, self.llindar if llindar is None else llindar)]

    def numeros(self, imatges, llindar):
        """Per a cada imatge, [(número de COCO, caixa, confiança)]."""
        resultats = []
        for i in range(0, len(imatges), ALHORA):
            grup = imatges[i:i + ALHORA]
            with self.pany:
                trobats = self.model.predict(grup if len(grup) > 1 else grup[0], threshold=llindar)
            resultats += trobats if isinstance(trobats, list) else [trobats]
        return [[(int(numero), tuple(map(float, caixa)), float(confianca))
                 for numero, caixa, confianca in zip(t.class_id, t.xyxy, t.confidence)]
                for t in resultats]

    def confirma(self, retall):
        """Si en aquest retall, vist de prop, hi continua havent un ocell. Dels petits diu sempre que sí."""
        if min(retall.size) < SEGONA_MIRADA:
            return True
        return any(numero == COCO[OCELL] for numero, *_ in self.numeros([retall.resize((576, 576))], SEGONA_CONFIANCA)[0])

    def ocells(self, imatge):
        """Retorna [(caixa, confiança)], de l'ocell més gran al més petit."""
        return [(caixa, confianca) for tipus, caixa, confianca in de_gran_a_petit(self.deteccions(imatge))
                if tipus == OCELL]
