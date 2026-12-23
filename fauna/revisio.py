"""Decideix què es fa amb un ocell: avisar, enviar-lo a la cua o res (RF-3).

Parteix de classifica() i hi afegeix dos casos: les espècies invasores vigilades,
que avisen sempre, i les fotos que no tenen data.
"""
from fauna.avisos import DUBTOSA, INESPERADA, classifica

VIGILADA = "vigilada"
SENSE_DATA = "sense_data"
OBJECTE = "objecte"  # no és un ocell i la seva regla diu que avisi (RF-12)
AVISEN = {INESPERADA, VIGILADA, OBJECTE}
A_LA_CUA = {DUBTOSA, SENSE_DATA}
CARPETES = {**dict.fromkeys(AVISEN, "avisos"), **dict.fromkeys(A_LA_CUA, "cua")}


def resultat(especie, mes, confianca, llista, vigilats, **llindars):
    """Retorna el que diu classifica(), VIGILADA o SENSE_DATA. El mes pot ser None.

    - Una espècie vigilada avisa encara que sigui habitual, però no si és dubtosa.
    - Sense mes, prova els dotze: si tots donen el mateix, la data no hi fa res i val
      aquell resultat. Si depèn del mes, és SENSE_DATA.
    - Els llindars (confianca_minima, minim_recents) passen a classifica() tal com són.
    """
    mesos = range(1, 13) if mes is None else [mes]
    possibles = {classifica(especie, m, confianca, llista, **llindars) for m in mesos}
    if especie in vigilats and DUBTOSA not in possibles:
        return VIGILADA
    return possibles.pop() if len(possibles) == 1 else SENSE_DATA
