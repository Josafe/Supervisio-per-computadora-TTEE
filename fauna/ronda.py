"""Una càmera connectada que recorre el paisatge (RF-51): la seva configuració, moure-la a mà per preparar-la, i la ronda mateixa.

La configuració és un diccionari amb els camps de fauna.api.Moviment. Els graus dels topalls, el zoom i l'amplada que es veu surten de la fitxa de la càmera.
"""
import math
import time
from datetime import datetime
from urllib.parse import urlsplit

from fauna.directe import CONNECTADA, TALLADA, Receptor, _ara
from fauna.guaita import ESPERA, Patrulla
from fauna.ptz import Abast, NoEsMou, Ptz
from fauna.recorregut import Optica, Recorregut, per_franges
from fauna.video import Video
from fauna.vigila import TALLADA as SENSE_CONNEXIO

SENSE_VIDEO = "no arriba vídeo de la càmera"
NO_HI_ARRIBA = "la càmera no arriba on se li demana: comprova els graus dels topalls"
SEGUIDES = 3  # quantes vegades seguides ha de fallar una cosa abans de dir-la


def optica(moviment, mida=(1920, 1080)):
    """L'amplada del sensor es calcula amb els graus que es veuen sense zoom, que és el que diuen les fitxes."""
    curta, llarga = moviment["focal"]
    return Optica(curta, llarga, 2 * curta * math.tan(math.radians(moviment["camp"] / 2)), *mida)


def recorregut(moviment, mida=(1920, 1080)):
    quina = optica(moviment, mida)
    return Recorregut(quina, per_franges(quina, *(moviment[k] for k in ("alcada", "lluny", "a_prop", "des", "fins"))), vetades=moviment["vetades"])


def ptz(moviment, mida=(1920, 1080)):
    return Ptz(moviment["adreca"], moviment["usuari"], moviment["clau"], optica(moviment, mida), Abast(tuple(moviment["pan"]), tuple(moviment["tilt"])))


def valida(moviment):
    """Un ValueError que diu què hi falla. Els marges de cada número ja els mira l'API."""
    parts = urlsplit(moviment["adreca"])
    if "@" in parts.netloc:
        raise ValueError("escriu l'usuari i la contrasenya a les seves caselles, no a l'adreça")
    ptz(moviment)
    for nom in ("pan", "tilt"):
        if moviment[nom][0] == moviment[nom][1]:
            raise ValueError("els dos topalls no poden ser el mateix")
    if moviment["focal"][0] >= moviment["focal"][1]:
        raise ValueError("el zoom ha d'anar del número més petit al més gran")
    if moviment["a_prop"] >= moviment["lluny"]:
        raise ValueError("el més lluny ha de ser més que el més a prop")
    if not 0 < moviment["fins"] - moviment["des"] <= 360:
        raise ValueError("on acaba ha de quedar a la dreta d'on comença")
    esquerra, dreta = sorted(moviment["pan"])
    if dreta - esquerra < 360 and not esquerra <= moviment["des"] < moviment["fins"] <= dreta:
        raise ValueError("la càmera no gira fins on comença o acaba el recorregut")
    recorregut(moviment)


def mou_a_ma(font, moviment, on, plega):
    """(imatge, on mira de veritat, tros que es veu) després d'enviar-la a on, o sense moure-la si on és None. La imatge no es desa."""
    video = Video(font)
    try:
        if (mida := video.mida()) is None:
            raise NoEsMou(SENSE_VIDEO)
        camera = ptz(moviment, mida).connecta()
        if on is None:
            video.es_moura(canviara=False)
        else:
            # Els topalls: si se li demana més, hi va fins on pot.
            on = camera.abast.cap_a_graus(*camera.abast.cap_a_la_camera(on, camera.optica), camera.optica)
            video.es_moura()
            camera.mou(on)
            camera.espera(on, plega)
        imatge, mirada = video.imatge(), camera.on_es()[0]
        if imatge is None:
            raise NoEsMou(SENSE_VIDEO)
        ample, alt = camera.optica.vist(mirada)
        return imatge, mirada, (mirada.pan - ample, mirada.tilt - alt, mirada.pan + ample, mirada.tilt + alt)
    finally:
        video.tanca(0)


class Ronda(Receptor):
    """En lloc de gravar trossos com una càmera quieta, la fa anar pel paisatge i en mira les imatges."""

    def __init__(self, directe, camera, font, moviment):
        self.moviment, self.video, self.ptz, self.recorregut = moviment, None, None, None
        self.falles, self.inici_volta = {}, None
        super().__init__(directe, camera, font)

    def _bucle(self):
        self.video = Video(self.font)
        try:
            while not self.plega.is_set():
                try:
                    self._ronda()
                except Exception as error:
                    self._falla(str(error) if isinstance(error, NoEsMou) else f"ha fallat ({type(error).__name__})")
                    self.plega.wait(ESPERA)
        finally:
            self.video.tanca()

    def _ronda(self):
        if (mida := self.video.mida()) is None:
            if self.plega.is_set():
                return
            raise NoEsMou(SENSE_VIDEO)
        self.ptz, self.recorregut = ptz(self.moviment, mida).connecta(), recorregut(self.moviment, mida)
        self.estat |= {"estat": CONNECTADA, "error": None, "des_de": _ara(),
                       "ronda": {"lloc": 0, "llocs": len(self.recorregut.mirades), "voltes": 0, "volta": None, "imatges": 0}}
        # Els models es carreguen aquí, i el primer cop triguen.
        patrulla = Patrulla(self.directe.treballador, self.camera, self, self._imatge, self.recorregut)
        patrulla.falla = self._falla
        self.inici_volta = time.monotonic()
        patrulla.engega(self.plega)

    # --- el que en demana fauna.recorregut.recorre()

    def mou(self, mirada):
        ronda, ara = self.estat["ronda"], time.monotonic()
        if self.recorregut.voltes != ronda["voltes"]:
            ronda = {**ronda, "voltes": self.recorregut.voltes, "volta": round(ara - self.inici_volta)}
            self.inici_volta = ara
        self.estat["ronda"] = {**ronda, "lloc": self.recorregut.numero or len(self.recorregut.mirades)}
        self.video.es_moura()
        self.ptz.mou(mirada)

    def espera(self, mirada, plega):
        hi_es = self.ptz.espera(mirada, plega)
        self._compta(NO_HI_ARRIBA, hi_es)
        return hi_es

    def _imatge(self):
        imatge = self.video.imatge()
        self._compta(SENSE_VIDEO, imatge is not None)
        if imatge is not None and not self.plega.is_set():
            self.estat |= {"estat": CONNECTADA, "error": None, "ultim": _ara(), "ronda": {**self.estat["ronda"], "imatges": self.estat["ronda"]["imatges"] + 1}}
            self._apunta(self.connexio, None)
            if self.vol_foto or self.directe.bd.camera(self.camera)["foto"]["estat"] == "cap":
                self._fes_foto(imatge, datetime.now().astimezone())
        return imatge

    def _compta(self, que, be):
        self.falles[que] = 0 if be else self.falles.get(que, 0) + 1
        if self.falles[que] >= SEGUIDES:
            self._falla(que)

    def _falla(self, text):
        if not self.plega.is_set():
            self.estat |= {"estat": TALLADA, "error": text}
            self._apunta(self.connexio, SENSE_CONNEXIO)

