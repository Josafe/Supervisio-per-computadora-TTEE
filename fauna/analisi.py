"""El camí comú de les fotos, el vídeo i el panell: trobar, filtrar, identificar i decidir."""
import hashlib
from importlib.metadata import version

from fauna.avisos import LLISTA, carrega_llista
from fauna.detector import OCELL, TROS, Detector, de_gran_a_petit, quadrat
from fauna.filtres import DESCARTAT, decideix, decideix_objecte, per_que_descarta
from fauna.identificador import VIGILATS, Identificador, carrega_vigilats, noms_possibles
from fauna.persones import persones
from fauna.revisio import A_LA_CUA, AVISEN


def empremta():
    """Amb què s'analitza: serveix per saber d'on surt un resultat antic (RF-14)."""
    return {"detector": f"RF-DETR Medium, COCO, trossos de {TROS}", "rfdetr": version("rfdetr"),
            "especies": "BioCLIP 2", "open_clip": version("open-clip-torch"),
            "llistes": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:12] for f in (LLISTA, VIGILATS)}}


class Analitzador:
    """Els models i les llistes, carregats un sol cop."""

    def __init__(self, llindar):
        self.llista, self.vigilats = carrega_llista(), carrega_vigilats()
        self.especies = noms_possibles(self.llista, self.vigilats)
        self.detector, self.identificador = Detector(llindar), Identificador(self.especies)
        self.models = empremta()

    def mira(self, imatge, es_mira=lambda objecte: True):
        """Retorna (objectes, caixes de persones), del més gran al més petit.

        Cada objecte és {"tipus", "caixa", "confianca", "propostes"}. Només s'identifica
        l'espècie dels ocells que passen es_mira: identificar és la part lenta.
        """
        trobats = de_gran_a_petit(self.detector.deteccions(imatge))
        objectes = [{"tipus": tipus, "caixa": caixa, "confianca": confianca, "propostes": []}
                    for tipus, caixa, confianca in trobats]
        ocells = [o for o in objectes if o["tipus"] == OCELL and es_mira(o)]
        retalls = [imatge.crop(quadrat(o["caixa"], *imatge.size)) for o in ocells]
        for ocell, proposades in zip(ocells, self.identificador.identifica(retalls)):
            ocell["propostes"] = proposades
        return objectes, persones(trobats)

    def decideix(self, tipus, proposta, mes, filtres):
        return que_se_n_fa(tipus, proposta, mes, filtres, self.llista, self.vigilats)


def que_se_n_fa(tipus, proposta, mes, filtres, llista, vigilats):
    """El resultat d'un objecte que no s'ha descartat. proposta: (espècie, confiança), si és un ocell."""
    if tipus != OCELL:
        return decideix_objecte(tipus, filtres)
    return decideix(proposta[0], mes, proposta[1], filtres, llista, vigilats)


def motiu(objecte, mida, mes, hora, filtres):
    """Per què es descarta un objecte de mira(), o None."""
    return per_que_descarta(objecte["tipus"], objecte["caixa"], objecte["confianca"], mida, filtres, mes, hora)


def prova(objectes, mida, mes, hora, filtres, llista, vigilats):
    """Què en farien uns filtres, d'uns objectes que ja s'han trobat. No fa servir cap model.

    Retorna, per a cada objecte, {"resultat", "grup", "motiu"}. El grup és avis, cua o el resultat.
    """
    resultats = []
    for objecte in objectes:
        per_que = motiu(objecte, mida, mes, hora, filtres)
        if per_que:
            que = DESCARTAT
        else:
            que = que_se_n_fa(objecte["tipus"], next(iter(objecte["propostes"]), None), mes, filtres, llista, vigilats)
            if que == DESCARTAT:
                per_que = "espècie ignorada"
        grup = "avis" if que in AVISEN else "cua" if que in A_LA_CUA else que
        resultats.append({"resultat": que, "grup": grup, "motiu": per_que})
    return resultats
