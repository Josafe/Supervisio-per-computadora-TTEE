"""Obre una foto dreta i en treu el mes."""
from datetime import datetime

from PIL import Image, ImageOps

EXTENSIONS = {".jpg", ".jpeg", ".png"}


def mes_de_la_foto(imatge):
    """Mes en què es va fer la foto, o None si no ho diu."""
    exif = imatge.getexif()
    data = exif.get_ifd(0x8769).get(0x9003) or exif.get(0x0132)  # DateTimeOriginal o DateTime
    try:
        return datetime.strptime(str(data)[:10], "%Y:%m:%d").month
    except ValueError:
        return None


def obre_foto(fitxer):
    """Retorna (imatge, mes)."""
    with Image.open(fitxer) as oberta:
        return ImageOps.exif_transpose(oberta).convert("RGB"), mes_de_la_foto(oberta)
