"""L'API (RF-15): pujar fitxers, seguir les anàlisis, repassar i editar filtres.

Encara no hi ha usuaris: només ha de respondre a aquest ordinador (RF-17).
La documentació, per provar-la al navegador, és a /docs.
"""
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from fauna import filtres as motor
from fauna.basedades import CANCELLADA, EN_MARXA, PENDENT, PREPARANT, Conflicte, NoExisteix
from fauna.cua import cami_entrada
from fauna.detector import TIPUS
from fauna.fotos import EXTENSIONS
from fauna.passada import VIDEOS
from fauna.repas import ALTRES_TIPUS, VEREDICTES, jutja

MIDA_MAXIMA = 4 * 1024 ** 3  # 4 GB per fitxer
Limit = Annotated[int, Query(ge=1, le=200)]
Salta = Annotated[int, Query(ge=0)]


class NovaAnalisi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: str = Field(min_length=1, max_length=100)
    filtres: str = "general"
    data: date | None = Field(None, description="Quan es va gravar. Una foto que digui la seva data fa servir la seva.")
    mes: int | None = Field(None, ge=1, le=12, description="Si no se'n sap el dia. Amb data no fa falta.")


class Resposta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    veredicte: Literal[VEREDICTES]
    especie: str = Field("", max_length=100, description="Només per a «corregida».")


def mateix_origen(request: Request):
    """Una altra web oberta al mateix navegador no ha de poder fer canvis aquí."""
    origen = request.headers.get("origin")
    if request.method not in ("GET", "HEAD") and origen not in (None, f"http://{request.headers.get('host')}"):
        raise HTTPException(403, "origen no permès")


def crea_app(bd, treballador, llista, vigilats, especies):
    @asynccontextmanager
    async def vida(_app):
        treballador.engega()
        yield
        await run_in_threadpool(treballador.atura)

    app = FastAPI(title="Fauna del delta de l'Ebre", lifespan=vida, dependencies=[Depends(mateix_origen)])
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.exception_handler(NoExisteix)
    async def no_existeix(_request, error):
        return JSONResponse({"detail": str(error)}, 404)

    @app.exception_handler(Conflicte)
    async def conflicte(_request, error):
        return JSONResponse({"detail": str(error)}, 409)

    # --- catàleg i filtres

    @app.get("/api/cataleg")
    def cataleg():
        """El que cal per omplir formularis: tipus d'objecte, accions, espècies i veredictes."""
        return {"accions": {tipus: motor.accions(tipus) for tipus in TIPUS}, "regla": asdict(motor.Regla()),
                "especies": especies, "altres_tipus": ALTRES_TIPUS, "veredictes": VEREDICTES,
                "extensions": sorted(EXTENSIONS | VIDEOS)}

    def filtres_desats(nom):
        try:
            return motor.carrega(nom)
        except FileNotFoundError:
            raise NoExisteix(f"no hi ha cap filtre que es digui {nom}") from None
        except ValueError as error:
            raise HTTPException(422, str(error)) from None

    @app.get("/api/filtres")
    def noms_dels_filtres():
        return motor.desats()

    @app.get("/api/filtres/{nom}")
    def obre_filtres(nom: str):
        return asdict(filtres_desats(nom))

    @app.put("/api/filtres/{nom}")
    def desa_filtres(nom: str, dades: dict):
        try:
            filtres = motor.Filtres.de_dades(dades)
            motor.desa(nom, filtres)
        except (ValueError, TypeError) as error:
            raise HTTPException(422, str(error)) from None
        return asdict(filtres)

    # --- anàlisis

    @app.get("/api/analisis")
    def totes_les_analisis(limit: Limit = 50, salta: Salta = 0):
        total, files = bd.analisis(limit, salta)
        return {"total": total, "analisis": files}

    @app.post("/api/analisis", status_code=201)
    def nova_analisi(nova: NovaAnalisi):
        """Primer es crea, després s'hi pugen els fitxers i al final es comença."""
        return bd.analisi(bd.crea(nova.nom, nova.filtres, filtres_desats(nova.filtres), nova.data, nova.mes))

    @app.get("/api/analisis/{id_analisi}")
    def una_analisi(id_analisi: int):
        return bd.analisi(id_analisi)

    @app.put("/api/analisis/{id_analisi}/fitxers/{nom}", status_code=201)
    async def puja(id_analisi: int, nom: str, request: Request):
        """El cos de la petició és el fitxer, tal com és."""
        if len(nom) > 200 or not nom.isprintable() or Path(nom).suffix.lower() not in EXTENSIONS | VIDEOS:
            raise HTTPException(415, "només s'admeten fotos (jpg, png) i vídeos (mp4, avi, mov, mkv)")
        if int(request.headers.get("content-length") or 0) > MIDA_MAXIMA:
            raise HTTPException(413, "el fitxer és massa gran")
        numero = await run_in_threadpool(bd.afegeix_fitxer, id_analisi, nom)
        cami, mida = cami_entrada(treballador.entrades, id_analisi, numero, nom), 0
        try:
            cami.parent.mkdir(parents=True, exist_ok=True)
            with cami.open("xb") as fitxer:
                async for tros in request.stream():
                    mida += len(tros)
                    if mida > MIDA_MAXIMA:
                        raise HTTPException(413, "el fitxer és massa gran")
                    await run_in_threadpool(fitxer.write, tros)
            if not mida:
                raise HTTPException(422, "el fitxer és buit")
            await run_in_threadpool(bd.fitxer_rebut, id_analisi, numero)
        except BaseException:  # també si qui puja talla la connexió: no pot quedar mig fitxer
            cami.unlink(missing_ok=True)
            bd.treu_fitxer(id_analisi, numero)
            raise
        return {"numero": numero, "nom": nom, "mida": mida}

    @app.post("/api/analisis/{id_analisi}/comenca")
    def comenca(id_analisi: int):
        bd.encua(id_analisi)
        treballador.desperta()
        return bd.analisi(id_analisi)

    @app.post("/api/analisis/{id_analisi}/cancella")
    def cancella(id_analisi: int):
        abans = bd.analisi(id_analisi)["estat"]
        if not bd.canvia(id_analisi, (PREPARANT, PENDENT, EN_MARXA), CANCELLADA):
            raise Conflicte("aquesta anàlisi ja s'ha acabat")
        if abans != EN_MARXA:  # si està en marxa, ho neteja qui l'està fent
            treballador.oblida(id_analisi)
        return bd.analisi(id_analisi)

    @app.get("/api/analisis/{id_analisi}/videos/{numero}")
    def video(id_analisi: int, numero: int):
        """El vídeo amb les caixes dibuixades i les persones tapades."""
        return fitxer_de(bd.carpeta(id_analisi), f"{numero:05d}_video.mp4")

    def fitxer_de(carpeta, nom):
        if carpeta is None:
            raise NoExisteix("aquesta anàlisi encara no té resultats")
        arrel = (treballador.resultats / carpeta).resolve()
        cami = (arrel / nom).resolve()
        if not cami.is_relative_to(arrel) or not cami.is_file():
            raise NoExisteix("aquest fitxer no existeix")
        return FileResponse(cami)

    # --- objectes i repàs

    @app.get("/api/objectes")
    def objectes(analisi: int | None = None, grup: Literal["avis", "cua", "repas"] | None = None,
                 tipus: Literal[tuple(TIPUS)] | None = None, especie: str | None = None,
                 repassat: bool | None = None, limit: Limit = 50, salta: Salta = 0):
        """Per repassar: grup=repas i repassat=false."""
        total, files = bd.objectes(analisi, grup, tipus, especie, repassat, limit, salta)
        return {"total": total, "objectes": files}

    @app.get("/api/objectes/{id_objecte}")
    def un_objecte(id_objecte: int):
        return bd.objecte(id_objecte)

    @app.get("/api/objectes/{id_objecte}/retall")
    def retall(id_objecte: int):
        return fitxer_de(*bd.retall(id_objecte))

    @app.put("/api/objectes/{id_objecte}/repas")
    def repassa(id_objecte: int, resposta: Resposta):
        objecte = bd.objecte(id_objecte)
        if not objecte["te_retall"]:
            raise Conflicte("aquest objecte no s'ha de repassar")
        # Amb els filtres que es van fer servir, no amb els d'ara (RF-14).
        filtres = motor.Filtres.de_dades(bd.analisi(objecte["analisi"])["filtres"])
        try:
            especie, resultat = jutja(objecte["proposada"], objecte["mes"], resposta.veredicte, resposta.especie.strip(),
                                      filtres, llista, vigilats)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        bd.apunta(id_objecte, resposta.veredicte, especie, resultat)
        return bd.objecte(id_objecte)

    @app.delete("/api/objectes/{id_objecte}/repas", status_code=204)
    def esborra_repas(id_objecte: int):
        bd.objecte(id_objecte)
        bd.apunta(id_objecte, None)
        return Response(status_code=204)

    @app.get("/api/especies")
    def especies_vistes():
        """Quines espècies s'han vist, quantes vegades i entre quines dates."""
        return bd.especies()

    return app
