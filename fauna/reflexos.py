"""Reconeix el reflex d'un ocell a l'aigua, perquè no es compti com un altre ocell (RF-58).

Un reflex és a sota de l'ocell i n'és la còpia cap per avall. Es busca aquesta còpia a la zona de sota, i una caixa que hi
caigui a sobre i s'hi assembli és el reflex. Dos ocells de veritat, l'un darrere l'altre, s'assemblen més tal com són que
del revés. Els números surten de mirar-ho (docs/resultats.md, 61).
"""
import cv2
import numpy as np

from fauna.detector import solapament

PETIT = 40  # píxels: d'una caixa més petita no es pot dir si és cap per avall
VORES = 0.25  # quant es poden separar de costat, en parts de la més ampla
BAIX = 0.35  # el reflex pot ser més curt que l'ocell, perquè sovint no s'hi veuen les cames, però no tant
DES_DE, FINS = -0.2, 0.7  # on pot començar: a partir dels peus, en parts de l'alçada de l'ocell
SEMBLA, MES_GIRAT = 0.35, 0.1  # quant s'han d'assemblar, i quant més del revés que del dret
DINS = 0.7  # quina part de la caixa ha de caure a la còpia, de dalt a baix
COSTAT, MARGE = 48, 5  # l'ocell es mira en petit, i es pot moure una mica de costat
IGUAL_DEL_REVES = 0.9  # a partir d'aquí, el que hi ha en una caixa és igual per dalt que per baix
LLIS = 2  # diferències de gris, de 0 a 255
RECORDA = 1.0  # segons: en un vídeo, el reflex d'un moment abans ho continua sent encara que ara no es vegi prou bé


def a_sota(dalt, baix):
    """Si la segona caixa és on hi podria haver el reflex de la primera."""
    (ax1, ay1, ax2, ay2), (bx1, by1, bx2, by2) = dalt, baix
    ample, alt = ax2 - ax1, ay2 - ay1
    return (min(ample, alt, bx2 - bx1, by2 - by1) >= PETIT and max(abs(ax1 - bx1), abs(ax2 - bx2)) < VORES * max(ample, bx2 - bx1)
            and by1 > ay2 + DES_DE * alt and by2 < ay2 + (1 + FINS) * alt and by2 - by1 > BAIX * alt)


def _petita(imatge, caixa, mida):
    """El tros d'imatge, en gris i a la mida que es demana. El que surt de la imatge repeteix la vora."""
    x1, y1, x2, y2 = map(round, caixa)
    alt, ample = imatge.shape[:2]
    dins = imatge[max(0, y1):min(alt, y2), max(0, x1):min(ample, x2)]
    fora = max(0, -y1), max(0, y2 - alt), max(0, -x1), max(0, x2 - ample)
    if any(fora):
        dins = cv2.copyMakeBorder(dins, *fora, cv2.BORDER_REPLICATE)
    return cv2.cvtColor(cv2.resize(dins, mida, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)


class Mirall:
    """La còpia capgirada d'un ocell, buscada a la zona de sota."""

    def __init__(self, imatge, ocell):
        x1, y1, x2, y2 = ocell
        self.escala = COSTAT / (y2 - y1)
        self.dalt = y2 + DES_DE * (y2 - y1)
        costat = (x2 - x1) * MARGE / COSTAT
        self.zona = _petita(imatge, (x1 - costat, self.dalt, x2 + costat, y2 + (1 + FINS) * (y2 - y1)),
                            (COSTAT + 2 * MARGE, round((1 + FINS - DES_DE) * COSTAT)))
        petit = _petita(imatge, ocell, (COSTAT, COSTAT))
        self.girada = petit[::-1]
        _, self.girat, _, self.on = cv2.minMaxLoc(cv2.matchTemplate(self.zona, self.girada, cv2.TM_CCOEFF_NORMED))
        # Un altre ocell pot mirar cap al mateix costat o cap a l'altre.
        self.dret = max(cv2.matchTemplate(self.zona, np.ascontiguousarray(dret), cv2.TM_CCOEFF_NORMED).max() for dret in (petit, petit[:, ::-1]))

    def hi_es(self):
        return self.girat > SEMBLA and self.girat - self.dret > MES_GIRAT

    def nota(self, caixa):
        """(quina part de la caixa cau a la còpia, quant s'hi assembla el tros que hi cau)."""
        x, y = self.on
        y1, y2 = ((v - self.dalt) * self.escala - y for v in (caixa[1], caixa[3]))
        des_de, fins = max(0, round(y1)), min(COSTAT, round(y2))
        if fins - des_de < 8:
            return 0, 0
        seu, tros = self.zona[y + des_de:y + fins, x:x + COSTAT], self.girada[des_de:fins]
        return (min(COSTAT, y2) - max(0, y1)) / (y2 - y1), float(cv2.matchTemplate(seu, tros, cv2.TM_CCOEFF_NORMED)[0, 0])


def es_reflex(imatge, dalt, baix):
    """Si la caixa de sota és el reflex de la de dalt. imatge: una matriu RGB."""
    mirall = Mirall(imatge, dalt)
    if not mirall.hi_es():
        return False
    dins, sembla = mirall.nota(baix)
    return dins > DINS and sembla > SEMBLA


def parelles(caixes):
    return [(i, j) for i, dalt in enumerate(caixes) for j, baix in enumerate(caixes) if i != j and a_sota(dalt, baix)]


def reflexos(imatge, caixes):
    """Quines d'aquestes caixes, pel seu lloc a la llista, són el reflex d'una altra."""
    return {j for i, j in parelles(caixes) if es_reflex(imatge, caixes[i], caixes[j])}


def es_simetric(retall):
    """Si un retall és igual per dalt que per baix, com una illeta de fang o una canya amb el seu reflex. Un ocell gairebé mai ho és."""
    petit = cv2.cvtColor(cv2.resize(np.asarray(retall), (64, 64), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)[4:60]
    if petit.std() < LLIS:
        return False  # en una imatge llisa no hi ha res per comparar
    # L'aigua no és sempre al mig: es prova de moure'l una mica amunt i avall.
    return float(cv2.matchTemplate(petit, petit[::-1][10:-10], cv2.TM_CCOEFF_NORMED).max()) > IGUAL_DEL_REVES


class Seguits:
    """Els reflexos d'un vídeo, fotograma a fotograma."""

    def __init__(self, fps):
        self.recorda, self.vistos, self.i = RECORDA * fps, [], 0

    def mira(self, imatge, caixes):
        """Com reflexos(). S'ha de cridar a cada fotograma."""
        self.i += 1
        trobats, queden = set(), []
        for a, b in parelles(caixes):
            dalt, baix = caixes[a], caixes[b]
            quan = self.i if es_reflex(imatge, dalt, baix) else max(
                (quan for d, r, quan in self.vistos if solapament(d, dalt) > 0.3 and solapament(r, baix) > 0.3), default=None)
            if quan is not None:
                trobats.add(b)
                queden.append((dalt, baix, quan))  # on és ara, però només es recorda des que es va veure bé
        # El que ara no s'ha trobat encara pot tornar al mateix lloc.
        self.vistos = queden + [v for v in self.vistos if not any(solapament(v[1], q[1]) > 0.3 for q in queden)]
        self.vistos = [v for v in self.vistos if self.i - v[2] < self.recorda]
        return trobats
