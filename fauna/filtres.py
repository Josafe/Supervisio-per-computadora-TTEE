"""Motor de filtres: què es mira i quan s'avisa, ajustable sense tocar el codi (RF-10).

Un conjunt de filtres té nom, normalment un per càmera, i es desa a filtres/NOM.json.
Les coordenades van de 0 a 1 perquè serveixin per a qualsevol mida d'imatge.
"""
import json
import re
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from fauna.revisio import resultat

CARPETA = Path(__file__).resolve().parent.parent / "filtres"
DESCARTAT = "descartat"


@dataclass
class Filtres:
    confianca_detector: float = 0.3  # com de segur ha d'estar el detector que és un ocell
    mida_minima: float = 0.0  # part de la imatge que ha d'ocupar l'ocell, de 0 a 1
    zona: list = field(default_factory=list)  # [[x, y], ...]; buida vol dir tota la imatge
    linia: list = field(default_factory=list)  # [x1, y1, x2, y2]; només per al vídeo
    confianca_minima: float = 0.6  # per sota, l'espècie és dubtosa
    minim_recents: int = 10  # observacions al Delta per ser habitual
    vigilades: list = field(default_factory=list)  # espècies que avisen, a més del catàleg
    ignorades: list = field(default_factory=list)  # espècies que no interessen

    def __post_init__(self):
        for nom in ("confianca_detector", "mida_minima", "confianca_minima"):
            _exigeix(_de_0_a_1(getattr(self, nom)), f"{nom} ha d'anar de 0 a 1")
        _exigeix(type(self.minim_recents) is int and self.minim_recents >= 0,
                 "minim_recents ha de ser un enter de 0 o més")
        _exigeix(isinstance(self.zona, list) and len(self.zona) not in (1, 2) and all(
            isinstance(p, list) and len(p) == 2 and all(map(_de_0_a_1, p)) for p in self.zona),
            "zona ha de tenir 3 punts o més, amb coordenades de 0 a 1")
        _exigeix(isinstance(self.linia, list) and len(self.linia) in (0, 4) and all(map(_de_0_a_1, self.linia)),
                 "linia ha de tenir 4 coordenades de 0 a 1")
        for nom in ("vigilades", "ignorades"):
            valor = getattr(self, nom)
            _exigeix(isinstance(valor, list) and all(isinstance(e, str) for e in valor),
                     f"{nom} ha de ser una llista d'espècies")
        repetides = set(self.vigilades) & set(self.ignorades)
        _exigeix(not repetides, f"vigilades i ignorades alhora: {', '.join(sorted(repetides))}")

    @classmethod
    def de_dades(cls, dades):
        _exigeix(isinstance(dades, dict), "els filtres han de ser un objecte JSON")
        desconeguts = set(dades) - {f.name for f in fields(cls)}
        _exigeix(not desconeguts, f"filtres desconeguts: {', '.join(sorted(desconeguts))}")
        return cls(**dades)


def _exigeix(condicio, missatge):
    if not condicio:
        raise ValueError(missatge)


def _de_0_a_1(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and 0 <= valor <= 1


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


def per_que_descarta(caixa, confianca, mida, filtres):
    """Motiu per no mirar aquest ocell, o None si s'ha de mirar.

    Es fa abans d'identificar l'espècie: mira la caixa, no quin ocell és.
    """
    (x1, y1, x2, y2), (amplada, alcada) = caixa, mida
    if confianca < filtres.confianca_detector:
        return "el detector no n'està prou segur"
    if (x2 - x1) * (y2 - y1) / (amplada * alcada) < filtres.mida_minima:
        return "massa petit"
    centre = (x1 + x2) / 2 / amplada, (y1 + y2) / 2 / alcada
    if filtres.zona and not es_dins(centre, filtres.zona):
        return "fora de la zona"
    return None


def decideix(especie, mes, confianca, filtres, llista, vigilats):
    """El resultat final d'un ocell ja identificat, amb els llindars d'aquests filtres."""
    if especie in filtres.ignorades:
        return DESCARTAT
    return resultat(especie, mes, confianca, llista, vigilats | set(filtres.vigilades),
                    confianca_minima=filtres.confianca_minima, minim_recents=filtres.minim_recents)
