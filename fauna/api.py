"""L'API (RF-15): pujar fitxers, seguir les anàlisis, repassar i configurar càmeres i filtres.

Cal entrar amb usuari i contrasenya (RF-20) i només respon amb els noms que es diguin (RF-17).
La documentació, per provar-la al navegador, és a /docs.
"""
import shutil
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from starlette.middleware.trustedhost import TrustedHostMiddleware

from fauna import filtres as motor
from fauna.analisi import prova
from fauna.basedades import CANCELLADA, EN_MARXA, PENDENT, PREPARANT, Conflicte, NoExisteix
from fauna.cua import cami_entrada
from fauna.detector import TIPUS
from fauna.fotos import AUDIOS, EXTENSIONS, VIDEOS
from fauna.repas import ALTRES_TIPUS, CONFIRMADA, CORREGIDA, VEREDICTES, jutja
from fauna.so import CANT
from fauna.usuaris import DIES, MassaErrors, Porter, resum_sessio

MIDA_MAXIMA = 4 * 1024 ** 3  # 4 GB per fitxer
MIDA_FOTO = 50 * 1024 ** 2  # la foto d'una càmera
GALETA = "fauna_sessio"
# Tota la resta demana haver entrat: una adreça nova queda tancada encara que ningú hi pensi.
SENSE_ENTRAR = {"/api/entrada", "/{cami:path}"}
Limit = Annotated[int, Query(ge=1, le=200)]
Salta = Annotated[int, Query(ge=0)]


class NovaAnalisi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: str = Field(min_length=1, max_length=100)
    filtres: str = Field("general", description="Un filtre amb nom. Si es diu la càmera, valen els seus.")
    camera: int | None = None
    data: date | None = Field(None, description="Quan es va gravar. Una foto que digui la seva data fa servir la seva.")
    mes: int | None = Field(None, ge=1, le=12, description="Si no se'n sap el dia. Amb data no fa falta.")


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    usuari: str = Field(min_length=1, max_length=100)
    clau: str = Field(min_length=1, max_length=1000)


class Resposta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    veredicte: Literal[VEREDICTES]
    especie: str = Field("", max_length=100, description="Només per a «corregida».")


class RespostaDeMolts(Resposta):
    objectes: list[int] = Field(min_length=1, max_length=5000)
    veredicte: Literal[VEREDICTES] | None = Field(description="null esborra la resposta que hi hagi.")


NomCamera = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class NovaCamera(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: NomCamera
    filtres: dict = {}


class CanviCamera(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: NomCamera | None = None
    filtres: dict | None = None


def llegeix_filtres(dades):
    try:
        return motor.Filtres.de_dades(dades)
    except (ValueError, TypeError) as error:
        raise HTTPException(422, str(error)) from None


async def desa_cos(request, cami, maxim):
    """Desa el cos de la petició en un fitxer nou i en retorna la mida. Si falla, no en queda res."""
    if int(request.headers.get("content-length") or 0) > maxim:
        raise HTTPException(413, "el fitxer és massa gran")
    mida = 0
    try:
        cami.parent.mkdir(parents=True, exist_ok=True)
        with cami.open("xb") as fitxer:
            async for tros in request.stream():
                mida += len(tros)
                if mida > maxim:
                    raise HTTPException(413, "el fitxer és massa gran")
                await run_in_threadpool(fitxer.write, tros)
        if not mida:
            raise HTTPException(422, "el fitxer és buit")
    except BaseException:  # també si qui puja talla la connexió: no pot quedar mig fitxer
        cami.unlink(missing_ok=True)
        raise
    return mida


def crea_app(bd, treballador, llista, vigilats, especies, noms=None, web=None, nom_privat=None):
    """noms: {espècie: nom en català}. web: la carpeta amb les pantalles ja construïdes, si n'hi ha.

    nom_privat: el nom d'aquest ordinador a la xarxa privada. S'hi arriba sempre per HTTPS.
    """
    noms = noms or {}
    porter = Porter(bd)

    def per_https(request):
        # L'intermediari ens parla sense xifrar: el nom diu si el navegador hi ha arribat per HTTPS.
        return request.url.scheme == "https" or (nom_privat is not None and request.url.hostname == nom_privat)

    def mateix_origen(request: Request):
        """Una altra web oberta al mateix navegador no ha de poder fer canvis aquí."""
        origen, aqui = request.headers.get("origin"), request.headers.get("host")
        if request.method not in ("GET", "HEAD") and origen not in (None, f"{'https' if per_https(request) else 'http'}://{aqui}"):
            raise HTTPException(403, "origen no permès")

    def cal_entrar(request: Request):
        if request.scope["route"].path in SENSE_ENTRAR:
            return
        sessio = request.cookies.get(GALETA)
        request.state.usuari = bd.qui_es(resum_sessio(sessio)) if sessio else None
        if request.state.usuari is None:
            raise HTTPException(401, "cal entrar amb usuari i contrasenya")

    @asynccontextmanager
    async def vida(_app):
        treballador.engega()
        yield
        await run_in_threadpool(treballador.atura)

    app = FastAPI(title="Fauna del delta de l'Ebre", lifespan=vida, dependencies=[Depends(mateix_origen), Depends(cal_entrar)],
                  # La pàgina de proves carrega codi d'una altra web: només quan no s'obre a ningú més.
                  **({"docs_url": None, "redoc_url": None, "openapi_url": None} if nom_privat else {}))
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", *([nom_privat] if nom_privat else [])])

    @app.exception_handler(NoExisteix)
    async def no_existeix(_request, error):
        return JSONResponse({"detail": str(error)}, 404)

    @app.exception_handler(Conflicte)
    async def conflicte(_request, error):
        return JSONResponse({"detail": str(error)}, 409)

    # --- entrar i sortir (RF-20)

    @app.post("/api/entrada")
    def entra(entrada: Entrada, request: Request, resposta: Response):
        if not bd.usuaris():
            raise Conflicte("encara no hi ha cap usuari: a l'ordinador, crea'l amb scripts/usuaris.py")
        try:
            obert = porter.entra(entrada.usuari.strip(), entrada.clau)
        except MassaErrors as error:
            raise HTTPException(429, str(error), {"Retry-After": str(error.segons)}) from None
        if obert is None:
            raise HTTPException(401, "l'usuari o la contrasenya no són correctes")
        sessio, nom = obert
        # httponly: cap codi de la pàgina la pot llegir. strict: una altra web no la pot fer servir.
        resposta.set_cookie(GALETA, sessio, max_age=DIES * 24 * 3600, httponly=True, samesite="strict",
                            secure=per_https(request))
        return {"nom": nom}

    @app.get("/api/sessio")
    def qui_soc(request: Request):
        return {"nom": request.state.usuari}

    @app.post("/api/sortida", status_code=204)
    def surt(request: Request):
        bd.tanca_sessio(resum_sessio(request.cookies[GALETA]))
        resposta = Response(status_code=204)
        resposta.delete_cookie(GALETA, httponly=True, samesite="strict", secure=per_https(request))
        return resposta

    # --- catàleg i filtres

    @app.get("/api/cataleg")
    def cataleg():
        """El que cal per omplir formularis: tipus d'objecte, accions, espècies i veredictes."""
        return {"accions": {tipus: motor.accions(tipus) for tipus in TIPUS}, "regla": asdict(motor.Regla()),
                "especies": [{"especie": e, "nom": noms.get(e, ""), "vigilada": e in vigilats,
                              "grup": llista.get(e, {}).get("grup", "ocell"),
                              "recents": llista.get(e, {}).get("recents", 0),
                              "mesos": llista.get(e, {}).get("mesos", [0] * 12)} for e in especies],
                "altres_tipus": ALTRES_TIPUS, "veredictes": VEREDICTES,
                "extensions": sorted(EXTENSIONS | VIDEOS | AUDIOS)}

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
        filtres = llegeix_filtres(dades)
        try:
            motor.desa(nom, filtres)
        except (ValueError, TypeError) as error:
            raise HTTPException(422, str(error)) from None
        return asdict(filtres)

    # --- càmeres (RF-18)

    @app.get("/api/cameres")
    def totes_les_cameres():
        return bd.cameres()

    @app.post("/api/cameres", status_code=201)
    def nova_camera(nova: NovaCamera):
        return bd.camera(bd.crea_camera(nova.nom, llegeix_filtres(nova.filtres)))

    @app.get("/api/cameres/{id_camera}")
    def una_camera(id_camera: int):
        return bd.camera(id_camera)

    @app.patch("/api/cameres/{id_camera}")
    def canvia_camera(id_camera: int, canvi: CanviCamera):
        """Les anàlisis ja fetes no canvien (RF-14)."""
        bd.canvia_camera(id_camera, canvi.nom, None if canvi.filtres is None else llegeix_filtres(canvi.filtres))
        return bd.camera(id_camera)

    @app.delete("/api/cameres/{id_camera}", status_code=204)
    def esborra_camera(id_camera: int):
        """Les seves anàlisis es conserven."""
        bd.esborra_camera(id_camera)
        shutil.rmtree(treballador.carpeta_camera(id_camera), ignore_errors=True)
        return Response(status_code=204)

    @app.put("/api/cameres/{id_camera}/foto", status_code=202)
    async def puja_foto(id_camera: int, request: Request):
        """La foto del lloc, per dibuixar-hi zones i provar-hi regles. S'analitza a part: cal anar mirant la càmera."""
        numero = await run_in_threadpool(bd.espera_foto, id_camera)
        try:
            await desa_cos(request, treballador.cami_foto(id_camera, numero), MIDA_FOTO)
        except BaseException:
            bd.foto_fallada(id_camera, numero, "no s'ha rebut bé: torna-la a pujar")
            raise
        treballador.mira_camera(id_camera, numero)
        return bd.camera(id_camera)

    @app.get("/api/cameres/{id_camera}/foto")
    def foto_camera(id_camera: int):
        """L'última foto bona, amb les persones tapades."""
        nom = bd.camera(id_camera)["foto"]["versio"]
        if nom is None:
            raise NoExisteix("aquesta càmera encara no té foto")
        return fitxer_de(f"cameres/{id_camera}", nom)

    @app.post("/api/cameres/{id_camera}/prova")
    def prova_filtres(id_camera: int, dades: dict):
        """Què faria la càmera amb la seva foto: ara, i amb aquests filtres, que no es desen."""
        nous, mostra, camera = llegeix_filtres(dades), bd.mostra(id_camera), bd.camera(id_camera)
        if mostra is None:
            raise Conflicte("aquesta càmera encara no té cap foto per provar")
        abans, ara = (prova(mostra["objectes"], mostra["mida"], mostra["mes"], mostra["hora"], f, llista, vigilats)
                      for f in (motor.Filtres.de_dades(camera["filtres"]), nous))
        w, h = mostra["mida"]
        return {"objectes": [
            {"tipus": o["tipus"], "confianca": o["confianca"],
             "especie": o["propostes"][0][0] if o["propostes"] else None,
             "caixa": [o["caixa"][0] / w, o["caixa"][1] / h, o["caixa"][2] / w, o["caixa"][3] / h],
             "abans": a, "ara": b} for o, a, b in zip(mostra["objectes"], abans, ara)]}

    # --- anàlisis

    @app.get("/api/analisis")
    def totes_les_analisis(limit: Limit = 50, salta: Salta = 0):
        total, files = bd.analisis(limit, salta)
        return {"total": total, "analisis": files}

    @app.post("/api/analisis", status_code=201)
    def nova_analisi(nova: NovaAnalisi):
        """Primer es crea, després s'hi pugen els fitxers i al final es comença."""
        if nova.camera is None:
            nom_filtres, filtres = nova.filtres, filtres_desats(nova.filtres)
        else:
            camera = bd.camera(nova.camera)
            nom_filtres, filtres = camera["nom"], motor.Filtres.de_dades(camera["filtres"])
        return bd.analisi(bd.crea(nova.nom, nom_filtres, filtres, nova.data, nova.mes, nova.camera))

    @app.get("/api/analisis/{id_analisi}")
    def una_analisi(id_analisi: int):
        return bd.analisi(id_analisi)

    @app.put("/api/analisis/{id_analisi}/fitxers/{nom}", status_code=201)
    async def puja(id_analisi: int, nom: str, request: Request):
        """El cos de la petició és el fitxer, tal com és."""
        extensio = Path(nom).suffix.lower()
        if len(nom) > 200 or not nom.isprintable() or extensio not in EXTENSIONS | VIDEOS | AUDIOS:
            raise HTTPException(415, "només s'admeten fotos (jpg, png), vídeos (mp4, avi, mov, mkv) i gravacions "
                                     "(wav, mp3, m4a, aac, ogg, opus, flac)")
        if extensio not in EXTENSIONS:
            filtres = motor.Filtres.de_dades((await run_in_threadpool(bd.analisi, id_analisi))["filtres"])
            if extensio in VIDEOS and filtres.mira == motor.ANIMALS:
                raise HTTPException(415, "per mirar tots els animals només valen fotos i gravacions, no vídeos")
            if extensio in AUDIOS and not filtres.escolta():
                raise HTTPException(415, "aquesta càmera no escolta el so")
        numero = await run_in_threadpool(bd.afegeix_fitxer, id_analisi, nom)
        cami = cami_entrada(treballador.entrades, id_analisi, numero, nom)
        try:
            mida = await desa_cos(request, cami, MIDA_MAXIMA)
            await run_in_threadpool(bd.fitxer_rebut, id_analisi, numero)
        except BaseException:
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
    def objectes(analisi: int | None = None, camera: int | None = None, 
                 grup: Literal["avis", "cua", "repas"] | None = None, tipus: Literal[(*TIPUS, CANT)] | None = None, especie: str | None = None,
                 repassat: bool | None = None, limit: Limit = 50, salta: Salta = 0):
        """Per repassar: grup=repas i repassat=false."""
        total, files = bd.objectes(analisi, grup, tipus, especie, repassat, limit, salta, camera)
        return {"total": total, "objectes": files}

    @app.get("/api/objectes/{id_objecte}")
    def un_objecte(id_objecte: int):
        return bd.objecte(id_objecte)

    @app.get("/api/objectes/{id_objecte}/retall")
    def retall(id_objecte: int):
        return fitxer_de(*bd.retall(id_objecte))

    @app.get("/api/objectes/{id_objecte}/so")
    def so(id_objecte: int):
        """Els 3 segons on se sent més clar. Si hi parlava algú, no n'hi ha."""
        return fitxer_de(*bd.so(id_objecte))

    def judica(ids, resposta):
        """El que s'ha de desar de cada objecte amb una mateixa resposta. Si una no és vàlida, cap."""
        filtres, respostes, especie = {}, [], resposta.especie.strip()
        for objecte in map(bd.objecte, dict.fromkeys(ids)):
            if not objecte["te_retall"]:
                raise Conflicte("aquest objecte no s'ha de repassar")
            # Amb els filtres que es van fer servir, no amb els d'ara (RF-14).
            if objecte["analisi"] not in filtres:
                filtres[objecte["analisi"]] = motor.Filtres.de_dades(bd.analisi(objecte["analisi"])["filtres"])
            # En un grup, a qui ja tenia aquesta espècie no se'l corregeix: s'havia encertat.
            encert = resposta.veredicte == CORREGIDA and especie == objecte["proposada"]
            veredicte = CONFIRMADA if encert else resposta.veredicte
            try:
                respostes.append((objecte["id"], veredicte, *jutja(
                    objecte["proposada"], objecte["mes"], veredicte, especie, filtres[objecte["analisi"]], llista, vigilats)))
            except ValueError as error:
                raise HTTPException(422, str(error)) from None
        return respostes

    @app.put("/api/objectes/{id_objecte}/repas")
    def repassa(id_objecte: int, resposta: Resposta):
        bd.apunta(judica([id_objecte], resposta))
        return bd.objecte(id_objecte)

    @app.delete("/api/objectes/{id_objecte}/repas", status_code=204)
    def esborra_repas(id_objecte: int):
        bd.objecte(id_objecte)
        bd.apunta([(id_objecte, None, None, None)])
        return Response(status_code=204)

    @app.get("/api/repas")
    def per_repassar(analisi: int | None = None, camera: int | None = None,
                     limit: Annotated[int, Query(ge=0, le=200)] = 50, salta: Salta = 0):
        """El que falta per repassar, en casos: cada un és un objecte sol o un grup (RF-22). limit=0 només compta."""
        total, objectes, casos = bd.casos(analisi, camera, limit, salta)
        return {"total": total, "objectes": objectes, "casos": casos}

    @app.put("/api/repas", status_code=204)
    def repassa_molts(resposta: RespostaDeMolts):
        """La mateixa resposta per a tots aquests objectes, tot o res."""
        if resposta.veredicte is None:
            bd.apunta([(bd.objecte(i)["id"], None, None, None) for i in resposta.objectes])
        else:
            bd.apunta(judica(resposta.objectes, resposta))
        return Response(status_code=204)

    @app.get("/api/especies")
    def especies_vistes(des_de: date | None = None, fins_a: date | None = None):
        """Quines espècies s'han vist, quantes vegades i entre quines dates."""
        return bd.especies(des_de and str(des_de), fins_a and str(fins_a))

    # --- les pantalles

    @app.get("/{cami:path}", include_in_schema=False)
    def pantalla(cami: str):
        if cami == "api" or cami.startswith("api/"):
            raise HTTPException(404, "aquesta adreça no existeix")
        if web is None or not (web / "index.html").is_file():
            raise HTTPException(404, "les pantalles no estan construïdes: npm run build a la carpeta web")
        fitxer = (web / cami).resolve()
        if cami and fitxer.is_file() and fitxer.is_relative_to(web.resolve()):
            return FileResponse(fitxer)
        # Qualsevol altra adreça és una pantalla. Sense memòria cau: en actualitzar, s'ha de veure la nova.
        return FileResponse(web / "index.html", headers={"Cache-Control": "no-cache"})

    return app
