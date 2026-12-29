"""El que protegeix totes les adreces alhora, abans que cap codi de l'aplicació les atengui (RF-32)."""
import re

from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

COS_MAXIM = 1024 ** 2  # 1 MB: cap formulari no s'hi acosta
# Les que reben fitxers. Compten elles mateixes el que arriba, i només després de saber qui l'envia.
REBEN_FITXERS = re.compile(r"/api/(viu|viu/so|propis/\d+/fotos|cameres/\d+/foto|analisis/\d+/fitxers/[^/]+)")
CAPCALERES = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(self), microphone=(self), geolocation=()",
    # Només codi, imatges i dades d'aquí mateix, i cap altra web no la pot posar dins d'una pàgina seva.
    "Content-Security-Policy": "default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; object-src 'none'; "
                               "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
}
DE_PROVES = ("/docs", "/redoc")  # carreguen codi d'una altra web; només hi són si l'aplicació no surt de l'ordinador
MASSA = "això és massa gran"


class Proteccio:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def envia(missatge):
            if missatge["type"] == "http.response.start" and not scope["path"].startswith(DE_PROVES):
                MutableHeaders(scope=missatge).update(CAPCALERES)
            await send(missatge)

        if REBEN_FITXERS.fullmatch(scope["path"]):
            return await self.app(scope, receive, envia)
        # FastAPI llegeix el cos sencer abans de mirar si s'ha entrat: sense límit, qualsevol ompliria la memòria.
        diu = Headers(scope=scope).get("content-length", "")
        if diu.isdecimal() and int(diu) > COS_MAXIM:
            return await JSONResponse({"detail": MASSA}, 413)(scope, receive, envia)
        rebut = 0

        async def rep():
            nonlocal rebut
            missatge = await receive()
            rebut += len(missatge.get("body", b""))
            if rebut > COS_MAXIM:  # no havia dit quant n'enviaria
                raise HTTPException(413, MASSA)
            return missatge

        await self.app(scope, rep, envia)


def fitxer_web(web, cami):
    """El fitxer d'aquesta adreça, o None. Es mira el text abans de tocar el disc.

    A Windows, només preguntar si existeix «\\\\ordinador\\carpeta» ja hi connecta, i hi envia qui ets.
    """
    if not all(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", part) for part in cami.split("/")):
        return None
    arrel = web.resolve()
    fitxer = (arrel / cami).resolve()
    return fitxer if fitxer.is_relative_to(arrel) and fitxer.is_file() else None
