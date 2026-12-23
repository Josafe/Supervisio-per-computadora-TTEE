"""Obre una foto dreta i en treu el mes i l'hora."""
from datetime import datetime

from PIL import Image, ImageOps

EXTENSIONS = {".jpg", ".jpeg", ".png"}


def moment_de_la_foto(imatge):
    """(mes, hora) en què es va fer la foto. Cada un és None si no ho diu."""
    exif = imatge.getexif()
    data = exif.get_ifd(0x8769).get(0x9003) or exif.get(0x0132)  # DateTimeOriginal o DateTime
    try:
        mes = datetime.strptime(str(data)[:10], "%Y:%m:%d").month
    except ValueError:
        return None, None
    try:
        return mes, datetime.strptime(str(data)[11:19], "%H:%M:%S").hour
    except ValueError:
        return mes, None


def obre_foto(fitxer):
    """Retorna (imatge, mes, hora)."""
    with Image.open(fitxer) as oberta:
        return ImageOps.exif_transpose(oberta).convert("RGB"), *moment_de_la_foto(oberta)
