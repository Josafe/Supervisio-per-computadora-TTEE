"""Fa les anàlisis d'una en una, en un fil a part (RF-15).

Els models ocupen la targeta gràfica: només hi ha un Analitzador, i es carrega amb la
primera anàlisi, no en engegar.
"""
import logging
import shutil
from datetime import datetime
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Event, Lock, Thread
from time import monotonic

from fauna import animals, so
from fauna.basedades import EN_MARXA, FALLADA, PREPARANT, NoExisteix
from fauna.filtres import Filtres, escriu
from fauna.fotos import AUDIOS, ERRORS, VIDEOS, obre_foto
from fauna.passada import Illegible, info_video, mira_foto, mira_so, mira_video, prepara, so_de
from fauna.persones import tapa
from fauna.revisio import DUBTOSA

registre = logging.getLogger("fauna")

LLINDAR_FOTO = 0.05  # a la foto d'una càmera es guarda tot, per veure què passaria amb cada regla
DIES_VIDEO = 30  # després s'esborren els vídeos de les càmeres en directe; els retalls i els resultats es queden
COSTAT_FOTO = 1920  # més gran no es veuria millor a la pantalla


class Aturada(Exception):
    """L'han cancel·lada, o el programa es tanca."""


def cami_entrada(entrades, id_analisi, numero, nom):
    """On es desa un fitxer pujat. El nom que té és només un text: del disc en decidim nosaltres."""
    return Path(entrades) / str(id_analisi) / f"{numero:05d}{Path(nom).suffix.lower()}"


def nom_carpeta(id_analisi):
    return f"analisi_{id_analisi:06d}"


class Treballador:
    def __init__(self, bd, entrades, resultats, crea_analitzador):
        self.bd, self.entrades, self.resultats = bd, Path(entrades), Path(resultats)
        self.crea_analitzador, self.analitzador = crea_analitzador, None
        self.pany_models = Lock()
        self.plega, self.hi_ha_feina = Event(), Event()
        self.fil = None
        self.avisa = lambda analisi, files: None  # es crida amb el que ha trobat cada anàlisi acabada
        self.fotos = SimpleQueue()  # (càmera, número, camí de l'original)
        self.neteja = 0  # quan s'han buscat per últim cop vídeos vells
        self.fallades = {}  # {càmera en directe: per què ha fallat l'últim tros}

    def engega(self):
        esperen, tallades = self.bd.recupera()
        for id_analisi in tallades:
            _esborra(self.resultats / nom_carpeta(id_analisi))
        if self.entrades.is_dir():
            for carpeta in self.entrades.iterdir():
                if carpeta.name not in map(str, esperen):
                    _esborra(carpeta)  # originals sense tapar d'una sessió que es va tallar (RF-16)
        self.plega.clear()
        self.hi_ha_feina.set()
        self.fil = Thread(target=self._bucle, name="analisis", daemon=True)
        self.fil.start()

    def atura(self):
        self.plega.set()
        self.hi_ha_feina.set()
        if self.fil:
            self.fil.join(timeout=30)

    def desperta(self):
        self.hi_ha_feina.set()

    def oblida(self, id_analisi):
        """Esborra els fitxers pujats d'una anàlisi que ja no es farà."""
        _esborra(self.entrades / str(id_analisi))

    def elimina(self, ids):
        """Treu de les anàlisis els objectes que algú no vol, amb els seus retalls i el seu so."""
        for id_analisi, carpeta, retall in self.bd.elimina(ids):
            if retall and carpeta == nom_carpeta(id_analisi):  # les carpetes dels scripts són d'ells: no es toquen
                _treu_retall(self.resultats / carpeta, retall)

    def elimina_analisi(self, id_analisi):
        """Amb tot el que en va quedar: resultats, retalls i vídeos."""
        if self.bd.elimina_analisi(id_analisi) == nom_carpeta(id_analisi):
            _esborra(self.resultats / nom_carpeta(id_analisi))

    # --- la foto d'una càmera

    def cami_foto(self, id_camera, numero):
        """On es desa l'original que s'ha pujat, sense tapar."""
        return self.entrades / f"camera_{id_camera}" / str(numero)

    def carpeta_camera(self, id_camera):
        return self.resultats / "cameres" / str(id_camera)

    def mira_camera(self, id_camera, numero):
        self.fotos.put((id_camera, numero))
        self.desperta()

    def _mira_fotos(self):
        """Les fotos de les càmeres passen al davant: són ràpides i algú les espera a la pantalla."""
        while True:
            try:
                id_camera, numero = self.fotos.get_nowait()
            except Empty:
                return
            original, error = self.cami_foto(id_camera, numero), None
            try:
                self._mira_foto_camera(id_camera, numero, original)
            except ERRORS:
                error = "no es pot obrir la foto"
            except Exception as motiu:
                registre.exception("la foto de la càmera %s ha fallat", id_camera)
                error = str(motiu) or type(motiu).__name__
            original.unlink(missing_ok=True)  # abans de dir res: hi pot sortir gent sense tapar (RF-16)
            if error:
                self.bd.foto_fallada(id_camera, numero, error)

    def _mira_foto_camera(self, id_camera, numero, original):
        imatge, data, hora = obre_foto(original)
        detector = self.models().detector
        abans, detector.llindar = detector.llindar, LLINDAR_FOTO
        try:
            # Els dos tipus de mirada: així, a la pantalla, es pot canviar de l'un a l'altre i veure què passa.
            tots = animals.hi_es()
            objectes, gent = self.analitzador.mira(imatge, tots=tots)
        finally:
            detector.llindar = abans  # pot haver-hi una anàlisi a mig fer
        carpeta, nom = self.carpeta_camera(id_camera), f"{numero}.jpg"
        carpeta.mkdir(parents=True, exist_ok=True)
        tapada = tapa(imatge, gent)
        tapada.thumbnail((COSTAT_FOTO, COSTAT_FOTO))
        tapada.save(carpeta / nom, quality=88)
        original.unlink(missing_ok=True)
        mostra = {"mida": imatge.size, "mes": data and data.month, "hora": hora, "tots": tots, "objectes": objectes}
        bona = self.bd.desa_foto(id_camera, numero, nom, mostra)
        for vella in carpeta.iterdir():
            if bona != (vella.name == nom):
                vella.unlink(missing_ok=True)

    def models(self):
        """Es carreguen el primer cop que algú els demana, i triguen."""
        with self.pany_models:
            if self.analitzador is None:
                self.analitzador = self.crea_analitzador()
                if propis := self.bd.propis(acceptats=True):
                    self.analitzador.posa_propis(propis)
            return self.analitzador

    def canvien_els_propis(self):
        """Si els models encara no s'han carregat, ja els trobaran quan calgui."""
        with self.pany_models:
            if self.analitzador is not None:
                self.analitzador.posa_propis(self.bd.propis(acceptats=True))

    def _bucle(self):
        while True:
            self.hi_ha_feina.clear()  # abans de mirar res: si algú avisa mentrestant, l'avís no es perd
            if self.plega.is_set():
                return
            try:
                self._mira_fotos()
                id_analisi = self.bd.seguent()
                if id_analisi is not None:
                    self.fes(id_analisi)
                    continue
            except Exception:
                registre.exception("la cua d'anàlisis ha fallat; ho torno a provar d'aquí a un moment")
                self.plega.wait(5)
                continue
            self.hi_ha_feina.wait()

    def fes(self, id_analisi):
        """Analitza una anàlisi que ja està en marxa. Si no acaba bé, no en queda res."""
        carpeta = nom_carpeta(id_analisi)
        desti, error, feta = self.resultats / carpeta, None, False
        try:
            files, errors = self._analitza(id_analisi, desti)
        except Aturada:
            error = "el programa es va tancar abans d'acabar"  # si l'han cancel·lada, ja ho diu l'estat
        except Illegible as motiu:
            error = str(motiu)
        except Exception as motiu:
            error = self._ha_fallat(id_analisi, motiu)
        # Fora dels except: mentre dura l'error, el vídeo continua obert i Windows no el deixa esborrar.
        # I abans de dir que està feta: llavors els originals ja no hi han de ser (RF-16).
        self.oblida(id_analisi)
        if error is None:
            try:
                repetides = self.bd.acaba(id_analisi, files, errors, self.analitzador.models, carpeta)
                feta = repetides is not None
                for retall in (f["retall"] for f in repetides or () if f["retall"]):
                    _treu_retall(desti, retall)
            except Exception as motiu:
                error = self._ha_fallat(id_analisi, motiu)
        if not feta:
            _esborra(desti)
        if error is not None:
            self.bd.canvia(id_analisi, (EN_MARXA,), FALLADA, error)
        if feta:
            self.avisa(self.bd.analisi(id_analisi), [f for f in files if f not in repetides])
        self._endreca_directe(id_analisi, desti, error)

    def apunta(self, id_camera, quan, filtres, models, fes):
        """Desa el que ha trobat una càmera que es mou (RF-51), com una anàlisi en directe que ja està feta. Retorna les files noves.

        fes(nom, carpeta): desa els retalls i retorna les files. Si tot és la repetició d'un cas d'abans, no en queda res (RF-26).
        """
        camera, nom = self.bd.camera(id_camera), f"{quan:%H.%M.%S}.jpg"
        id_analisi = self.bd.crea(f"{camera['nom']}, {quan:%H:%M}", camera["nom"], filtres, quan.date(), camera=id_camera, directe=True)
        desti = self.resultats / nom_carpeta(id_analisi)
        try:
            _esborra(desti)
            prepara(desti)
            files = fes(nom, desti)
            self.bd.fitxer_rebut(id_analisi, self.bd.afegeix_fitxer(id_analisi, nom))
            self.bd.canvia(id_analisi, (PREPARANT,), EN_MARXA)
            repetides = self.bd.acaba(id_analisi, files, {}, models, desti.name)
        except Exception:
            self.bd.esborra_analisi(id_analisi)
            _esborra(desti)
            raise
        noves = [] if repetides is None else [f for f in files if f not in repetides]  # None: algú l'ha cancel·lada
        for fila in repetides or ():
            if fila["retall"]:
                _treu_retall(desti, fila["retall"])
        if noves:
            self.avisa(self.bd.analisi(id_analisi), noves)
        else:
            self.bd.esborra_analisi(id_analisi)
            _esborra(desti)
        return noves

    def _endreca_directe(self, id_analisi, desti, error):
        """Una càmera en directe fa un tros rere l'altre: només en queda el que ensenya alguna cosa (RF-25)."""
        try:
            analisi = self.bd.analisi(id_analisi)
        except NoExisteix:  # l'han cancel·lada i eliminada mentre es feia
            return
        if not analisi["directe"]:
            return
        self.fallades.pop(analisi["camera"], None)
        if error is not None:
            self.fallades[analisi["camera"]] = error
        if not analisi["objectes"]:
            self.bd.esborra_analisi(id_analisi)
            _esborra(desti)
        elif not analisi["avisos"] + analisi["cua"]:
            _treu_video(desti)
        if not self.neteja or monotonic() - self.neteja > 3600:
            self.neteja = monotonic()
            for carpeta in self.bd.directes_antigues(DIES_VIDEO):
                _treu_video(self.resultats / carpeta)

    @staticmethod
    def _ha_fallat(id_analisi, error):
        registre.error("l'anàlisi %s ha fallat", id_analisi, exc_info=error)
        return str(error) or type(error).__name__

    def _analitza(self, id_analisi, desti):
        """Retorna (files, {número de fitxer: per què no s'ha pogut obrir})."""
        analisi = self.bd.analisi(id_analisi)
        filtres = Filtres.de_dades(analisi["filtres"])
        hora = datetime.fromisoformat(analisi["creada"]).hour if analisi["directe"] else None
        fitxers = [(f["numero"], f["nom"], cami_entrada(self.entrades, id_analisi, f["numero"], f["nom"]))
                   for f in analisi["fitxers"]]
        errors, passos, amb_so = {}, {}, set()
        for numero, _, cami in fitxers:  # una foto és un pas; un vídeo, un per fotograma; el so, un per lot
            try:
                passos[numero] = max(1, info_video(cami).total_frames or 1) if cami.suffix in VIDEOS else cami.suffix not in AUDIOS
                if cami.suffix in AUDIOS | VIDEOS and self._s_escolta(cami, filtres, analisi["mes"], hora):
                    passos[numero] += so.quants_lots(cami)
                    amb_so.add(numero)
            except Illegible as error:
                errors[numero] = str(error)
            except so.SenseSo as error:
                if cami.suffix in AUDIOS:  # un vídeo mut es mira igualment
                    errors[numero] = str(error)
        avanca = self._comptador(id_analisi, sum(passos.values()))

        self.models().detector.llindar = filtres.llindar()
        _esborra(desti)  # d'un intent anterior que es va tallar de cop
        prepara(desti)
        escriu(desti / "filtres.json", filtres)
        files = []
        for numero, nom, cami in fitxers:
            if numero in errors:
                continue
            try:
                prefix, escolta, vistes = f"{numero:05d}_", None, set()
                if numero in amb_so:
                    escolta = self._escolta(cami, avanca)
                if cami.suffix in VIDEOS:
                    vistos = mira_video(cami, nom, prefix, self.analitzador, filtres, desti, analisi["mes"],
                                        avanca=avanca, escolta=escolta, hora=hora)[0]
                    vistes = {f["proposada"] for f in vistos if f["resultat"] != DUBTOSA}
                    files += vistos
                if escolta:
                    files += mira_so(cami, nom, prefix, self.analitzador, escolta, filtres, desti, analisi["mes"], vistes)
                elif cami.suffix not in AUDIOS | VIDEOS:
                    files += mira_foto(cami, nom, numero, self.analitzador, filtres, desti, analisi["mes"])[0]
                    avanca()
            except Illegible as error:
                errors[numero] = str(error)
        if len(errors) == len(fitxers):
            raise Illegible("no s'ha pogut obrir cap fitxer")
        return files, errors

    @staticmethod
    def _s_escolta(cami, filtres, mes, hora):
        if cami.suffix in AUDIOS and not so.hi_es():
            raise Illegible("falta el model per escoltar: el README diu com baixar-lo")
        return so.hi_es() and filtres.escolta(mes, hora)

    def _escolta(self, cami, avanca):
        try:
            return self.analitzador.escolta(cami, avanca)
        except so.SenseSo as error:
            if cami.suffix in AUDIOS:
                raise Illegible(str(error)) from error
            return None  # el vídeo es pot mirar igualment

    def _comptador(self, id_analisi, total):
        """Una funció per cridar a cada pas. Com a molt cada mig segon ho apunta i mira si s'ha d'aturar."""
        fet, ultim = 0, monotonic()

        def avanca():
            nonlocal fet, ultim
            fet += 1
            if self.plega.is_set():
                raise Aturada
            self._mira_fotos()
            if monotonic() - ultim >= 0.5:
                ultim = monotonic()
                if not self.bd.progres(id_analisi, min(fet, total), total):
                    raise Aturada

        self.bd.progres(id_analisi, 0, total)
        return avanca


def _treu_video(carpeta):
    for video in carpeta.glob("*_video.mp4"):
        try:
            video.unlink()
        except OSError:  # algú l'està mirant: ja s'esborrarà un altre dia
            registre.warning("no s'ha pogut esborrar %s", video)


def _esborra(carpeta):
    shutil.rmtree(carpeta, ignore_errors=True)
    if carpeta.exists():
        registre.warning("no s'ha pogut esborrar %s", carpeta)


def _treu_retall(carpeta, retall):
    """El retall d'un objecte i, si en té, el seu so. Si algú el té obert, Windows no deixa: l'objecte ja no hi és igualment."""
    for nom in (retall, so_de(retall)):
        try:
            (carpeta / nom).unlink(missing_ok=True)
        except OSError:
            registre.warning("no s'ha pogut esborrar %s", nom)
