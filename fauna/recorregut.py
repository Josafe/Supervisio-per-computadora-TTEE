"""Cap on ha de mirar una càmera que gira i fa zoom (RF-51): recórrer el paisatge i acostar-se on hi podria haver un animal.

Aquí només es decideix; no es mou res ni es miren imatges. Tot va en graus: pan cap a la dreta, i tilt cap amunt des de l'horitzó.
Des d'un lloc alt i amb terra plana, com el delta, l'angle ja diu la distància: el que és lluny queda en una franja prima sota
l'horitzó. Per això cada franja es mira amb el zoom que li cal, i no tot amb el màxim.
"""
import math
import time
from collections import deque
from dataclasses import dataclass

ENCAVALCA = 0.1  # part de la imatge que es repeteix a la del costat, perquè cap ocell quedi tallat
OCELL = 0.30  # metres: l'ocell amb què es calcula el zoom de cada franja
BUSCA = 24  # píxels. Encara se'n noten pocs, però buscar-los més grossos fa la volta tan llarga que en surten menys (docs/resultats.md, 47)
RECONEIX = 160  # píxels que es volen en acostar-se: amb 128 se'n sap el nom del 83 % (docs/resultats.md, 37)
MARGE = 1.6  # el que s'acosta no pot ocupar més d'un tros de la imatge, per si es mou
MEMORIA = 600  # segons que no es torna a acostar al mateix lloc
RADI = 0.4  # graus: a menys d'això, és el mateix ocell
LLOCS_MAXIM = 2000  # més d'una hora per volta, encara que la càmera sigui ràpida


@dataclass(frozen=True)
class Optica:
    """Per defecte, un sensor d'1/2,8 polzades amb un zoom òptic de 25."""
    focal_min: float = 4.8  # mil·límetres
    focal_max: float = 120
    sensor: float = 5.6  # amplada, en mil·límetres
    ample: int = 1920
    alt: int = 1080

    def camp(self, focal):
        """Els graus que es veuen, d'ample i d'alt."""
        return tuple(math.degrees(2 * math.atan(self.sensor * part / 2 / focal)) for part in (1, self.alt / self.ample))

    def vist(self, mirada):
        """Quants graus es veuen a cada costat i a dalt i a baix d'on mira. Als cantons d'una càmera inclinada s'hi veu més de costat."""
        ample, alt = (g / 2 for g in self.camp(mirada.focal))
        # Es compta amb la vora que té menys recorregut.
        return min(180, ample / max(0.05, math.cos(math.radians(min(89, abs(mirada.tilt) + alt))))), alt

    def pixels(self, metres, distancia, focal):
        return metres / distancia * focal / self.sensor * self.ample

    def focal_per(self, pixels, metres, distancia):
        return min(self.focal_max, max(self.focal_min, pixels * distancia * self.sensor / (metres * self.ample)))


@dataclass(frozen=True)
class Mirada:
    pan: float
    tilt: float
    focal: float


def fila(optica, tilt, focal, des, fins):
    """Les mirades d'una franja, de costat a costat."""
    ample = optica.camp(focal)[0]
    if ample >= fins - des:
        return [Mirada((des + fins) / 2, tilt, focal)]
    quantes = 1 + math.ceil((fins - des - ample) / (ample * (1 - ENCAVALCA)) - 1e-9)
    salt = (fins - des - ample) / (quantes - 1)
    return [Mirada(des + ample / 2 + i * salt, tilt, focal) for i in range(quantes)]


def per_franges(optica, alcada, lluny, a_prop, des, fins, busca=BUSCA):
    """Tot el terra entre a_prop i lluny (metres), des d'alcada. Cada franja, amb el zoom que fa veure un ocell a la seva part més llunyana."""
    if not 0 < a_prop < lluny or alcada <= 0 or des >= fins:
        raise ValueError("el recorregut no té sentit")
    mirades, distancia = [], lluny
    while distancia > a_prop:
        focal, dalt = optica.focal_per(busca, OCELL, distancia), -math.degrees(math.atan(alcada / distancia))
        alt = optica.camp(focal)[1]
        # L'horitzó no fa falta, però una mica de marge a dalt sí: l'ocell té alçada.
        nova = fila(optica, dalt + alt * (ENCAVALCA - 0.5), focal, des, fins)
        mirades += nova if len(mirades) % 2 == 0 else nova[::-1]
        if len(mirades) > LLOCS_MAXIM:
            raise ValueError("el recorregut seria massa llarg: fes-lo més estret, o que no arribi tan lluny")
        baix = dalt - alt * (1 - ENCAVALCA)
        if baix <= -89:
            break
        distancia = alcada / math.tan(math.radians(-baix))
    return mirades


class Recorregut:
    """Va dient on s'ha de mirar. Després de cada mirada cal dir-li què s'hi ha vist.

    vetades: [(pan, tilt, pan, tilt)], de cantó a cantó, on no s'ha de mirar mai: les cases dels veïns, o el carrer. Cap mirada, ni en
    acostar-se, no en pot agafar ni un tros. En girar d'un lloc a l'altre la càmera hi pot passar per davant: cal posar-hi també les màscares
    de privacitat de la mateixa càmera.
    """

    def __init__(self, optica, mirades, acosta=True, reconeix=RECONEIX, vetades=()):
        self.optica, self.acosta, self.reconeix = optica, acosta, reconeix
        self.vetades = [(min(a, c), min(b, d), max(a, c), max(b, d)) for a, b, c, d in vetades]
        self.mirades = [m for m in mirades if self.permesa(m)]
        if not self.mirades:
            raise ValueError("amb aquestes zones vetades no queda res per mirar")
        self.numero, self.voltes = 0, 0
        self.pendents = deque()
        self.mirats = []  # (pan, tilt, fins quan no s'hi ha de tornar)

    def permesa(self, mirada):
        ample, alt = self.optica.vist(mirada)
        def toca(a, b, c, d):
            lluny = abs((mirada.pan - (a + c) / 2 + 180) % 360 - 180)  # 350 graus i -10 són el mateix lloc
            return lluny < ample + (c - a) / 2 and mirada.tilt - alt < d and mirada.tilt + alt > b
        return not any(toca(*zona) for zona in self.vetades)

    def seguent(self, ara):
        """(on mirar, si s'hi acosta per reconèixer el que ha vist)."""
        self.mirats = [m for m in self.mirats if m[2] > ara]
        if self.pendents:
            return self.pendents.popleft(), True
        mirada = self.mirades[self.numero]
        self.numero = (self.numero + 1) % len(self.mirades)
        self.voltes += self.numero == 0
        return mirada, False

    def on_es(self, mirada, caixa):
        """(pan, tilt, llarg en graus) d'una caixa, amb coordenades de 0 a 1."""
        x1, y1, x2, y2 = caixa
        ample, alt = self.optica.camp(mirada.focal)
        meitat = math.tan(math.radians(ample / 2)), math.tan(math.radians(alt / 2))
        x, y = ((x1 + x2) - 1) * meitat[0], (1 - (y1 + y2)) * meitat[1]
        tilt = math.radians(mirada.tilt)
        # Amb la càmera inclinada, un punt del costat no té ni el pan ni el tilt que semblaria.
        endavant, amunt = math.cos(tilt) - y * math.sin(tilt), math.sin(tilt) + y * math.cos(tilt)
        llarg = max((x2 - x1) * ample, (y2 - y1) * alt)
        return mirada.pan + math.degrees(math.atan2(x, endavant)), math.degrees(math.atan2(amunt, math.hypot(x, endavant))), llarg

    def _ja_mirat(self, pan, tilt):
        return any(math.hypot((pan - p) * math.cos(math.radians(tilt)), tilt - t) < RADI for p, t, _ in self.mirats)

    def ha_vist(self, mirada, caixes, ara):
        """Les caixes que podrien ser un animal i encara no se sap quin. S'hi acosta de la més petita a la més gran."""
        if not self.acosta:
            return
        for pan, tilt, llarg in sorted((self.on_es(mirada, c) for c in caixes), key=lambda o: o[2]):
            prop = self._mes_a_prop(mirada, pan, tilt, llarg)
            if prop and not self._ja_mirat(pan, tilt):
                self.mirats.append((pan, tilt, ara + MEMORIA))
                self.pendents.append(prop)

    def s_hi_pot_acostar(self, mirada, caixa):
        """Si d'aquesta caixa se'n pot veure més detall."""
        return self.acosta and self._mes_a_prop(mirada, *self.on_es(mirada, caixa)) is not None

    def _mes_a_prop(self, mirada, pan, tilt, llarg):
        """La mirada per reconèixer-lo, o None si no hi guanyaria res o no s'hi pot mirar."""
        pixels = llarg / self.optica.camp(mirada.focal)[0] * self.optica.ample
        focal = min(self.optica.focal_max, mirada.focal * self.reconeix / max(pixels, 1))
        # Que hi càpiga sencer, i amb marge.
        focal = min(focal, self.optica.focal_per(self.optica.alt / MARGE, math.radians(llarg), 1))
        prop = Mirada(pan, tilt, focal)
        return prop if focal > mirada.focal * 1.2 and self.permesa(prop) else None


def recorre(camera, recorregut, mira, plega, rellotge=time.monotonic):
    """Mou la càmera fins que algú digui de plegar. mira(mirada, a_prop) retorna les caixes del que encara no se sap què és.

    camera: fauna.ptz.Ptz, o qualsevol cosa amb mou(mirada) i espera(mirada). Si no hi arriba, no es mira res: no se sabria on és.
    """
    while not plega.is_set():
        mirada, a_prop = recorregut.seguent(rellotge())
        camera.mou(mirada)
        if camera.espera(mirada, plega):
            recorregut.ha_vist(mirada, mira(mirada, a_prop), rellotge())
