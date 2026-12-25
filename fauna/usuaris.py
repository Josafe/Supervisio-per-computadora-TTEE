"""Qui pot entrar a l'aplicació (RF-20).

La contrasenya no es desa: se'n desa un resum fet amb scrypt, lent expressament perquè provar-ne moltes
costi molt. De cada entrada, el navegador en guarda una clau a l'atzar i aquí només en queda el resum:
qui llegís la base de dades no podria entrar amb el que hi ha.
"""
import hashlib
import hmac
import secrets
import time
from threading import BoundedSemaphore, Lock

MINIM, MAXIM = 12, 200  # caràcters de la contrasenya
DIES = 30  # el que dura una entrada
ERRORS, ESPERA = 5, 15 * 60  # errors amb un nom des d'un mateix lloc, i segons que s'ha d'esperar
ERRORS_NOM = 50  # des de qualsevol lloc: qui falla des d'un de sol no pot deixar fora l'usuari de veritat
ALHORA = 4  # quants poden esperar que els mirin la contrasenya: els altres no han d'aturar l'aplicació
N, R, P = 2 ** 15, 8, 3  # el cost de scrypt: 32 MB de memòria i mig segon


class MassaErrors(Exception):
    """segons: quant falta per poder-ho tornar a provar."""

    def __init__(self, segons):
        super().__init__(f"massa intents: espera uns {'minuts' if segons >= 60 else 'segons'} i torna-ho a provar")
        self.segons = segons


def _scrypt(clau, sal, n, r, p):
    return hashlib.scrypt(clau.encode(), salt=sal, n=n, r=r, p=p, maxmem=256 * n * r)


def resum_clau(clau):
    """El que es desa d'una contrasenya. Hi va el cost, per poder-lo apujar sense perdre les velles."""
    if not MINIM <= len(clau) <= MAXIM:
        raise ValueError(f"la contrasenya ha de tenir entre {MINIM} i {MAXIM} caràcters")
    sal = secrets.token_bytes(16)
    return f"scrypt${N}${R}${P}${sal.hex()}${_scrypt(clau, sal, N, R, P).hex()}"


def clau_correcta(clau, resum):
    _, n, r, p, sal, esperat = resum.split("$")
    return hmac.compare_digest(_scrypt(clau, bytes.fromhex(sal), int(n), int(r), int(p)), bytes.fromhex(esperat))


def resum_sessio(sessio):
    """La clau de la sessió ja és a l'atzar i llarga: no cal un resum lent."""
    return hashlib.sha256(sessio.encode()).hexdigest()


class Porter:
    """Comprova qui entra i frena qui prova contrasenyes. Els errors només es recorden mentre està engegat."""

    def __init__(self, bd, rellotge=time.monotonic):
        self.bd, self.rellotge = bd, rellotge
        self.errors = {}  # {(nom, des d'on): quan ha fallat}
        self.lloc = BoundedSemaphore(ALHORA)
        self.pany = Lock()  # d'una en una: així tampoc es pot omplir la memòria amb molts intents alhora
        self.fals = f"scrypt${N}${R}${P}${'00' * 16}${'00' * 64}"  # cap contrasenya hi encaixa

    def entra(self, nom, clau, lloc=""):
        """Retorna (la clau de la sessió, el nom de l'usuari), o None si el nom o la contrasenya no són bons.

        lloc: l'adreça de l'aparell que ho prova.
        """
        if not self.lloc.acquire(blocking=False):
            raise MassaErrors(5)
        try:
            return self._entra(nom, clau, lloc)
        finally:
            self.lloc.release()

    def _entra(self, nom, clau, lloc):
        qui = nom.casefold(), lloc
        with self.pany:
            ara = self.rellotge()
            self.errors = {n: q for n, quan in self.errors.items() if (q := [t for t in quan if ara - t < ESPERA])}
            fallats = self.errors.get(qui, [])
            del_nom = sorted(t for (n, _), quan in self.errors.items() if n == qui[0] for t in quan)
            for quan, maxim in ((fallats, ERRORS), (del_nom, ERRORS_NOM)):
                if len(quan) >= maxim:
                    raise MassaErrors(int(ESPERA - (ara - quan[0])) + 1)
            usuari = self.bd.usuari(nom)
            # Si el nom no existeix es fa la mateixa feina: el temps no ha de dir quins noms hi ha.
            if not clau_correcta(clau, usuari["clau"] if usuari else self.fals) or usuari is None:
                self.errors[qui] = [*fallats, ara]
                return None
            self.errors.pop(qui, None)
        sessio = secrets.token_urlsafe(32)
        self.bd.obre_sessio(resum_sessio(sessio), usuari["id"], DIES)
        return sessio, usuari["nom"]
