"""Tapa les persones a tot el que es desa (RF-13)."""
from PIL import Image, ImageDraw

from fauna.detector import PERSONA

SEGURETAT = 0.2  # més baixa que la dels objectes: val més tapar de més que de menys
GRIS = (128, 128, 128)


def persones(objectes):
    """Les caixes de les persones. objectes: [(tipus, caixa, confiança), ...]"""
    return [caixa for tipus, caixa, confianca in objectes if tipus == PERSONA and confianca >= SEGURETAT]


def tapa(imatge, caixes, origen=(0, 0), marge=0.05, color=GRIS):
    """Una còpia amb un rectangle opac a cada caixa: desenfocar es podria desfer.

    origen: on comença aquesta imatge dins de la foto sencera, si n'és un retall.
    """
    imatge = imatge.copy()
    dibuix = ImageDraw.Draw(imatge)
    for x1, y1, x2, y2 in caixes:
        dx, dy = (x2 - x1) * marge, (y2 - y1) * marge
        dibuix.rectangle((x1 - dx - origen[0], y1 - dy - origen[1], x2 + dx - origen[0], y2 + dy - origen[1]), fill=color)
    return imatge


def part_tapada(mida, caixes, origen=(0, 0)):
    """Quina part d'un retall quedarà tapada, de 0 a 1."""
    return tapa(Image.new("L", mida), caixes, origen, color=255).histogram()[255] / (mida[0] * mida[1])


def a_prop(per_fotograma, i, quants):
    """Les caixes del fotograma i i dels que té al voltant, per si el detector en falla algun."""
    return [caixa for caixes in per_fotograma[max(0, i - quants):i + quants + 1] for caixa in caixes]
