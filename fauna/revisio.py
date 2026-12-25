"""Decideix què es fa amb un animal: avisar, enviar-lo a la cua o res (RF-3).

Parteix de classifica() i hi afegeix dos casos: les espècies invasores vigilades,
que avisen sempre, i les fotos que no tenen data. Els animals que no són ocells tenen
la seva pròpia regla (RF-23).
"""
from fauna.avisos import DUBTOSA, HABITUAL, INESPERADA, classifica

VIGILADA = "vigilada"
SENSE_DATA = "sense_data"
POC_VISTA = "poc_vista"  # no és un ocell i hi ha poques observacions per saber si és rara
NOMES_SENTIDA = "nomes_sentida"  # seria inesperada, però ningú no l'ha vist (RF-24)
OBJECTE = "objecte"  # no és un ocell i la seva regla diu que avisi (RF-12)
AVISEN = {INESPERADA, VIGILADA, OBJECTE}
A_LA_CUA = {DUBTOSA, SENSE_DATA, POC_VISTA, NOMES_SENTIDA}
CARPETES = {**dict.fromkeys(AVISEN, "avisos"), **dict.fromkeys(A_LA_CUA, "cua")}


def resultat_altres(especie, confianca, llista, vigilats, confianca_minima=0.6, minim_recents=10):
    """Per als animals que no són ocells: DUBTOSA, VIGILADA, HABITUAL o POC_VISTA.

    El mes no hi compta i una espècie poc vista no avisa: d'aquests animals se'n publiquen tan poques
    observacions que no haver-ne vist cap no vol dir res. Però queda a la cua, perquè algú ho miri (RF-5).
    """
    if confianca < confianca_minima:
        return DUBTOSA
    if especie in vigilats:
        return VIGILADA
    return HABITUAL if llista[especie]["recents"] >= minim_recents else POC_VISTA


def resultat(especie, mes, confianca, llista, vigilats, **llindars):
    """Retorna el que diu classifica(), VIGILADA o SENSE_DATA. El mes pot ser None.

    - Una espècie vigilada avisa encara que sigui habitual, però no si és dubtosa.
    - Sense mes, prova els dotze: si tots donen el mateix, la data no hi fa res i val
      aquell resultat. Si depèn del mes, és SENSE_DATA.
    - Els llindars (confianca_minima, minim_recents) passen a classifica() tal com són.
    """
    if "propi" in llista.get(especie, {}):  # afegida a mà (RF-36): qui l'ha posat ha dit si avisa
        if confianca < llindars.get("confianca_minima", 0.6):
            return DUBTOSA
        return VIGILADA if especie in vigilats else HABITUAL
    if "grup" in llista.get(especie, {}):
        return resultat_altres(especie, confianca, llista, vigilats, **llindars)
    mesos = range(1, 13) if mes is None else [mes]
    possibles = {classifica(especie, m, confianca, llista, **llindars) for m in mesos}
    if especie in vigilats and DUBTOSA not in possibles:
        return VIGILADA
    return possibles.pop() if len(possibles) == 1 else SENSE_DATA
