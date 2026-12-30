"""Motor de filtres: què es mira i quan s'avisa, ajustable sense tocar el codi (RF-10 i RF-12).

Un conjunt de filtres té nom, normalment un per càmera, i es desa a filtres/NOM.json.
Les coordenades van de 0 a 1 perquè serveixin per a qualsevol mida d'imatge.
"""
import json
import re
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from fauna.detector import ANIMAL, OCELL, PERSONA, TIPUS
from fauna.persones import SEGURETAT as SEGURETAT_PERSONA
from fauna.revisio import OBJECTE, resultat

CARPETA = Path(__file__).resolve().parent.parent / "filtres"
DESCARTAT, REGISTRAT = "descartat", "registrat"
OCELLS, ANIMALS = "ocells", "animals"  # què mira una càmera (RF-23)
EBRE, LLOBREGAT = "ebre", "llobregat"  # on és (RF-33)
IDENTIFICA, AVISA, REGISTRA, IGNORA = "identifica", "avisa", "registra", "ignora"


def accions(tipus):
    """Què es pot fer amb cada tipus. Una persona no avisa: només es compta (RF-13)."""
    return {OCELL: (IDENTIFICA, IGNORA), ANIMAL: (IDENTIFICA, IGNORA), PERSONA: (REGISTRA, IGNORA)}.get(tipus, (AVISA, REGISTRA, IGNORA))


@dataclass
class Regla:
    """Què es fa amb un tipus d'objecte. Una llista buida vol dir que aquell filtre no s'aplica."""

    accio: str = IGNORA
    confianca: float = 0.5  # com de segur n'ha d'estar el detector
    mida_minima: float = 0.0  # part de la imatge que ocupa, de 0 a 1
    mida_maxima: float = 1.0
    zones: list = field(default_factory=list)  # noms: només es mira a dins d'alguna
    zones_fora: list = field(default_factory=list)  # noms: a dins no es mira mai
    mesos: list = field(default_factory=list)  # d'1 a 12
    hores: list = field(default_factory=list)  # [des de, fins a], de 0 a 23; [22, 6] passa de mitjanit
    segons_minims: float = 0.0  # només per al vídeo

    def __post_init__(self):
        for nom in ("confianca", "mida_minima", "mida_maxima"):
            _exigeix(_de_0_a_1(getattr(self, nom)), f"{nom} ha d'anar de 0 a 1")
        _exigeix(self.mida_minima <= self.mida_maxima, "la mida mínima no pot passar de la màxima")
        for nom in ("zones", "zones_fora"):
            _exigeix(_son_textos(getattr(self, nom)), f"{nom} ha de ser una llista de noms")
        repetides = set(self.zones) & set(self.zones_fora)
        _exigeix(not repetides, f"zones de dins i de fora alhora: {', '.join(sorted(repetides))}")
        _exigeix(isinstance(self.mesos, list) and all(type(m) is int and 1 <= m <= 12 for m in self.mesos),
                 "mesos ha de ser una llista de números d'1 a 12")
        _exigeix(isinstance(self.hores, list) and len(self.hores) in (0, 2)
                 and all(type(h) is int and 0 <= h <= 23 for h in self.hores)
                 and (not self.hores or self.hores[0] != self.hores[1]),
                 "hores ha de tenir dues hores diferents de 0 a 23")
        _exigeix(_es_numero(self.segons_minims) and 0 <= self.segons_minims <= 3600,
                 "segons_minims ha d'anar de 0 a 3600")


def _objectes_per_defecte():
    return {OCELL: Regla(IDENTIFICA, confianca=0.3)}


@dataclass
class Filtres:
    objectes: dict = field(default_factory=_objectes_per_defecte)  # {tipus: Regla}; si no hi és, s'ignora
    zones: dict = field(default_factory=dict)  # {nom: [[x, y], ...]}
    linia: list = field(default_factory=list)  # [x1, y1, x2, y2]; només per al vídeo
    confianca_minima: float = 0.6  # per sota, l'espècie és dubtosa
    minim_recents: int = 10  # observacions al seu lloc per ser habitual
    vigilades: list = field(default_factory=list)  # espècies que avisen, a més del catàleg
    ignorades: list = field(default_factory=list)  # espècies que no interessen
    mira: str = OCELLS  # o ANIMALS: tots, també els ocells, però només a les fotos
    so: bool = True  # escolta les gravacions i el so dels vídeos (RF-24)
    lloc: str = EBRE  # on és la càmera: diu quines espècies hi són normals (RF-33)

    def __post_init__(self):
        _exigeix(isinstance(self.objectes, dict) and isinstance(self.zones, dict),
                 "objectes i zones han de ser objectes JSON")
        # Sense regla els ocells es perdrien sense dir res: si no es volen, cal dir «ignora».
        self.objectes = {**_objectes_per_defecte(), **self.objectes}
        _exigeix(self.mira in (OCELLS, ANIMALS), "mira ha de ser ocells o animals")
        _exigeix(isinstance(self.so, bool), "so ha de ser cert o fals")
        _exigeix(self.lloc in (EBRE, LLOBREGAT), "lloc ha de ser ebre o llobregat")
        if self.mira == ANIMALS:
            self.objectes.setdefault(ANIMAL, Regla(IDENTIFICA, confianca=0.3))
        for tipus, regla in self.objectes.items():
            _exigeix(tipus in TIPUS, f"tipus d'objecte desconegut: {tipus}")
            _exigeix(regla.accio in accions(tipus), f"acció no permesa per a {tipus}: {regla.accio}")
            falten = {*regla.zones, *regla.zones_fora} - set(self.zones)
            _exigeix(not falten, f"zones que no existeixen: {', '.join(sorted(falten))}")
        _exigeix(all(re.fullmatch(r"[\w '’·-]{1,40}", nom) for nom in self.zones),
                 "el nom d'una zona només pot tenir lletres, números, espais, apòstrofs, · - i _")
        _exigeix(all(isinstance(zona, list) and len(zona) >= 3 and all(
            isinstance(p, list) and len(p) == 2 and all(map(_de_0_a_1, p)) for p in zona) for zona in self.zones.values()),
            "una zona ha de tenir 3 punts o més, amb coordenades de 0 a 1")
        _exigeix(_de_0_a_1(self.confianca_minima), "confianca_minima ha d'anar de 0 a 1")
        _exigeix(type(self.minim_recents) is int and self.minim_recents >= 0,
                 "minim_recents ha de ser un enter de 0 o més")
        _exigeix(isinstance(self.linia, list) and len(self.linia) in (0, 4) and all(map(_de_0_a_1, self.linia)),
                 "linia ha de tenir 4 coordenades de 0 a 1")
        for nom in ("vigilades", "ignorades"):
            _exigeix(_son_textos(getattr(self, nom)), f"{nom} ha de ser una llista d'espècies")
        repetides = set(self.vigilades) & set(self.ignorades)
        _exigeix(not repetides, f"vigilades i ignorades alhora: {', '.join(sorted(repetides))}")

    @classmethod
    def de_dades(cls, dades):
        dades = _camps(cls, dades)
        if isinstance(dades.get("objectes"), dict):
            dades["objectes"] = {tipus: Regla(**_camps(Regla, regla)) for tipus, regla in dades["objectes"].items()}
        return cls(**dades)

    def es_mira(self, tipus):
        """Els ocells i tots els animals no es miren mai alhora: un ocell també és un animal i sortiria dos cops."""
        if tipus == (OCELL if self.mira == ANIMALS else ANIMAL):
            return False
        return tipus in self.objectes and self.objectes[tipus].accio != IGNORA

    def escolta(self, mes=None, hora=None):
        """Si s'ha d'escoltar. Val la regla dels ocells, o la de tots els animals: si no es miren, tampoc s'escolten."""
        return self.so and self.toca_mirar(mes, hora)

    def toca_mirar(self, mes=None, hora=None):
        """Si aquest mes i a aquesta hora es busquen ocells, o tots els animals."""
        tipus = ANIMAL if self.mira == ANIMALS else OCELL
        mesos, hores = self.objectes[tipus].mesos, self.objectes[tipus].hores
        return (self.es_mira(tipus) and (not mesos or mes is None or mes in mesos)
                and (not hores or hora is None or es_dins_de_l_horari(hora, hores)))

    def llindar(self):
        """El més baix que necessita el detector: el de les regles i el de tapar persones."""
        return min([SEGURETAT_PERSONA, *(r.confianca for t, r in self.objectes.items() if self.es_mira(t))])


def _camps(classe, dades):
    """Una còpia de les dades, si tots els camps existeixen."""
    _exigeix(isinstance(dades, dict), "els filtres han de ser un objecte JSON")
    desconeguts = set(dades) - {f.name for f in fields(classe)}
    _exigeix(not desconeguts, f"filtres desconeguts: {', '.join(sorted(desconeguts))}")
    return dict(dades)


def _exigeix(condicio, missatge):
    if not condicio:
        raise ValueError(missatge)


def _es_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _de_0_a_1(valor):
    return _es_numero(valor) and 0 <= valor <= 1


def _son_textos(valor):
    return isinstance(valor, list) and all(isinstance(v, str) for v in valor)


def cami(nom):
    _exigeix(re.fullmatch(r"[a-z0-9_-]{1,40}", nom), "el nom només pot tenir a-z, 0-9, - i _")
    return CARPETA / f"{nom}.json"


def carrega(nom="general"):
    """Els filtres desats amb aquest nom. «general» existeix sempre, amb els valors per defecte."""
    fitxer = cami(nom)
    if nom == "general" and not fitxer.exists():
        return Filtres()
    return Filtres.de_dades(json.loads(fitxer.read_text(encoding="utf-8")))


def desa(nom, filtres):
    fitxer = cami(nom)
    fitxer.parent.mkdir(exist_ok=True)
    escriu(fitxer, filtres)


def escriu(fitxer, filtres):
    provisional = fitxer.with_suffix(".tmp")
    provisional.write_text(json.dumps(asdict(filtres), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    provisional.replace(fitxer)  # si es talla a mitges, el fitxer bo no es perd


def desats():
    return sorted({"general"} | {f.stem for f in CARPETA.glob("*.json")})


def es_dins(punt, poligon):
    """Compta quantes vores creua una línia cap a la dreta: si són senars, el punt és dins."""
    x, y = punt
    dins = False
    for (x1, y1), (x2, y2) in zip(poligon, poligon[1:] + poligon[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            dins = not dins
    return dins


def es_dins_de_l_horari(hora, hores):
    """L'hora final no hi entra: [8, 20] va de les 8:00 a les 19:59."""
    des_de, fins_a = hores
    if des_de < fins_a:
        return des_de <= hora < fins_a
    return hora >= des_de or hora < fins_a  # passa de mitjanit


def per_que_descarta(tipus, caixa, confianca, mida, filtres, mes=None, hora=None):
    """Motiu per no mirar aquest objecte, o None si s'ha de mirar.

    Es fa abans d'identificar l'espècie: mira la caixa, no quin ocell és.
    Si el mes o l'hora no se saben (None), aquell filtre no descarta res.
    """
    if not filtres.es_mira(tipus):
        return "aquest tipus no es mira"
    regla = filtres.objectes[tipus]
    (x1, y1, x2, y2), (amplada, alcada) = caixa, mida
    if confianca < regla.confianca:
        return "el detector no n'està prou segur"
    part = (x2 - x1) * (y2 - y1) / (amplada * alcada)
    if part < regla.mida_minima:
        return "massa petit"
    if part > regla.mida_maxima:
        return "massa gran"
    centre = (x1 + x2) / 2 / amplada, (y1 + y2) / 2 / alcada
    for nom in regla.zones_fora:
        if es_dins(centre, filtres.zones[nom]):
            return f"dins de «{nom}», que no es mira"
    if regla.zones and not any(es_dins(centre, filtres.zones[nom]) for nom in regla.zones):
        return "fora de la zona"
    if regla.mesos and mes is not None and mes not in regla.mesos:
        return "fora dels mesos triats"
    if regla.hores and hora is not None and not es_dins_de_l_horari(hora, regla.hores):
        return "fora de l'horari"
    return None


def decideix_objecte(tipus, filtres):
    """El resultat d'un objecte que no s'identifica i que no s'ha descartat."""
    if not filtres.es_mira(tipus):
        return DESCARTAT
    return OBJECTE if filtres.objectes[tipus].accio == AVISA else REGISTRAT


def decideix(especie, mes, confianca, filtres, llista, vigilats):
    """El resultat final d'un animal ja identificat, amb els llindars d'aquests filtres."""
    if especie in filtres.ignorades:
        return DESCARTAT
    return resultat(especie, mes, confianca, llista, vigilats | set(filtres.vigilades),
                    confianca_minima=filtres.confianca_minima, minim_recents=filtres.minim_recents)
