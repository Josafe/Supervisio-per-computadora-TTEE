"""Obre una foto dreta i en treu la data i l'hora."""
from datetime import datetime

from PIL import Image, ImageOps

EXTENSIONS = {".jpg", ".jpeg", ".png"}
VIDEOS = {".mp4", ".avi", ".mov", ".mkv"}
AUDIOS = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".opus", ".flac"}
# El que pot passar en obrir un fitxer que no és una foto, està tallat o és massa gran.
ERRORS = (OSError, SyntaxError, ValueError, Image.DecompressionBombError)


def moment_de_la_foto(imatge):
    """(data, hora) en què es va fer la foto. Cada un és None si no ho diu."""
    exif = imatge.getexif()
    data = exif.get_ifd(0x8769).get(0x9003) or exif.get(0x0132)  # DateTimeOriginal o DateTime
    try:
        dia = datetime.strptime(str(data)[:10], "%Y:%m:%d").date()
    except ValueError:
        return None, None
    try:
        return dia, datetime.strptime(str(data)[11:19], "%H:%M:%S").hour
    except ValueError:
        return dia, None


def obre_foto(fitxer):
    """Retorna (imatge, data, hora)."""
    with Image.open(fitxer) as oberta:
        return ImageOps.exif_transpose(oberta).convert("RGB"), *moment_de_la_foto(oberta)
