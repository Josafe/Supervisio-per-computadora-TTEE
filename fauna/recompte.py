"""Compara els ocells que ha comptat una persona amb els que troba el sistema (fase V del full de ruta)."""


def llegeix_ocells(text):
    """Quants ocells ha apuntat la persona. «~25» també val: vol dir que és aproximat."""
    net = text.strip().removeprefix("~").strip()
    if not (net.isascii() and net.isdigit()):
        raise ValueError(f"no és un nombre d'ocells: «{text}»")
    return int(net)


def falten(files):
    """Els números de les imatges que encara no té comptades ningú."""
    return [fila["numero"] for fila in files if not fila["ocells"].strip()]


def resum(files):
    """Per a cada vídeo: imatges, ocells comptats, trobats, i quants se'n perden o en sobren com a mínim.

    És un mínim perquè un ocell perdut i una caixa que no és cap ocell es compensen: per saber-ho del
    cert, una persona ha de mirar les caixes. Es compara imatge a imatge, perquè no es compensin entre elles.
    """
    videos = {}
    for fila in files:
        ocells, trobats = llegeix_ocells(fila["ocells"]), int(fila["trobats"])
        video = videos.setdefault(fila["fitxer"], dict(imatges=0, ocells=0, trobats=0, perduts=0, sobren=0))
        video["imatges"] += 1
        video["ocells"] += ocells
        video["trobats"] += trobats
        video["perduts"] += max(0, ocells - trobats)
        video["sobren"] += max(0, trobats - ocells)
    return videos
