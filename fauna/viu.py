"""Diu què es veu en una imatge que arriba ara mateix d'un telèfon, sense desar res (RF-29).

És una prova: anomena tot el que coneix RF-DETR, no només el que miren els filtres, i no avisa ningú. Si es diu una càmera,
ensenya també què en farien les seves regles.
"""
import csv
from functools import cache
from pathlib import Path

from fauna import plomatges
from fauna.analisi import motius, prova
from fauna.animals import ajunta_animals
from fauna.detector import ANIMAL, IDENTIFICABLES, OCELL, PERSONA, TIPUS, de_gran_a_petit, quadrat, sense_repetits, solapament
from fauna.filtres import ANIMALS, DESCARTAT, Filtres
from fauna.identificador import ALGA, PLANTA

LLINDAR = 0.4
IDENTIFICA_MAXIM = 6  # de cada imatge, els més grans: identificar és la part lenta
IDENTIFICA_FOTO = 30  # d'una foto sí que es pot esperar
SEMBLA = 0.3  # si cap espècie hi arriba, no se'n diu cap
POTSER = 0.05  # de les tres més probables, les que val la pena ensenyar
# Els 80 objectes de COCO, amb el seu número.
NOMS = {
    1: "persona", 2: "bicicleta", 3: "cotxe", 4: "moto", 5: "avió", 6: "autobús", 7: "tren", 8: "camió", 9: "barca",
    10: "semàfor", 11: "boca d'incendis", 13: "senyal de stop", 14: "parquímetre", 15: "banc", 16: OCELL, 17: "gat",
    18: "gos", 19: "cavall", 20: "ovella", 21: "vaca", 22: "elefant", 23: "ós", 24: "zebra", 25: "girafa", 27: "motxilla",
    28: "paraigua", 31: "bossa de mà", 32: "corbata", 33: "maleta", 34: "disc de llançar", 35: "esquís", 36: "surf de neu",
    37: "pilota", 38: "estel", 39: "bat de beisbol", 40: "guant de beisbol", 41: "monopatí", 42: "taula de surf",
    43: "raqueta", 44: "ampolla", 46: "copa de vi", 47: "tassa", 48: "forquilla", 49: "ganivet", 50: "cullera", 51: "bol",
    52: "plàtan", 53: "poma", 54: "entrepà", 55: "taronja", 56: "bròquil", 57: "pastanaga", 58: "frankfurt", 59: "pizza",
    60: "dònut", 61: "pastís", 62: "cadira", 63: "sofà", 64: "planta", 65: "llit", 67: "taula", 70: "vàter",
    72: "televisor", 73: "portàtil", 74: "ratolí d'ordinador", 75: "comandament", 76: "teclat", 77: "telèfon", 78: "microones",
    79: "forn", 80: "torradora", 81: "pica", 82: "nevera", 84: "llibre", 85: "rellotge", 86: "gerro", 87: "tisores",
    88: "ós de peluix", 89: "assecador", 90: "raspall de dents"}
OBJECTES = Path(__file__).resolve().parent.parent / "dades" / "objectes.csv"
# Sense aquestes dues, d'un animal o d'una persona en diria el nom d'una cosa.
A_PART = ["animal", "person"]
LLINDAR_COSES = 0.4  # a 0,35, el doble de noms inventats (docs/resultats.md, 35)
MAXIM_PARAULES = 40  # els noms que se li demanen d'un cop
NATURALS = (OCELL, ANIMAL, PLANTA, ALGA)  # si se'n sap l'espècie, és ella qui diu quin dels quatre és
# De quina mena és cada cosa, perquè no es barregin a la pantalla. La resta són objectes.
MENES = {**{NOMS[numero]: ANIMAL for numero in range(16, 26)}, ANIMAL: ANIMAL, PERSONA: PERSONA,
         **dict.fromkeys((PLANTA, ALGA, "arbre", "arbust", "flor", "fulla", "branca", "cactus", "bolet"), "planta")}


@cache
def objectes():
    """{nom en català: la seva fila de dades/objectes.csv}. Els materials no hi són: no se saben reconèixer (docs/resultats.md, 28)."""
    with open(OBJECTES, encoding="utf-8", newline="") as fitxer:
        return {fila["catala"]: fila for fila in csv.DictReader(fitxer) if fila["grup"] != "material"}


def grups():
    """Què es pot buscar, amb Grounding DINO: {grup: {nom en anglès: nom en català}}, sense el que RF-DETR ja troba."""
    per_grup = {}
    for nom, fila in objectes().items():
        if fila["rapid"] == "no":
            per_grup.setdefault(fila["grup"], {})[fila["angles"]] = nom
    return per_grup


def _coses(detector, imatge, quins):
    """El que es troba dels grups demanats. Cada grup es mira a part: amb massa paraules alhora, s'equivoca més."""
    trobades = [(noms[nom], caixa, confianca) for noms in quins
                for nom, caixa, confianca in detector.paraules(imatge, A_PART + list(noms), LLINDAR_COSES) if nom in noms]
    queden = []
    for cosa in sorted(trobades, key=lambda c: -c[2]):
        if all(solapament(cosa[1], altra[1]) < 0.6 for altra in queden):
            queden.append(cosa)
    return queden


def mira(analitzador, imatge, tots=False, filtres=None, quan=None, coses=None, propis=None, detall=False):
    """[{"nom", "mena", "rapid", "caixa", "confianca", "especie", "seguretat", "podria_ser", "vigilada", "plomatge", "regla"}], de gran a petit. La caixa va de 0 a 1.

    tots: busca també els animals que RF-DETR no coneix, i les plantes. És més lent. Amb filtres ho diuen ells, i només hi ha animals.
    rapid: si ho ha trobat RF-DETR, que mira totes les imatges. El que és lent depèn del que s'hagi demanat.
    coses: un dels grups(), «propis» o «tot». És més lent, i amb filtres no val.
    propis: els objectes afegits des de l'aplicació (RF-36), {nom en anglès: la seva fila}. També els mira «tot».
    plomatge: si és mascle o femella, adult o jove, o amb quin plomatge, com a plomatges.diu().
    detall: és una foto i no una imatge del vídeo. Es mira a trossos, com a les anàlisis: triga més i troba els animals petits (RF-56).
    filtres: els d'una càmera. «regla» és llavors què en farien ara mateix, com a prova(): {"resultat", "grup", "motiu"}.
    """
    tots = filtres.mira == ANIMALS if filtres else tots
    llindar = filtres.llindar() if filtres else LLINDAR
    if detall:
        trobats = analitzador.detector.deteccions(imatge, llindar=llindar, noms=NOMS)
    else:
        trobats = [(NOMS[numero], caixa, confianca) for numero, caixa, confianca in analitzador.detector.numeros([imatge], llindar)[0]
                   if numero in NOMS]
        trobats = [trobats[i] for i in sense_repetits(trobats)]
    rapids = {caixa for _, caixa, _ in trobats}
    coses = coses if not filtres else None
    if coses:
        # Si RF-DETR ja diu què és, mana ell. Però un abric fa gairebé la mateixa caixa que qui el porta.
        parells = [(angles, propi["nom"]) for angles, propi in (propis or {}).items()]
        quins = [] if coses == "propis" else list(grups().values()) if coses == "tot" else [grups()[coses]]
        if coses in ("propis", "tot"):
            quins += [dict(parells[i:i + MAXIM_PARAULES]) for i in range(0, len(parells), MAXIM_PARAULES)]
        trobats += [cosa for cosa in _coses(analitzador.detector_animals, imatge, quins)
                    if all(t[0] == PERSONA or solapament(cosa[1], t[1]) < 0.6 for t in trobats)]
    if tots:
        if filtres:  # com a les anàlisis: les regles trien quin val
            trobats += ajunta_animals(analitzador.detector_animals.deteccions(imatge, llindar), trobats)
        else:
            trobats += [nou for nou in analitzador.detector_animals.natura(imatge) if all(solapament(nou[1], t[1]) < 0.6 for t in trobats)]
    trobats = [{"tipus": tipus, "caixa": caixa, "confianca": confianca, "propostes": []}
               for tipus, caixa, confianca in de_gran_a_petit(trobats)]
    if filtres:
        amb_regla = [o for o in trobats if o["tipus"] in TIPUS]
        context = imatge.size, quan.month, quan.hour, filtres
        miren = [o for o, motiu in zip(amb_regla, motius(amb_regla, *context)) if not motiu]
        _identifica(analitzador, imatge, [o for o in miren if o["tipus"] in IDENTIFICABLES], tots=tots)
        for objecte, regla in zip(amb_regla, prova(amb_regla, *context, *analitzador.jutgen(filtres))):
            objecte["regla"] = regla
        trobats = _els_que_diuen_alguna_cosa(trobats)
    else:
        # Es compara amb tots els noms: un «ocell» pot ser una granota, i una «planta», un musclo. Un test de casa no cal mirar-lo.
        _identifica(analitzador, imatge, [o for o in trobats if o["tipus"] in (NATURALS if tots else IDENTIFICABLES)][:IDENTIFICA_FOTO if detall else IDENTIFICA_MAXIM],
                    plantes=True)
        trobats = _sense_el_nom_del_costat(trobats, rapids, imatge.size)
        grups_de = analitzador.jutgen(Filtres())[0]
        for objecte in trobats:
            _posa_tipus(objecte, grups_de)
        trobats = [o for o in trobats if o["confianca"] >= (LLINDAR if o["tipus"] in NATURALS else 0) or _especie(o)[0]]
    vigilats = analitzador.jutgen(filtres or Filtres())[1] | set(filtres.vigilades if filtres else ())
    descripcions = {propi["nom"]: propi["descripcio"] or None for propi in (propis or {}).values()}
    return [_resum(o, imatge.size, vigilats, descripcions, o["caixa"] in rapids) for o in trobats]


def _especie(objecte):
    """(espècie, seguretat), o (None, None) si no s'assembla prou a cap."""
    especie, seguretat = next(iter(objecte["propostes"]), (None, 0))
    return (especie, seguretat) if seguretat >= SEMBLA else (None, None)


def _sense_el_nom_del_costat(objectes, rapids, mida):
    """Sense el que Grounding DINO marca al costat o al voltant d'un animal que RF-DETR ja ha trobat i en rep el nom.

    De cada caixa es mira un quadrat més gran: d'unes fulles, el quadrat pot agafar la merla que hi ha a sobre.
    """
    def en_rep_el_nom(objecte):
        x1, y1, x2, y2 = quadrat(objecte["caixa"], *mida)
        return any(a["caixa"] in rapids and _especie(a)[0] == _especie(objecte)[0] and a["caixa"][0] >= x1 and a["caixa"][1] >= y1
                   and a["caixa"][2] <= x2 and a["caixa"][3] <= y2 for a in objectes)
    return [o for o in objectes if o["caixa"] in rapids or not _especie(o)[0] or not en_rep_el_nom(o)]


def _posa_tipus(objecte, llista):
    especie, _ = _especie(objecte)
    if especie and objecte["tipus"] in NATURALS:
        grup = llista.get(especie, {}).get("grup", OCELL)
        objecte["tipus"] = grup if grup in NATURALS else ANIMAL


def _identifica(analitzador, imatge, objectes, **entre):
    retalls = [imatge.crop(quadrat(o["caixa"], *imatge.size)) for o in objectes]
    for objecte, (propostes, vector) in zip(objectes, analitzador.identificador.identifica_i_vectors(retalls, **entre)):
        objecte["propostes"], objecte["plomatge"] = propostes, plomatges.diu(*propostes[0], objecte["caixa"], vector) if propostes else None


def _els_que_diuen_alguna_cosa(objectes):
    """Sense els descartats que el detector gairebé no veu, ni els que són el mateix que un altre que sí que val."""
    valen = [o for o in objectes if o.get("regla") and o["regla"]["grup"] != DESCARTAT]
    return [o for o in objectes if any(o is v for v in valen) or (
        o["confianca"] >= LLINDAR and all(solapament(o["caixa"], v["caixa"]) < 0.6 for v in valen))]


def _resum(objecte, mida, vigilats, descripcions, rapid):
    (x1, y1, x2, y2), (ample, alt) = objecte["caixa"], mida
    especie, seguretat = _especie(objecte)
    podria_ser = [[nom, valor] for nom, valor in objecte["propostes"][:3] if valor >= POTSER]
    nom = objecte["tipus"]
    return {"nom": nom, "mena": MENES.get(nom, "objecte"), "rapid": rapid, "caixa": [x1 / ample, y1 / alt, x2 / ample, y2 / alt], "confianca": objecte["confianca"],
            "especie": especie, "seguretat": seguretat, "podria_ser": podria_ser, "vigilada": especie in vigilats, "regla": objecte.get("regla"), "plomatge": objecte.get("plomatge"),
            "descripcio": None if especie else descripcions.get(nom) or objectes().get(nom, {}).get("descripcio")}
