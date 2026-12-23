"""Resultat d'un ocell quan potser no se sap de quin mes és la foto."""
from fauna.avisos import classifica

SENSE_DATA = "sense_data"


def resultat(especie, mes, confianca, llista):
    """Com classifica(), però accepta mes=None.

    Sense mes, prova els dotze: si tots donen el mateix, la data no hi fa res i val
    aquell resultat. Si depèn del mes, retorna SENSE_DATA.
    """
    if mes is not None:
        return classifica(especie, mes, confianca, llista)
    possibles = {classifica(especie, m, confianca, llista) for m in range(1, 13)}
    return possibles.pop() if len(possibles) == 1 else SENSE_DATA
