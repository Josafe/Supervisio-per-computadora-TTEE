"""Nota quan una càmera ha deixat de veure-hi (RF-28): si no, una càmera cega sembla un dia sense ocells.

De cada tros se'n mira la primera imatge i es compara amb la foto del lloc i amb el que s'hi veia a la mateixa hora.
Només es diu que hi ha un problema quan dura: un ramat al davant o un núvol no ho són. De nit no es jutja res.
De les imatges se'n guarden, en memòria, punts i mides: no es poden tornar a veure.
Els llindars surten de mesures amb fotos canviades expressament (docs/resultats.md, 25).
"""
import math
from collections import deque
from dataclasses import dataclass, field
from datetime import timezone
from statistics import median

import cv2
import numpy as np

TALLADA, MOGUDA, CANVIADA, BORROSA, TAPADA = "tallada", "moguda", "canviada", "borrosa", "tapada"
# problema: (minuts abans d'avisar, títol, què s'hi pot fer)
PROBLEMES = {
    TALLADA: (10, "sense connexió", "No arriba vídeo. Mira si té corrent i xarxa: es torna a provar sol."),
    MOGUDA: (10, "s'ha mogut", "La imatge no encaixa amb la foto del lloc. Posa-la com estava, o renova la foto i repassa les zones."),
    CANVIADA: (30, "no es reconeix el lloc", "La imatge ha canviat del tot. Mira cap on apunta. Si està bé, renova la foto del lloc."),
    BORROSA: (30, "s'hi veu borrós", "Mira si l'objectiu està brut, entelat o desenfocat."),
    TAPADA: (30, "no s'hi veu res", "Pot ser boira espessa, o que l'objectiu estigui tapat."),
}
BUIT_MAXIM = 5 * 60  # segons que compten com a molt entre dues mirades: ni la nit ni l'ordinador adormit fan durar res

COSTAT = 640  # píxels del costat llarg amb què es compara
CONTRAST_MINIM = 4
NITIDESA_MINIMA = 0.3  # part de la nitidesa habitual
PUNTS_MINIMS = 15  # punts que han de coincidir per dir que és el mateix lloc
MOVIMENT_MAXIM = 0.03  # part de l'amplada
SOL_MINIM = 5  # graus sobre l'horitzó
LATITUD, LONGITUD = 40.7, 0.7  # el delta de l'Ebre


def sol(quan):
    """Graus del sol sobre l'horitzó, amb un parell de graus de marge. Negatiu: és de nit."""
    utc = quan.astimezone(timezone.utc)
    declinacio = math.radians(-23.44 * math.cos(2 * math.pi * (utc.timetuple().tm_yday + 10) / 365))
    hora = math.radians(15 * (utc.hour + utc.minute / 60 - 12) + LONGITUD)
    latitud = math.radians(LATITUD)
    return math.degrees(math.asin(math.sin(latitud) * math.sin(declinacio)
                                  + math.cos(latitud) * math.cos(declinacio) * math.cos(hora)))


@dataclass
class Vista:
    """El que es recorda d'una imatge."""
    contrast: float
    nitidesa: float
    punts: np.ndarray
    descriptors: np.ndarray
    costat: int


def vista(imatge):
    """imatge: com la llegeix OpenCV."""
    alt, ample = imatge.shape[:2]
    escala = COSTAT / max(alt, ample)
    gris = cv2.cvtColor(cv2.resize(imatge, (max(1, round(ample * escala)), max(1, round(alt * escala))),
                                   interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    fi = cv2.Laplacian(cv2.GaussianBlur(gris.astype(np.float32), (0, 0), 1), cv2.CV_32F).std()
    contrast = float(gris.std())
    punts, descriptors = cv2.SIFT_create(800, contrastThreshold=0.02).detectAndCompute(
        cv2.createCLAHE(3, (8, 8)).apply(gris), None)
    return Vista(contrast, float(fi) / (contrast + 2), np.float32([p.pt for p in punts]).reshape(-1, 2), descriptors,
                 max(gris.shape))


def moviment(abans, ara):
    """Quant s'ha mogut la imatge, en part de l'amplada, o None si no es reconeix que sigui el mateix lloc."""
    if min(len(abans.punts), len(ara.punts)) < PUNTS_MINIMS:
        return None
    parelles = [p[0] for p in cv2.BFMatcher().knnMatch(abans.descriptors, ara.descriptors, k=2)
                if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
    if len(parelles) < PUNTS_MINIMS:
        return None
    matriu, bones = cv2.estimateAffinePartial2D(abans.punts[[p.queryIdx for p in parelles]],
                                                ara.punts[[p.trainIdx for p in parelles]], ransacReprojThreshold=4)
    if matriu is None or bones.sum() < PUNTS_MINIMS or not 0.5 < np.hypot(*matriu[:, 0]) < 2:
        return None
    c = abans.costat
    cantons = np.float32([[0, 0], [c, 0], [0, c], [c, c]])
    return float(np.linalg.norm(cv2.transform(cantons[None], matriu)[0] - cantons, axis=1).max()) / c


@dataclass
class Ull:
    """El que es recorda d'una càmera per saber si encara hi veu."""
    foto: Vista | None = None
    versio: str | None = None  # de quina foto del lloc
    hores: dict = field(default_factory=dict)  # hora: l'última vista bona d'aquella hora. La llum canvia amb el dia
    encerts: deque = field(default_factory=lambda: deque(maxlen=10))  # si s'han reconegut les últimes

    def canvia_foto(self, versio, imatge):
        self.foto, self.versio = None if imatge is None else vista(imatge), versio
        self.hores.clear()
        self.encerts.clear()

    def mira(self, imatge, quan):
        """(se sap?, problema o None)."""
        if sol(quan) < SOL_MINIM:
            return False, None
        ara, conegudes = vista(imatge), [v for v in (self.foto, *self.hores.values()) if v]
        if ara.contrast < CONTRAST_MINIM:
            return True, TAPADA
        if conegudes and ara.nitidesa < NITIDESA_MINIMA * median(v.nitidesa for v in conegudes):
            return True, BORROSA
        # Primer la foto, que és on hi ha dibuixades les zones; després, les hores més semblants.
        a_prop = sorted(self.hores, key=lambda h: min((h - quan.hour) % 24, (quan.hour - h) % 24))
        for coneguda in (self.foto, *(self.hores[h] for h in a_prop)):
            mogut = coneguda and moviment(coneguda, ara)
            if mogut is not None:
                if mogut > MOVIMENT_MAXIM:
                    return True, MOGUDA
                self.hores[quan.hour] = ara
                self.encerts.append(True)
                return True, None
        # No s'assembla a res. Només vol dir alguna cosa si aquí, a aquesta hora, sempre es reconeix: on tot és aigua no.
        if sum(self.encerts) >= 9 and any(h in self.hores for h in (quan.hour, (quan.hour - 1) % 24, (quan.hour + 1) % 24)):
            return True, CANVIADA
        self.hores[quan.hour] = ara
        self.encerts.append(False)
        return False, None


@dataclass
class Compte:
    """Quant fa que dura un problema. bones: quantes vegades bé, seguides, per donar-lo per acabat un cop s'ha avisat."""
    bones: int = 1
    problema: str | None = None
    des_de: object = None
    avisat: bool = False
    durada: float = 0
    ultim: float = 0
    seguides: int = 0

    def apunta(self, problema, segons, quan):
        """segons: un rellotge que no va enrere. Retorna si s'ha d'avisar: ara n'hi ha un, o s'acaba d'arreglar."""
        if problema is None:
            self.seguides += 1
            if self.avisat and self.seguides < self.bones:
                return False
            avisat, self.problema, self.avisat = self.avisat, None, False
            return avisat
        if self.problema is None:
            self.des_de, self.durada = quan, 0
        else:
            self.durada += min(segons - self.ultim, BUIT_MAXIM)
        self.problema, self.ultim, self.seguides = problema, segons, 0
        if self.avisat or self.durada < 60 * PROBLEMES[problema][0]:
            return False
        self.avisat = True
        return True


def moment(des_de, ara):
    return f"les {des_de:%H:%M}" if des_de.date() == ara.date() else f"el {des_de.day}/{des_de.month} a les {des_de:%H:%M}"


def avis(compte, ara):
    """(títol, text) del que s'ha d'avisar."""
    des_de = moment(compte.des_de, ara)
    if compte.problema is None:
        return "torna a anar bé", f"No hi anava des de {des_de}."
    _, titol, text = PROBLEMES[compte.problema]
    return titol, f"Des de {des_de}. {text}"
