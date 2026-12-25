"""Envia els avisos al telèfon, encara que l'aplicació hi estigui tancada (RF-27).

Fa servir els avisos del navegador (Web Push): cada aparell dona una adreça de Google, Apple, Mozilla o Microsoft, que
els hi fa arribar. El text hi va xifrat (RFC 8291) i només el pot llegir l'aparell. No cal cap compte.
"""
import base64
import json
import logging
import os
import time
from queue import SimpleQueue
from threading import Event, Thread
from urllib.parse import urlsplit

import httpx
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from fauna.detector import IDENTIFICABLES
from fauna.revisio import AVISEN
from fauna.so import CANT

registre = logging.getLogger("fauna")

# Els únics llocs on s'envia res: l'adreça la diu l'aparell, i no ha de poder fer cridar qualsevol altra màquina.
SERVEIS = ("fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com", ".notify.windows.com")
CORBA = ec.SECP256R1()
CADUCA = 24 * 3600  # segons que el servei guarda l'avís si l'aparell està apagat
ESPERES = (5, 30, 120)  # segons abans de tornar-ho a provar
# Un contacte que demanen alguns serveis. No és de ningú: no s'hi posa cap dada del propietari.
CONTACTE = "mailto:avisos@example.com"


class NoArriba(Exception):
    """El servei no ha acceptat l'avís. donat_de_baixa: aquest aparell ja no en vol. torna: val la pena reprovar-ho."""

    def __init__(self, motiu, donat_de_baixa=False, torna=False):
        super().__init__(motiu)
        self.donat_de_baixa, self.torna = donat_de_baixa, torna


def a_text(dades):
    return base64.urlsafe_b64encode(dades).rstrip(b"=").decode()


def de_text(text):
    return base64.b64decode(text + "=" * (-len(text) % 4), altchars=b"-_", validate=True)


def nova_clau():
    """La clau privada amb què el servidor signa els avisos. Es crea un sol cop."""
    return a_text(ec.generate_private_key(CORBA).private_numbers().private_value.to_bytes(32))


def _privada(clau):
    return ec.derive_private_key(int.from_bytes(de_text(clau)), CORBA)


def _punt(privada):
    return privada.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)


def clau_publica(clau):
    return a_text(_punt(_privada(clau)))


def valida(adreca, p256dh, auth):
    """Un ValueError si no és un aparell a qui es pugui avisar."""
    parts = urlsplit(adreca)
    lloc = parts.hostname or ""
    if parts.scheme != "https" or parts.netloc != lloc or not any(
            lloc.endswith(s) if s.startswith(".") else lloc == s for s in SERVEIS):
        raise ValueError("aquest navegador fa servir un servei d'avisos que no es coneix")
    ec.EllipticCurvePublicKey.from_encoded_point(CORBA, de_text(p256dh))
    if len(de_text(auth)) != 16:
        raise ValueError("les claus de l'aparell no són bones")


def xifra(text, p256dh, auth, efimera=None, sal=None):
    """El cos de l'avís, segons l'RFC 8291. efimera i sal: només per provar-ho; sempre han de ser noves."""
    efimera, sal = efimera or ec.generate_private_key(CORBA), sal or os.urandom(16)
    aparell, meva = de_text(p256dh), _punt(efimera)
    secret = efimera.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(CORBA, aparell))

    def deriva(mida, sal, info, clau):
        return HKDF(hashes.SHA256(), mida, sal, info).derive(clau)

    base = deriva(32, de_text(auth), b"WebPush: info\0" + aparell + meva, secret)
    clau = deriva(16, sal, b"Content-Encoding: aes128gcm\0", base)
    numero = deriva(12, sal, b"Content-Encoding: nonce\0", base)
    return sal + (4096).to_bytes(4) + bytes([len(meva)]) + meva + AESGCM(clau).encrypt(numero, text + b"\2", None)


def autoritza(adreca, clau, ara=None):
    """La capçalera que diu qui envia l'avís (VAPID, RFC 8292)."""
    parts, privada = urlsplit(adreca), _privada(clau)
    cos = {"aud": f"{parts.scheme}://{parts.netloc}", "exp": int(ara or time.time()) + 12 * 3600, "sub": CONTACTE}
    a_firmar = ".".join(a_text(json.dumps(p, separators=(",", ":")).encode()) for p in ({"typ": "JWT", "alg": "ES256"}, cos))
    r, s = decode_dss_signature(privada.sign(a_firmar.encode(), ec.ECDSA(hashes.SHA256())))
    return f"vapid t={a_firmar}.{a_text(r.to_bytes(32) + s.to_bytes(32))}, k={a_text(_punt(privada))}"


def envia(aparell, missatge, clau):
    """Un sol intent. NoArriba si no l'accepten."""
    cos = xifra(json.dumps(missatge, ensure_ascii=False).encode(), aparell["p256dh"], aparell["auth"])
    try:
        resposta = httpx.post(aparell["adreca"], content=cos, timeout=15, headers={
            "Authorization": autoritza(aparell["adreca"], clau), "Content-Encoding": "aes128gcm",
            "Content-Type": "application/octet-stream", "TTL": str(CADUCA), "Urgency": "high"})
    except httpx.HTTPError as error:
        raise NoArriba("no s'ha pogut arribar al servei d'avisos: mira si hi ha internet", torna=True) from error
    if resposta.status_code in (404, 410):
        raise NoArriba("aquest aparell ja no vol avisos", donat_de_baixa=True)
    if not resposta.is_success:
        raise NoArriba(f"el servei d'avisos ha respost {resposta.status_code}",
                       torna=resposta.status_code == 429 or resposta.status_code >= 500)


def missatge(analisi, files, noms):
    """Un sol avís per anàlisi, amb el que ha avisat. None si no hi ha res per dir."""
    avisen = sorted((f for f in files if f["resultat"] in AVISEN), key=lambda f: -f["confianca"])
    if not avisen:
        return None
    primer, tipus = avisen[0], list(dict.fromkeys(f["proposada"] for f in avisen))
    nom = noms.get(primer["proposada"]) or primer["proposada"]
    titol = nom[0].upper() + nom[1:]
    if len(tipus) > 1:
        titol += f" i {len(tipus) - 1} més"
    on = [analisi["camera_nom"] or analisi["nom"]]
    if analisi["directe"]:
        on.append(analisi["creada"][11:16])
    que = {"vigilada": "Espècie vigilada", "inesperada": "No és habitual al Delta"}.get(primer["resultat"], "Ha avisat la seva regla")
    if primer["objecte"] == CANT:
        que += ", i només s'ha sentit"
    segur = f"Seguretat: {100 * primer['confianca']:.0f} %." if primer["objecte"] in (*IDENTIFICABLES, CANT) else ""
    return {"titol": titol, "text": f"{', '.join(on)}. {que}. {segur}".strip(), "cami": f"/repas?analisi={analisi['id']}",
            "etiqueta": f"analisi-{analisi['id']}"}


class Missatger:
    """Envia en un fil a part: si no hi ha internet, les anàlisis no s'han d'esperar."""

    def __init__(self, bd, noms):
        self.bd, self.noms = bd, noms
        self.cua, self.plega, self.fil = SimpleQueue(), Event(), None

    def clau(self):
        return self.bd.ajust("clau_avisos", nova_clau)

    def engega(self):
        self.plega.clear()
        self.fil = Thread(target=self._bucle, name="avisos", daemon=True)
        self.fil.start()

    def atura(self):
        self.plega.set()
        self.cua.put(None)
        self.fil.join(timeout=20)

    def analisi_feta(self, analisi, files):
        que = missatge(analisi, files, self.noms)
        if que:
            self.cua.put(que)

    def camera_canvia(self, camera, nom, titol, text):
        """Una càmera ha deixat de veure-hi, o torna a anar bé (RF-28)."""
        self.cua.put({"titol": f"{nom}: {titol}", "text": text, "cami": f"/cameres/{camera}", "etiqueta": f"camera-{camera}"})

    def _bucle(self):
        while (que := self.cua.get()) is not None and not self.plega.is_set():
            try:
                self._reparteix(que)
            except Exception:
                registre.exception("no s'ha pogut enviar un avís")

    def _reparteix(self, que):
        pendents = self.bd.telefons()
        for espera in (*ESPERES, None):
            pendents = [aparell for aparell in pendents if self._prova(aparell, que)]
            if not pendents or espera is None or self.plega.wait(espera):
                return

    def _prova(self, aparell, que):
        """Retorna si s'ha de tornar a provar."""
        try:
            self.envia(aparell, que)
        except NoArriba as error:
            return error.torna
        return False

    def envia(self, aparell, que):
        """Un intent, i n'apunta el resultat: es veu a la pantalla del compte."""
        try:
            envia(aparell, que, self.clau())
        except NoArriba as error:
            if error.donat_de_baixa:
                self.bd.treu_telefon(aparell["id"])
            else:
                self.bd.telefon_avisat(aparell["id"], str(error))
            raise
        self.bd.telefon_avisat(aparell["id"], None)
