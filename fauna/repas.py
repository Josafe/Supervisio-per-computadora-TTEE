"""El repàs d'una persona: confirma, corregeix o descarta cada animal que avisa o va a la cua (RF-11)."""
import re

from fauna.detector import IDENTIFICABLES, TIPUS
from fauna.filtres import decideix, decideix_objecte

CONFIRMADA, CORREGIDA, NO_OCELL, NO_SE = "confirmada", "corregida", "no_ocell", "no_se"
VEREDICTES = (CONFIRMADA, CORREGIDA, NO_OCELL, NO_SE)
ALTRES_TIPUS = tuple(t for t in TIPUS if t not in IDENTIFICABLES)


def jutja(proposada, mes, veredicte, especie, filtres, llista, vigilats):
    """El que queda després que una persona miri un cas: (espècie, resultat).

    mes: d'1 a 12 o None. Un ValueError vol dir que la resposta no és vàlida.
    """
    if veredicte not in VEREDICTES:
        raise ValueError("veredicte desconegut")
    if veredicte in (NO_OCELL, NO_SE):
        return "", veredicte
    if veredicte == CONFIRMADA:
        especie = proposada
    # Pot no ser a la llista: justament es busquen espècies noves (RF-5).
    elif especie not in ALTRES_TIPUS and not re.fullmatch(r"[A-Z][a-z]+( [a-z-]+){1,2}", especie):
        raise ValueError("cal el nom científic, per exemple Egretta garzetta, o un tipus d'objecte")
    if especie in ALTRES_TIPUS:
        return especie, decideix_objecte(especie, filtres)
    # Una persona ja ha dit quina espècie és: la confiança és total.
    return especie, decideix(especie, mes, 1.0, filtres, llista, vigilats)
