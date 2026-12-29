"""El camí comú de les fotos, el vídeo i el panell: trobar, filtrar, identificar i decidir."""
import hashlib
from functools import cached_property
from importlib.metadata import version
from threading import Lock

from fauna import animals, so
from fauna.detector import ANIMAL, IDENTIFICABLES, OCELL, PERSONA, TROS, Detector, de_gran_a_petit, quadrat, solapament
from fauna.filtres import DESCARTAT, EBRE, decideix, decideix_objecte, per_que_descarta
from fauna.identificador import FITXERS, LLOCS, Identificador, amplia, carrega_llistes
from fauna.persones import persones
from fauna.revisio import A_LA_CUA, AVISEN, INESPERADA, NOMES_SENTIDA

SEGUR_QUE_NO = 0.5  # seguretat de RF-DETR per creure que una caixa d'«animal» és una persona
MATEIX = 0.7  # solapament perquè siguin la mateixa cosa
PANY = Lock()
RES = 0.15  # si cap nom d'animal hi arriba, segurament no n'hi ha cap (docs/resultats.md, 19)


def empremta():
    """Amb què s'analitza: serveix per saber d'on surt un resultat antic (RF-14)."""
    return {"detector": f"RF-DETR Medium, COCO, trossos de {TROS}", "rfdetr": version("rfdetr"),
            "animals": f"Grounding DINO tiny, «{animals.FRASE}»" if animals.hi_es() else "no hi és",
            "so": so.NOM if so.hi_es() else "no hi és", "especies": "BioCLIP 2", "open_clip": version("open-clip-torch"),
            "llistes": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:12] for f in FITXERS}}


class Analitzador:
    """Els models i les llistes, carregats un sol cop."""

    def __init__(self, llindar):
        self.de_base = self.llistes = {lloc: carrega_llistes(lloc) for lloc in LLOCS}
        self.especies, altres = self.llistes[EBRE].ocells, self.llistes[EBRE].altres  # els noms són els mateixos a tots els llocs
        self.detector, self.identificador = Detector(llindar), Identificador(self.especies, altres, self.llistes[EBRE].plantes)
        self.oient = None  # només es carrega si es fa servir
        self.models = empremta()

    @cached_property
    def detector_animals(self):
        """Només es carrega si es fa servir. D'un en un: si dos mòbils el demanen alhora per primer cop, es trenca."""
        with PANY:
            if "detector_animals" not in self.__dict__:  # potser l'altre ja l'ha carregat mentre s'esperava
                self.__dict__["detector_animals"] = animals.DetectorAnimals()
            return self.__dict__["detector_animals"]

    def mira(self, imatge, per_que_no=lambda objectes: [None] * len(objectes), tots=False):
        """Retorna (objectes, caixes de persones), del més gran al més petit.

        Cada objecte és {"tipus", "caixa", "confianca", "propostes"}. Només s'identifica
        l'espècie dels que per_que_no deixa passar: identificar és la part lenta.
        tots: hi afegeix les caixes de tipus ANIMAL. Les d'ocell també hi són: trien els filtres.
        """
        trobats = self.detector.deteccions(imatge)
        if tots:
            trobats = trobats + animals.ajunta_animals(
                self.detector_animals.deteccions(imatge, self.detector.llindar), trobats)
        trobats = de_gran_a_petit(trobats)
        objectes = [{"tipus": tipus, "caixa": caixa, "confianca": confianca, "propostes": []}
                    for tipus, caixa, confianca in trobats]
        miren = [o for o, per_que in zip(objectes, per_que_no(objectes)) if not per_que]
        for tipus in IDENTIFICABLES:
            seus = [o for o in miren if o["tipus"] == tipus]
            retalls = [imatge.crop(quadrat(o["caixa"], *imatge.size)) for o in seus]
            for objecte, proposades in zip(seus, self.identificador.identifica(retalls, tots=tipus == ANIMAL)):
                objecte["propostes"] = proposades
        return objectes, persones(trobats)

    def escolta(self, cami, avanca=lambda: None):
        """Què se sent en un fitxer. Un so.SenseSo si no en té."""
        return self._oient().escolta(cami, avanca)

    def escolta_en_viu(self, tros):
        """Què se sent en un tros que acaba d'arribar del micròfon d'un telèfon, com a so.Oient.en_viu (RF-48)."""
        return self._oient().en_viu(tros)

    def _oient(self):
        with PANY:  # una anàlisi i un telèfon el poden demanar alhora
            if self.oient is None:
                self.oient = so.Oient([*self.llistes[EBRE].ocells, *self.llistes[EBRE].altres])
            return self.oient

    def posa_propis(self, propis):
        """Els animals afegits des de l'aplicació (RF-36). Els objectes no: aquells només els busca la prova en viu."""
        self.llistes = amplia(self.de_base, propis)
        self.especies = self.llistes[EBRE].ocells
        self.identificador.posa(self.especies, self.llistes[EBRE].altres, self.llistes[EBRE].plantes)
        self.oient = None  # el so també ha de buscar els nous

    def jutgen(self, filtres):
        """(la llista, les vigilades) del lloc que diuen els filtres."""
        return self.llistes[filtres.lloc][:2]

    def decideix(self, tipus, proposta, mes, filtres):
        return que_se_n_fa(tipus, proposta, mes, filtres, *self.jutgen(filtres))


def que_se_n_fa(tipus, proposta, mes, filtres, llista, vigilats):
    """El resultat d'un objecte que no s'ha descartat. proposta: (espècie, confiança), si s'identifica."""
    if tipus == so.CANT:
        # Encara no se sap quant s'equivoca escoltant de lluny: si ningú no l'ha vist, abans ho mira una persona.
        que = decideix(proposta[0], mes, proposta[1], filtres, llista, vigilats)
        return NOMES_SENTIDA if que == INESPERADA else que
    if tipus not in IDENTIFICABLES:
        return decideix_objecte(tipus, filtres)
    if tipus == ANIMAL and proposta[1] < RES:
        return DESCARTAT
    return decideix(proposta[0], mes, proposta[1], filtres, llista, vigilats)


def motius(objectes, mida, mes, hora, filtres):
    """Per què es descarta cada objecte de mira(), o None."""
    trobats = [per_que_descarta(o["tipus"], o["caixa"], o["confianca"], mida, filtres, mes, hora) for o in objectes]
    # El detector de tots els animals també marca la gent, i un gos ja té la seva regla: que no surtin dos cops.
    altres = [o for o, per_que in zip(objectes, trobats) if o["tipus"] not in IDENTIFICABLES
              and (not per_que or (o["tipus"] == PERSONA and o["confianca"] >= SEGUR_QUE_NO))]
    for i, objecte in enumerate(objectes):
        if objecte["tipus"] == ANIMAL and not trobats[i]:
            iguals = [a["tipus"] for a in altres if solapament(objecte["caixa"], a["caixa"]) > MATEIX]
            trobats[i] = f"ja es compta com a {iguals[0]}" if iguals else None
    return trobats


def prova(objectes, mida, mes, hora, filtres, llista, vigilats):
    """Què en farien uns filtres, d'uns objectes que ja s'han trobat. No fa servir cap model.

    Retorna, per a cada objecte, {"resultat", "grup", "motiu"}. El grup és avis, cua o el resultat.
    """
    resultats = []
    for objecte, per_que in zip(objectes, motius(objectes, mida, mes, hora, filtres)):
        if per_que:
            que = DESCARTAT
        else:
            que = que_se_n_fa(objecte["tipus"], next(iter(objecte["propostes"]), None), mes, filtres, llista, vigilats)
            if que == DESCARTAT:
                ignorada = objecte["propostes"][0][0] in filtres.ignorades
                per_que = "espècie ignorada" if ignorada else "no s'assembla a cap animal conegut"
        grup = "avis" if que in AVISEN else "cua" if que in A_LA_CUA else que
        resultats.append({"resultat": que, "grup": grup, "motiu": per_que})
    return resultats
