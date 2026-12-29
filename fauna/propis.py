"""Els animals, les plantes i els objectes que s'afegeixen des de l'aplicació (RF-36).

  animal   es reconeix pel nom científic: s'afegeix als noms que es poden proposar
  planta   també pel nom científic, però només a la prova en viu
  objecte  es busca pel nom en anglès, a la prova en viu
"""
import io
import re

from fauna.detector import ANIMAL, OCELL
from fauna.identificador import PLANTA
from fauna.persones import part_tapada, persones, tapa
from fauna.viu import objectes

OBJECTE = "objecte"
MENES = (ANIMAL, PLANTA, OBJECTE)
GRUPS = (OCELL, "mamífer", "rèptil", "amfibi", "peix", "crustaci", "cargol", "bivalve", "medusa", "altres")
FOTOS_MAXIM = 10  # de cada cosa
CIENTIFIC, ANGLES = re.compile(r"[A-Z][a-z-]+ [a-z-]{2,}( [a-z-]{2,})?"), re.compile(r"[a-z][a-z '-]{1,39}")
COSTAT, PETIT = 1000, 40  # píxels de la foto que es desa
NO_VALEN = {"animal", "person"}  # la prova en viu ja els busca a part


def endreca(mena, grup, cerca):
    """(grup, cerca) com s'han de desar. Un ValueError si no serveixen; cerca pot ser buit, i llavors encara no es busca."""
    cerca = " ".join(cerca.split())
    if mena == OBJECTE:
        cerca, bo, com = cerca.lower(), ANGLES, "el nom en anglès només pot tenir lletres sense accents, espais i guions"
    else:
        cerca, bo, com = cerca[:1].upper() + cerca[1:].lower(), CIENTIFIC, "el nom científic són dues paraules en llatí, com «Himantopus himantopus»"
    if cerca and (not bo.fullmatch(cerca) or cerca in NO_VALEN):
        raise ValueError(com)
    if mena == ANIMAL and grup not in GRUPS:
        raise ValueError("cal dir quina mena d'animal és")
    return grup if mena == ANIMAL else "", cerca


def ja_es_coneix(mena, nom, cerca, llistes, noms):
    """Com es diu el que ja hi ha, o None."""
    if mena == OBJECTE:
        return next((catala for catala, fila in objectes().items() if nom.casefold() == catala or (cerca and cerca == fila["angles"])), None)
    primer = next(iter(llistes.values()))
    return next((noms.get(e) or e for e in ((*primer.ocells, *primer.altres) if mena == ANIMAL else primer.plantes) if e == cerca), None)


def per_buscar(propis):
    """{nom en anglès: la seva fila}, dels objectes."""
    return {p["cerca"]: p for p in propis if p["mena"] == OBJECTE and p["cerca"]}


def retalla(imatge, caixa, detector, costat=COSTAT):
    """El tros de la caixa (de 0 a 1), en JPEG i amb la gent tapada, com tot el que es desa (RF-13)."""
    (ample, alt), (x1, y1, x2, y2) = imatge.size, caixa
    x1, y1, x2, y2 = round(x1 * ample), round(y1 * alt), round(x2 * ample), round(y2 * alt)
    if min(x2 - x1, y2 - y1) < PETIT:
        raise ValueError("el tros triat és massa petit")
    # La gent es busca a la imatge sencera: en un retall, mig braç no es reconeix.
    gent = persones(detector.deteccions(imatge))
    tros = imatge.crop((x1, y1, x2, y2))
    if part_tapada(tros.size, gent, (x1, y1)) > 0.5:
        raise ValueError("hi surt una persona que ho tapa: fes la foto sense ningú al davant")
    tros = tapa(tros, gent, (x1, y1))
    tros.thumbnail((costat, costat))
    sortida = io.BytesIO()
    tros.save(sortida, "JPEG", quality=88)
    return sortida.getvalue()


def desa_foto(imatge, caixa, detector, desti):
    foto = retalla(imatge, caixa, detector)
    desti.parent.mkdir(parents=True, exist_ok=True)
    desti.write_bytes(foto)
