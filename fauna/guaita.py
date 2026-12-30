"""Què fa una càmera que recorre el paisatge amb cada imatge (RF-51): què es dona per bo, on cal acostar-se i què es desa.

El detector mira a trossos petits, perquè els ocells llunyans fan pocs píxels. Així també marca fulles i pedres: per això un nom només
es dona per bo si l'ocell fa prou píxels, i la resta es torna a mirar de prop. El que de prop continua sent dubtós ho decideix una persona.
"""
import logging
import math
import time
from dataclasses import dataclass
from datetime import datetime

from fauna.detector import ANIMAL, COCO_ANIMALS, OCELL, quadrat
from fauna.filtres import ANIMALS, DESCARTAT, Filtres
from fauna.identificador import ALGA, PLANTA
from fauna.passada import es_podra_repassar
from fauna.persones import SEGURETAT, persones, tapa
from fauna.ptz import NoEsMou
from fauna.recorregut import RADI, recorre
from fauna.repas import NO_OCELL
from fauna.revisio import CARPETES, DUBTOSA

registre = logging.getLogger("fauna")

COSTAT, SOLAPEN = 640, 96  # docs/resultats.md, 48
LLINDAR = 0.3
SEGUR, PIXELS = 0.8, 48  # com per desar sol el que es veu amb el telèfon (docs/resultats.md, 37). Amb menys, una persona tampoc no el coneixeria
ES_PLANTA = 0.5  # si és tan segur que és una planta, no cal acostar-s'hi
CENTRE = 0.15  # en acostar-s'hi, l'ocell ha de quedar a menys d'això del mig de la imatge
ESPERA = 30  # segons abans de tornar-ho a provar, si la càmera no contesta
OBLIDA = 3600  # segons que un animal que no s'ha mogut de lloc és el mateix cas, com MINUTS_CAS a fauna/basedades.py
NO_ERA_RES = 24 * 3600  # segons que no es torna a preguntar per un lloc on una persona ha dit que no hi ha cap animal
TORNA_A_MIRAR = 600  # segons entre dues mirades a si algú ja ha respost un dubte


@dataclass
class Dit:
    """Una cosa que ja s'ha desat, i on era."""
    pan: float
    tilt: float
    llarg: float
    especie: str | None  # None si era un dubte
    quan: float
    fins: float
    cas: tuple | None = None  # (carpeta, número), per saber què n'ha dit una persona


class Guaita:
    def __init__(self, analitzador, imatge, recorregut, troba):
        """imatge(): la que veu la càmera ara mateix, o None. troba(mirada, imatge, gent, objectes): es crida amb els que ja no cal mirar més."""
        self.analitzador, self.imatge, self.recorregut, self.troba = analitzador, imatge, recorregut, troba

    def objectes(self, imatge):
        """([{"caixa" (de 0 a 1), "lloc" (en píxels), "pixels", "confianca", "propostes", "que"}], caixes de persones).

        «que» és "segur", "planta" o "dubte".
        """
        trobats = self.analitzador.detector.deteccions(imatge, COSTAT, SOLAPEN, SEGURETAT)  # tan baix per tapar la gent
        # Un senglar pot sortir com a vaca, i un ocell lluny, com a gos: el tipus no compta, només l'espècie.
        animals = [(caixa, confianca) for tipus, caixa, confianca in trobats if tipus in COCO_ANIMALS and confianca >= LLINDAR]
        retalls = [imatge.crop(quadrat(caixa, *imatge.size)) for caixa, _ in animals]
        (ample, alt), llista = imatge.size, self.analitzador.jutgen(Filtres())[0]
        surten = []
        for (caixa, confianca), propostes in zip(animals, self.analitzador.identificador.identifica(retalls, plantes=True)):
            (especie, seguretat), pixels = propostes[0], max(caixa[2] - caixa[0], caixa[3] - caixa[1])
            planta = llista.get(especie, {}).get("grup") in (PLANTA, ALGA)
            que = "planta" if planta and seguretat >= ES_PLANTA else "segur" if not planta and seguretat >= SEGUR and pixels >= PIXELS else "dubte"
            surten.append({"caixa": (caixa[0] / ample, caixa[1] / alt, caixa[2] / ample, caixa[3] / alt), "lloc": caixa, "pixels": pixels,
                           "confianca": confianca, "propostes": propostes, "que": que})
        return surten, persones(trobats)

    def mira(self, mirada, a_prop):
        """Per a recorregut.recorre(): les caixes del que cal mirar de més a prop."""
        imatge = self.imatge()
        if imatge is None:
            return []
        vistos, gent = self.objectes(imatge)

        def acabat(objecte):
            x1, y1, x2, y2 = objecte["caixa"]
            es_el_que_buscava = a_prop and max(abs(x1 + x2 - 1), abs(y1 + y2 - 1)) / 2 < CENTRE
            return objecte["que"] == "segur" or es_el_que_buscava or not self.recorregut.s_hi_pot_acostar(mirada, objecte["caixa"])
        vistos = [o for o in vistos if o["que"] != "planta"]
        if acabats := [o for o in vistos if acabat(o) and o["pixels"] >= PIXELS]:
            self.troba(mirada, imatge, gent, acabats)
        return [o["caixa"] for o in vistos if not acabat(o)]


class Patrulla:
    """Una càmera que recorre el paisatge i desa el que troba, com si fos una anàlisi més."""

    def __init__(self, treballador, id_camera, camera, imatge, recorregut, rellotge=time.monotonic):
        """camera: amb mou() i espera(), com fauna.ptz.Ptz. imatge(): el que veu quan ja és quieta, com fauna.video.Video.imatge."""
        self.treballador, self.id_camera, self.camera, self.recorregut, self.rellotge = treballador, id_camera, camera, recorregut, rellotge
        self.guaita = Guaita(treballador.models(), imatge, recorregut, self.troba)
        self.falla = lambda text: None  # es crida cada cop que s'ha d'aturar una estona
        self.dits = []

    def engega(self, plega):
        """No torna fins que algú diu de plegar."""
        def mira(mirada, a_prop):
            ara = datetime.now().astimezone()
            filtres = Filtres.de_dades(self.treballador.bd.camera(self.id_camera)["filtres"])
            if not filtres.toca_mirar(ara.month, ara.hour):
                plega.wait(30)
                return []
            return self.guaita.mira(mirada, a_prop)
        while not plega.is_set():
            try:
                recorre(self.camera, self.recorregut, mira, plega, self.rellotge)
            except Exception as error:  # una estona sense xarxa no l'ha d'aturar per sempre
                registre.warning("la càmera %s, que es mou, ha fallat: %s", self.id_camera, error if isinstance(error, NoEsMou) else type(error).__name__,
                                 exc_info=not isinstance(error, NoEsMou))
                self.falla(str(error) if isinstance(error, NoEsMou) else f"ha fallat ({type(error).__name__})")
                plega.wait(ESPERA)

    def _es_nou(self, on, especie):
        """El Dit que s'ha d'omplir, o None si ja s'havia dit: al mateix lloc, la mateixa espècie; o un dubte on ja s'ha dit alguna cosa."""
        ara, (pan, tilt, llarg) = self.rellotge(), on
        self.dits = [d for d in self.dits if d.fins > ara or self._encara_val(d, ara)]
        if any(math.hypot((pan - d.pan) * math.cos(math.radians(tilt)), tilt - d.tilt) < max(RADI, llarg, d.llarg) and especie in (None, d.especie) for d in self.dits):
            return None
        self.dits.append(Dit(pan, tilt, llarg, especie, ara, ara + OBLIDA))
        return self.dits[-1]

    def _encara_val(self, dit, ara):
        """Un dubte que encara espera a Repàs no s'hi ha de tornar a posar. I si una persona ha dit que no és cap animal, com una pedra, tampoc."""
        if dit.especie is not None or dit.cas is None:
            return False
        hi_es, veredicte = self.treballador.bd.que_se_n_ha_dit(*dit.cas)
        dit.fins = ara + TORNA_A_MIRAR
        if veredicte is None:
            dit.quan = ara  # les hores compten des que hi ha resposta
        return hi_es and (veredicte is None or veredicte == NO_OCELL and ara < dit.quan + NO_ERA_RES)

    def troba(self, mirada, imatge, gent, objectes):
        ara, analitzador = datetime.now().astimezone(), self.guaita.analitzador
        filtres = Filtres.de_dades(self.treballador.bd.camera(self.id_camera)["filtres"])
        tipus, llista = ANIMAL if filtres.mira == ANIMALS else OCELL, analitzador.jutgen(filtres)[0]
        a_desar = []
        for objecte in objectes:
            # Si la càmera només busca ocells, tot el que no ho és no hi compta, com a les altres anàlisis.
            propostes = [p for p in objecte["propostes"] if llista.get(p[0], {}).get("grup") not in (PLANTA, ALGA) and
                         (tipus == ANIMAL or "grup" not in llista.get(p[0], {}))]
            if not propostes:
                continue
            segur = objecte["que"] == "segur" and propostes[0] == objecte["propostes"][0]
            que = analitzador.decideix(tipus, propostes[0], ara.month, filtres)
            if que != DESCARTAT and not segur:
                que = DUBTOSA
            lloc = quadrat(objecte["lloc"], *imatge.size)
            retall = imatge.crop(lloc)
            if que == DESCARTAT or que == DUBTOSA and not es_podra_repassar(retall, gent, lloc[:2], analitzador):
                continue
            if dit := self._es_nou(self.recorregut.on_es(mirada, objecte["caixa"]), None if que == DUBTOSA else propostes[0][0]):
                a_desar.append((dit, (objecte, propostes, que, tapa(retall, gent, lloc[:2]))))
        if a_desar:
            models = {**analitzador.models, "detector": f"RF-DETR Medium, COCO, trossos de {COSTAT}"}

            def files(nom, desti):
                for i, (dit, _) in enumerate(a_desar, 1):
                    dit.cas = desti.name, i
                return [self._fila(nom, desti, i, ara, tipus, *dades) for i, (_, dades) in enumerate(a_desar, 1)]
            self.treballador.apunta(self.id_camera, ara, filtres, models, files)

    @staticmethod
    def _fila(nom, desti, i, ara, tipus, objecte, propostes, que, retall):
        """Com les de fauna.passada.mira_foto."""
        especie, confianca = propostes[0]
        cami = f"{CARPETES[que]}/{i:02d}_{especie.replace(' ', '_')}_{confianca:.2f}.jpg" if que in CARPETES else ""
        if cami:
            retall.save(desti / cami)
        return {"foto": nom, "numero": i, "objecte": tipus, "data": ara.date(), "mes": ara.month, "proposada": especie, "confianca": round(confianca, 4),
                "resultat": que, **{k: round(v) for k, v in zip(("x1", "y1", "x2", "y2"), objecte["lloc"])},
                "altres": "; ".join(altra for altra, _ in propostes[1:]), "retall": cami}
