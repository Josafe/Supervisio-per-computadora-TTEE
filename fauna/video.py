"""El vídeo d'una càmera que es mou (RF-51): dona la imatge quan ja és quieta al lloc on se l'ha enviada.

El vídeo d'una càmera arriba tard, i cada una porta un retard diferent. Per no agafar la imatge d'on mirava abans, es mira el vídeo mateix:
des que se li ha dit que es mogui ha d'haver canviat, i després ha d'estar una estona sense canviar.
"""
import logging
import time
from threading import Condition, Event, Thread

import av
import numpy as np

from fauna.directe import ESPERA_MAXIMA, OPCIONS, valida

registre = logging.getLogger("fauna")

PETITA = 64, 36  # es comparen així: el soroll i una canya que es mou gairebé no hi compten
CANVIA, QUIETA = 3, 1.5  # diferència mitjana, de 0 a 255
SEGONS_QUIETA = 0.4
SEGONS_MAXIM = 5  # si no ha canviat, com quan es passa d'un tros de cel a un altre, ja hi deu ser


class Video:
    def __init__(self, font, segons_maxim=SEGONS_MAXIM):
        self.font, self.segons_maxim = valida(font), segons_maxim
        self.plega, self.hi_ha = Event(), Condition()
        self.ultima, self.petita, self.numero, self.error = None, None, 0, None
        self.abans, self.ordre = None, time.monotonic()
        self.fil = Thread(target=self._bucle, name="video_ptz", daemon=True)
        self.fil.start()

    def tanca(self, segons=15):
        self.plega.set()
        self.fil.join(timeout=segons)

    def mida(self, segons=15):
        """(ample, alt) de la primera imatge, o None si no n'arriba cap."""
        with self.hi_ha:
            self.hi_ha.wait_for(lambda: self.ultima is not None or self.plega.is_set(), timeout=segons)
            return self.ultima and (self.ultima.width, self.ultima.height)

    def es_moura(self, canviara=True):
        """Cal cridar-ho just abans de donar l'ordre de moure's. canviara: False si només es vol la imatge d'on ja és."""
        with self.hi_ha:
            self.abans, self.ordre = self.petita if canviara else None, time.monotonic()

    def imatge(self):
        """La imatge quan la càmera ja és quieta, o None si no arriba vídeo o no para de moure's."""
        ha_canviat, quieta_des_de, referencia, vist = self.abans is None, None, None, -1
        limit = self.ordre + self.segons_maxim
        while not self.plega.is_set():
            with self.hi_ha:
                self.hi_ha.wait_for(lambda: self.numero != vist or self.plega.is_set(), timeout=0.5)
                nova, quadre, petita, vist = self.numero != vist, self.ultima, self.petita, self.numero
            ara = time.monotonic()
            if nova and petita is not None:
                ha_canviat = ha_canviat or _canvi(petita, self.abans) > CANVIA
                if referencia is None or _canvi(petita, referencia) > QUIETA:
                    referencia, quieta_des_de = petita, ara
                if ara - quieta_des_de >= SEGONS_QUIETA and (ha_canviat or ara > limit):
                    return quadre.to_image()
            if ara > limit + self.segons_maxim:
                return None
        return None

    def _bucle(self):
        espera = 1
        while not self.plega.is_set():
            abans = self.numero
            try:
                self._rep()
            except Exception as error:  # el missatge pot dur l'adreça amb la contrasenya: només el tipus
                self.error = type(error).__name__
                registre.warning("el vídeo d'una càmera que es mou s'ha tallat: %s", self.error)
            with self.hi_ha:
                self.ultima = self.petita = None
            espera = 1 if self.numero > abans else min(2 * espera, ESPERA_MAXIMA)
            self.plega.wait(espera)

    def _rep(self):
        with av.open(self.font, options=OPCIONS, timeout=(10, 10)) as entrada:
            for quadre in entrada.decode(entrada.streams.video[0]):
                if self.plega.is_set():
                    return
                petita = quadre.reformat(*PETITA, "gray").to_ndarray().astype(np.int16)
                with self.hi_ha:
                    self.ultima, self.petita, self.numero, self.error = quadre, petita, self.numero + 1, None
                    self.hi_ha.notify_all()


def _canvi(a, b):
    return float(np.abs(a - b).mean())


class CameraAmbVideo:
    """Una fauna.ptz.Ptz que avisa el vídeo cada cop que es mou."""

    def __init__(self, ptz, video):
        self.ptz, self.video = ptz, video

    def mou(self, mirada):
        self.video.es_moura()
        self.ptz.mou(mirada)

    def espera(self, mirada, plega):
        return self.ptz.espera(mirada, plega)
