"""Segueix cada ocell d'un vídeo i decideix l'espècie amb tots els seus fotogrames."""
from collections import Counter

DES_DE = 0.2  # per sota de la seva regla, un objecte no comença mai, però se'n pot continuar un
SEGONS_PER_AVISAR = 0.5


def crea_seguidor(fps, llindar):
    """ByteTrack, com al projecte anterior, però ara ve del paquet «trackers».

    Per defecte només comença a seguir objectes amb confiança de 0,7 o més, i es
    perdrien els ocells llunyans: per això fa servir el llindar de la regla.

    Tampoc no n'hi ha prou que les caixes se solapin: la d'un ocell que bat les ales canvia molt d'un
    fotograma a l'altre. DIoU també mira a quina distància són. El -0,3 s'ha triat amb els vídeos reals
    (docs/resultats.md, 14): més avall, en un grup dens comença a confondre ocells.
    """
    from trackers import ByteTrackTracker, DIoU

    return ByteTrackTracker(frame_rate=fps, minimum_consecutive_frames=3, iou=DIoU(), minimum_iou_threshold=-0.3,
                            track_activation_threshold=llindar, high_conf_det_threshold=llindar)


def es_pot_seguir(confianca, llindar):
    """La confiança amb què es filtra una detecció de vídeo: una de fluixa pot continuar un objecte."""
    return max(confianca, llindar) if confianca >= DES_DE else confianca


def vota(propostes):
    """Ajunta les propostes de molts fotogrames en (espècie, confiança).

    propostes: una llista per fotograma, amb [(espècie, confiança), ...].
    Suma la confiança que ha rebut cada espècie i la divideix entre tots els
    fotogrames. Així, un vot segur pesa més que un de dubtós, i si el model canvia
    d'opinió la confiança final baixa i l'ocell acaba a la cua.
    """
    vots = reparteix(propostes)
    especie = max(vots, key=vots.get)
    return especie, vots[especie]


def reparteix(propostes):
    """{espècie: la seva confiança mitjana en tots els fotogrames}."""
    suma = Counter()
    for fotograma in propostes:
        for especie, confianca in fotograma:
            suma[especie] += confianca
    return {especie: total / len(propostes) for especie, total in suma.items()}
