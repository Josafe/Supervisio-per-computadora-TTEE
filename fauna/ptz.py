"""Mou una càmera que gira i fa zoom, per ONVIF, el protocol que entenen gairebé totes (RF-51).

Només el que cal: trobar el servei que la mou, enviar-la a un lloc i saber on és. No s'ha provat amb cap càmera de veritat, només amb
scripts/camera_simulada_ptz.py. ONVIF dona les posicions de -1 a 1 i el zoom de 0 a 1, i cada marca els fa correspondre als seus graus:
per això cal un Abast, que surt de la fitxa de la càmera i s'ha de comprovar mirant on apunta.
"""
import base64
import hashlib
import math
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlsplit
from xml.etree import ElementTree
from xml.sax.saxutils import escape, quoteattr

from fauna.recorregut import Mirada, Optica

SOAP = "http://www.w3.org/2003/05/soap-envelope"
WSSE = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-"
DISPOSITIU, MEDIA, PTZ, TIPUS = (f"http://www.onvif.org/{x}" for x in ("ver10/device/wsdl", "ver10/media/wsdl", "ver20/ptz/wsdl", "ver10/schema"))
RESPOSTA_MAXIMA = 1_000_000


class NoEsMou(Exception):
    """La càmera no contesta, no accepta l'usuari o no sap moure's."""


@dataclass(frozen=True)
class Abast:
    """A quants graus correspon cada punta. El zoom va de la focal més curta a la més llarga, en línia recta."""
    pan: tuple = (-180, 180)
    tilt: tuple = (-90, 0)

    def cap_a_la_camera(self, mirada, optica):
        def part(valor, puntes):
            return min(1, max(-1, 2 * (valor - puntes[0]) / (puntes[1] - puntes[0]) - 1))
        pan = (mirada.pan - self.pan[0]) % 360 + self.pan[0] if self.pan[1] - self.pan[0] >= 360 else mirada.pan
        return part(pan, self.pan), part(mirada.tilt, self.tilt), min(1, max(0, (mirada.focal - optica.focal_min) / (optica.focal_max - optica.focal_min)))

    def cap_a_graus(self, pan, tilt, zoom, optica):
        def graus(valor, puntes):
            return puntes[0] + (valor + 1) / 2 * (puntes[1] - puntes[0])
        return Mirada(graus(pan, self.pan), graus(tilt, self.tilt), optica.focal_min + zoom * (optica.focal_max - optica.focal_min))


def seguretat(usuari, clau, ara=None, sal=None):
    """La capçalera WS-Security amb el resum: la contrasenya no viatja mai."""
    sal, creat = sal or os.urandom(16), (ara or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    resum = base64.b64encode(hashlib.sha1(sal + creat.encode() + clau.encode()).digest()).decode()
    return (f'<s:Header><w:Security xmlns:w="{WSSE}wssecurity-secext-1.0.xsd" xmlns:u="{WSSE}wssecurity-utility-1.0.xsd"><w:UsernameToken>'
            f'<w:Username>{escape(usuari)}</w:Username><w:Password Type="{WSSE}username-token-profile-1.0#PasswordDigest">{resum}</w:Password>'
            f"<w:Nonce>{base64.b64encode(sal).decode()}</w:Nonce><u:Created>{creat}</u:Created></w:UsernameToken></w:Security></s:Header>")


class Ptz:
    def __init__(self, adreca, usuari="", clau="", optica=Optica(), abast=Abast(), termini=5):
        """adreca: la del servei de la càmera, com http://192.168.1.20/onvif/device_service."""
        if urlsplit(adreca).scheme not in ("http", "https") or not urlsplit(adreca).hostname:
            raise ValueError("l'adreça ha de començar per http:// i dir el nom o el número de la càmera")
        self.adreca, self.usuari, self.clau, self.optica, self.abast, self.termini = adreca, usuari, clau, optica, abast, termini
        self.servei = self.perfil = None

    def _demana(self, adreca, cos):
        capcalera = seguretat(self.usuari, self.clau) if self.usuari else ""
        text = f'<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="{SOAP}">{capcalera}<s:Body>{cos}</s:Body></s:Envelope>'
        peticio = urllib.request.Request(adreca, text.encode(), {"Content-Type": "application/soap+xml; charset=utf-8"})
        try:
            with urllib.request.urlopen(peticio, timeout=self.termini) as resposta:
                dades = resposta.read(RESPOSTA_MAXIMA)
        except urllib.error.HTTPError as error:
            with error:
                rebutja = error.code == 401 or b"NotAuthorized" in error.read(RESPOSTA_MAXIMA)
            if rebutja:
                raise NoEsMou("la càmera no accepta l'usuari o la contrasenya") from None
            raise NoEsMou(f"la càmera ha contestat amb l'error {error.code}") from None
        except OSError:
            raise NoEsMou("la càmera no contesta") from None
        if b"<!DOCTYPE" in dades:
            raise NoEsMou("la càmera ha contestat una cosa que no és ONVIF")
        try:
            return ElementTree.fromstring(dades)
        except ElementTree.ParseError:
            raise NoEsMou("la càmera ha contestat una cosa que no és ONVIF") from None

    def _mateixa_maquina(self, adreca):
        """El servei ha de ser a la mateixa càmera: moltes donen una adreça interna, i cap no ha de fer enviar la clau a un altre lloc."""
        aqui, alla = urlsplit(self.adreca), urlsplit(adreca.strip())
        return aqui._replace(path=alla.path or "/", query=alla.query).geturl()

    def connecta(self):
        capacitats = self._demana(self.adreca, f'<GetCapabilities xmlns="{DISPOSITIU}"><Category>All</Category></GetCapabilities>')
        serveis = {nom: capacitats.findtext(f".//{{{TIPUS}}}{nom}/{{{TIPUS}}}XAddr") for nom in ("Media", "PTZ")}
        if not all(serveis.values()):
            raise NoEsMou("aquesta càmera no sap girar ni fer zoom")
        self.servei = self._mateixa_maquina(serveis["PTZ"])
        perfils = self._demana(self._mateixa_maquina(serveis["Media"]), f'<GetProfiles xmlns="{MEDIA}"/>')
        self.perfil = next((p.get("token") for p in perfils.iter(f"{{{MEDIA}}}Profiles") if p.find(f"{{{TIPUS}}}PTZConfiguration") is not None), None)
        if not self.perfil:
            raise NoEsMou("aquesta càmera no sap girar ni fer zoom")
        return self

    def mou(self, mirada):
        pan, tilt, zoom = self.abast.cap_a_la_camera(mirada, self.optica)
        self._demana(self.servei, f'<AbsoluteMove xmlns="{PTZ}"><ProfileToken>{escape(self.perfil)}</ProfileToken><Position>'
                                  f'<PanTilt xmlns="{TIPUS}" x={quoteattr(f"{pan:.5f}")} y={quoteattr(f"{tilt:.5f}")}/><Zoom xmlns="{TIPUS}" x={quoteattr(f"{zoom:.5f}")}/>'
                                  "</Position></AbsoluteMove>")

    def on_es(self):
        """(cap on mira, si encara es mou). Si no diu si es mou, None."""
        estat = self._demana(self.servei, f'<GetStatus xmlns="{PTZ}"><ProfileToken>{escape(self.perfil)}</ProfileToken></GetStatus>')
        gir, zoom = estat.find(f".//{{{TIPUS}}}PanTilt[@x]"), estat.find(f".//{{{TIPUS}}}Zoom[@x]")
        if gir is None or zoom is None:
            raise NoEsMou("la càmera no diu cap on mira")
        moviments = [e.text for e in estat.iterfind(f".//{{{TIPUS}}}MoveStatus/*") if e.text in ("IDLE", "MOVING")]
        mirada = self.abast.cap_a_graus(float(gir.get("x")), float(gir.get("y")), float(zoom.get("x")), self.optica)
        return mirada, "MOVING" in moviments if moviments else None

    def espera(self, mirada, plega, segons=15, enfoca=1):
        """Fins que hi ha arribat i ha tingut temps d'enfocar. False si no hi arriba o si algú diu de plegar."""
        cada = 0.2
        for _ in range(math.ceil(segons / cada)):
            on, es_mou = self.on_es()
            marge = self.optica.camp(mirada.focal)[0] * 0.1
            gir = abs((on.pan - mirada.pan + 180) % 360 - 180)
            if not es_mou and gir < marge and abs(on.tilt - mirada.tilt) < marge and abs(on.focal / mirada.focal - 1) < 0.1:
                return not plega.wait(enfoca)
            if plega.wait(cada):
                return False
        return False
