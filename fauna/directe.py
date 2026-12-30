"""Escolta les càmeres connectades i en va passant trossos a la cua d'anàlisis (RF-25).

De cada càmera se'n llegeix el vídeo tota l'estona, per saber si continua viva, però només se'n desa un tros quan
l'anterior ja està analitzat: mirar un vídeo és més lent que gravar-lo. Quina part es mira surt a la pantalla.
El tros és una còpia del que envia la càmera, amb el seu so, i s'esborra quan s'ha analitzat, com qualsevol fitxer
pujat (RF-16).
"""
import logging
import shutil
import tempfile
import time
from datetime import datetime
from pathlib import Path
from threading import Event, Lock, Thread
from urllib.parse import urlsplit

import av
import cv2

from fauna import vigila
from fauna.cua import cami_entrada
from fauna.filtres import Filtres

registre = logging.getLogger("fauna")

ESQUEMES = ("rtsp", "rtsps", "http", "https")
SEGONS_TROS = 20
SEGONS_BE = 30  # vídeo seguit que ha d'arribar per dir que la connexió torna a anar bé
ESPERA_MAXIMA = 60  # segons entre dos intents de connexió
OPCIONS = {"rtsp_transport": "tcp",
           # Una adreça no ha de poder fer llegir fitxers d'aquest ordinador.
           "protocol_whitelist": "rtsp,rtsps,rtp,srtp,udp,tcp,tls,http,https,crypto"}
CONNECTANT, CONNECTADA, TALLADA = "connectant", "connectada", "tallada"


class Tallada(Exception):
    """La càmera no contesta o ha deixat d'enviar."""


def valida(font):
    """L'adreça neta, o un ValueError que diu què hi falla."""
    font = font.strip()
    if not font.isprintable() or " " in font or len(font) > 500:
        raise ValueError("aquesta adreça no és vàlida")
    try:
        parts = urlsplit(font)
        nom, _ = parts.hostname, parts.port
    except ValueError:
        raise ValueError("aquesta adreça no és vàlida") from None
    if parts.scheme.lower() not in ESQUEMES or not nom:
        raise ValueError("l'adreça ha de començar per rtsp:// o http:// i dir el nom o el número de la càmera")
    if (parts.username or "").strip("*") == "" and parts.username:
        raise ValueError("escriu l'adreça sencera, amb l'usuari i la contrasenya")
    return font


class Directe:
    """Un fil per càmera connectada."""

    def __init__(self, bd, treballador):
        self.bd, self.treballador = bd, treballador
        self.pany, self.receptors = Lock(), {}
        self.engegat = False
        self.avisa = lambda camera, nom, titol, text: None  # es crida quan una càmera deixa de veure-hi, i quan torna

    def engega(self):
        self.engegat = True
        self.sincronitza()

    def atura(self):
        self.engegat = False
        self.sincronitza()

    def sincronitza(self):
        """Obre les càmeres que toquen i tanca les altres. Cal cridar-ho quan una càmera canvia."""
        from fauna.ronda import Ronda  # aquí, perquè ella també necessita aquest fitxer
        with self.pany:
            volen = self.bd.connectades() if self.engegat else {}
            sobren = [r for r in self.receptors.values() if volen.get(r.camera) != (r.font, r.moviment)]
            for receptor in sobren:
                receptor.plega.set()  # plega sol, d'aquí a uns segons: qui canvia la càmera no s'ha d'esperar
                del self.receptors[receptor.camera]
            for camera, (font, moviment) in volen.items():
                if camera not in self.receptors:
                    self.receptors[camera] = Ronda(self, camera, font, moviment) if moviment else Receptor(self, camera, font)
        if not self.engegat:
            for receptor in sobren:
                receptor.fil.join(timeout=15)

    def demana_foto(self, camera):
        """Que la foto del lloc sigui la del tros següent. Retorna False si la càmera no està en directe."""
        receptor = self.receptors.get(camera)
        if receptor:
            receptor.vol_foto = True
        return receptor is not None

    def estat(self, camera):
        """Com va la connexió d'una càmera, o None si no està en directe."""
        receptor = self.receptors.get(camera)
        if receptor is None:
            return None
        return {**receptor.estat, "error": receptor.estat["error"] or self.treballador.fallades.get(camera),
                "problema": receptor.problema()}


class Receptor:
    moviment = None  # la configuració d'una que recorre el paisatge: fauna.ronda.Ronda

    def __init__(self, directe, camera, font):
        self.directe, self.camera, self.font = directe, camera, font
        self.plega, self.vol_foto = Event(), False
        self.ull, self.connexio, self.imatge = vigila.Ull(), vigila.Compte(), vigila.Compte(bones=3)
        # segons: quant vídeo ha arribat. mirats: quant se n'ha passat a analitzar. ronda: per on va una que recorre el paisatge.
        self.estat = {"estat": CONNECTANT, "error": None, "des_de": None, "ultim": None, "segons": 0, "mirats": 0, "ronda": None}
        self.fil = Thread(target=self._bucle, name=f"camera_{camera}", daemon=True)
        self.fil.start()

    def _bucle(self):
        espera = 1
        while not self.plega.is_set():
            abans = self.estat["segons"]
            try:
                self._rep()
            except Tallada as error:
                self.estat |= {"estat": TALLADA, "error": str(error)}
            except Exception as error:  # el missatge de l'error pot dur l'adreça amb la contrasenya: només el tipus
                registre.error("la càmera %s ha fallat: %s", self.camera, type(error).__name__)
                self.estat |= {"estat": TALLADA, "error": "ha fallat en rebre el vídeo"}
            if not self.plega.is_set():
                self._apunta(self.connexio, vigila.TALLADA)
            espera = 1 if self.estat["segons"] > abans else min(2 * espera, ESPERA_MAXIMA)
            self.plega.wait(espera)

    def problema(self):
        """El que li passa a la imatge, si ja fa prou estona que dura. Que està tallada ja ho diu l'estat."""
        if not self.imatge.avisat:
            return None
        _, titol, text = vigila.PROBLEMES[self.imatge.problema]
        return {"titol": titol, "text": text, "des_de": self.imatge.des_de.isoformat(timespec="seconds")}

    def _apunta(self, compte, problema):
        ara = datetime.now().astimezone()
        if compte.apunta(problema, time.monotonic(), ara):
            self.directe.avisa(self.camera, self.directe.bd.camera(self.camera)["nom"], *vigila.avis(compte, ara))

    def _mira(self, camera, imatge, ara):
        """Si la càmera encara hi veu. imatge: la primera del tros."""
        versio = camera["foto"]["versio"]
        if versio != self.ull.versio:
            cami = self.directe.treballador.carpeta_camera(self.camera) / versio
            self.ull.canvia_foto(versio, cv2.imread(str(cami)))
        se_sap, problema = self.ull.mira(imatge.to_ndarray(format="bgr24"), ara)
        if se_sap:
            self._apunta(self.imatge, problema)

    def _rep(self):
        """Llegeix el que envia la càmera fins que es talla o algú diu de plegar."""
        entrades = self.directe.treballador.entrades
        entrades.mkdir(parents=True, exist_ok=True)
        carpeta = Path(tempfile.mkdtemp(prefix="directe_", dir=entrades))
        try:
            with av.open(self.font, options=OPCIONS, timeout=(10, 10)) as entrada:
                if not entrada.streams.video:
                    raise Tallada("aquesta adreça no envia vídeo")
                fluxos = [entrada.streams.video[0], *entrada.streams.audio[:1]]
                self._talla(entrada, fluxos, carpeta / "tros.mov")
        except (av.error.HTTPUnauthorizedError, av.error.HTTPForbiddenError, av.error.PermissionError):
            raise Tallada("la càmera no accepta l'usuari o la contrasenya") from None
        except av.error.FFmpegError:
            raise Tallada("s'ha tallat la connexió" if self.estat["estat"] == CONNECTADA else "la càmera no contesta") from None
        finally:
            shutil.rmtree(carpeta, ignore_errors=True)
        if not self.plega.is_set():
            raise Tallada("la càmera ha deixat d'enviar")

    def _talla(self, entrada, fluxos, cami):
        tros, ultim, rebuts = None, None, self.estat["segons"]
        try:
            for paquet in entrada.demux(fluxos):
                if self.plega.is_set():
                    return
                if paquet.dts is None:
                    continue
                es_video, moment = paquet.stream is fluxos[0], float(paquet.dts * paquet.time_base)
                if es_video:
                    if self.estat["estat"] != CONNECTADA:
                        self.estat |= {"estat": CONNECTADA, "error": None, "des_de": _ara()}
                    if ultim is not None and 0 < moment - ultim < 5:  # si no, el rellotge de la càmera ha fet un salt
                        self.estat["segons"] += moment - ultim
                        if self.connexio.problema and self.estat["segons"] - rebuts > SEGONS_BE:
                            self._apunta(self.connexio, None)
                    salta, ultim = ultim is not None and not -1 < moment - ultim < 5, moment
                    if tros and (salta or moment - tros.inici >= SEGONS_TROS):
                        tros.tanca()
                        self._encua(cami, tros.durada)
                        tros = None
                    # Un vídeo només es pot començar a mirar des d'un fotograma sencer.
                    if tros is None and paquet.is_keyframe and not self.directe.bd.en_directe_pendent(self.camera):
                        tros = Tros(cami, fluxos, moment)
                if tros:
                    tros.afegeix(paquet, moment)
        finally:
            if tros:
                tros.tanca()

    def _encua(self, cami, durada):
        """Passa el tros a la cua, com si algú l'hagués pujat."""
        bd, treballador, ara = self.directe.bd, self.directe.treballador, datetime.now().astimezone()
        camera = bd.camera(self.camera)
        if imatge := _primera(cami):
            if self.vol_foto or camera["foto"]["estat"] == "cap":
                self._fes_foto(imatge.to_image(), ara)
            try:
                self._mira(camera, imatge, ara)
            except Exception:  # no saber si hi veu no ha d'aturar el que sí que veu
                registre.exception("no s'ha pogut mirar com veu la càmera %s", self.camera)
        nom = f"{ara:%H.%M.%S}.mov"
        id_analisi = bd.crea(f"{camera['nom']}, {ara:%H:%M}", camera["nom"], Filtres.de_dades(camera["filtres"]),
                             ara.date(), camera=self.camera, directe=True)
        try:
            numero = bd.afegeix_fitxer(id_analisi, nom)
            desti = cami_entrada(treballador.entrades, id_analisi, numero, nom)
            desti.parent.mkdir(parents=True, exist_ok=True)
            cami.replace(desti)
            bd.fitxer_rebut(id_analisi, numero)
            bd.encua(id_analisi)
        except Exception:  # si quedés a mig fer, la càmera esperaria per sempre que s'acabés
            bd.esborra_analisi(id_analisi)
            treballador.oblida(id_analisi)
            raise
        treballador.desperta()
        self.estat["ultim"] = _ara()
        self.estat["mirats"] += durada

    def _fes_foto(self, imatge, ara):
        """La primera imatge fa de foto del lloc, per poder dibuixar-hi zones. Es tapa com qualsevol altra."""
        self.vol_foto = False
        numero = self.directe.bd.espera_foto(self.camera)
        desti = Path(self.directe.treballador.cami_foto(self.camera, numero))
        desti.parent.mkdir(parents=True, exist_ok=True)
        dades = imatge.getexif()
        dades[0x0132] = f"{ara:%Y:%m:%d %H:%M:%S}"  # per provar-hi els mesos i l'horari
        imatge.save(desti, "JPEG", quality=92, exif=dades)
        self.directe.treballador.mira_camera(self.camera, numero)


class Tros:
    """Un fitxer amb els paquets tal com arriben: no es torna a codificar res."""

    def __init__(self, cami, fluxos, inici):
        self.inici, self.durada = inici, 0
        self.sortida, self.fluxos = av.open(str(cami), "w", format="mov"), {}  # hi cap el so G.711 de moltes càmeres
        for flux in fluxos:
            try:
                self.fluxos[flux.index] = self.sortida.add_stream_from_template(flux)
            except ValueError:
                if flux.type == "video":
                    raise Tallada("aquesta càmera envia un format de vídeo que no es pot desar: posa-la en H.264") from None

    def afegeix(self, paquet, moment):
        flux = self.fluxos.get(paquet.stream.index)
        if flux is None or moment < self.inici:
            return  # un so que no es pot desar, o d'abans de la primera imatge
        desplaca = round(self.inici / paquet.time_base)
        paquet.dts -= desplaca
        if paquet.pts is not None:
            paquet.pts -= desplaca
        self.durada = max(self.durada, moment - self.inici)
        paquet.stream = flux
        self.sortida.mux(paquet)

    def tanca(self):
        self.sortida.close()


def _primera(cami):
    """El primer fotograma d'un tros, o None si no es pot llegir: ja es provarà amb el següent."""
    try:
        with av.open(str(cami)) as video:
            return next(video.decode(video=0), None)
    except av.error.FFmpegError:
        return None


def _ara():
    return datetime.now().astimezone().isoformat(timespec="seconds")
