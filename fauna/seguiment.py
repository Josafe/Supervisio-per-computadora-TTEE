"""Segueix cada ocell d'un vídeo i decideix l'espècie amb tots els seus fotogrames."""
from collections import Counter


def crea_seguidor(fps, llindar):
    """ByteTrack, com al projecte anterior, però ara ve del paquet «trackers».

    Per defecte només comença a seguir objectes amb confiança de 0,7 o més, i es
    perdrien els ocells llunyans: per això fa servir el mateix llindar que el detector.
    """
    from trackers import ByteTrackTracker

    return ByteTrackTracker(frame_rate=fps, minimum_consecutive_frames=3,
                            track_activation_threshold=llindar, high_conf_det_threshold=llindar)


def vota(propostes):
    """Ajunta les propostes de molts fotogrames en (espècie, confiança).

    propostes: una llista per fotograma, amb [(espècie, confiança), ...].
    Suma la confiança que ha rebut cada espècie i la divideix entre tots els
    fotogrames. Així, un vot segur pesa més que un de dubtós, i si el model canvia
    d'opinió la confiança final baixa i l'ocell acaba a la cua.
    """
    suma = Counter()
    for fotograma in propostes:
        for especie, confianca in fotograma:
            suma[especie] += confianca
    especie, total = suma.most_common(1)[0]
    return especie, total / len(propostes)
