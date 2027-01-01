"""L'API (RF-15): pujar fitxers, seguir les anàlisis, repassar i configurar càmeres i filtres.

Cal entrar amb usuari i contrasenya (RF-20) i només respon amb els noms que es diguin (RF-17).
La documentació, per provar-la al navegador, és a /docs.
"""
import asyncio
import base64
import io
import json
import shutil
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from secrets import token_urlsafe
from threading import Lock
from time import perf_counter
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import ClientDisconnect

from fauna import animals as detector_animals
from fauna import filtres as motor
from fauna import mapa, propis, ronda, viu
from fauna import so as oida
from fauna.analisi import prova
from fauna.basedades import CANCELLADA, DIES_COLLECCIO, EN_MARXA, PENDENT, PREPARANT, Conflicte, NoExisteix
from fauna.classificacio import CAMPS
from fauna.cua import cami_entrada
from fauna.detector import ANIMAL, TIPUS
from fauna.directe import Directe, valida
from fauna.fitxes import fitxer_foto, mida
from fauna.fotos import AUDIOS, EXTENSIONS, VIDEOS
from fauna.identificador import amplia
from fauna.proteccio import Proteccio, Text, fitxer_web, respon_web
from fauna.ptz import NoEsMou
from fauna.recorregut import Mirada
from fauna.repas import ALTRES_TIPUS, CONFIRMADA, CORREGIDA, VEREDICTES, jutja
from fauna.so import CANT
from fauna.telefon import Missatger, NoArriba, clau_publica
from fauna.telefon import valida as valida_telefon
from fauna.torns import Ple, Torns
from fauna.usuaris import DIES, MassaErrors, Porter, resum_sessio

MIDA_MAXIMA = 4 * 1024 ** 3  # 4 GB per fitxer
MIDA_FOTO = 50 * 1024 ** 2  # la foto d'una càmera
GALETA = "fauna_sessio"
GALETA_COLLECCIO = "fauna_colleccio"  # la d'un convidat: ha de durar més que la invitació
# Tota la resta demana haver entrat: una adreça nova queda tancada encara que ningú hi pensi.
SENSE_ENTRAR = {"/api/entrada", "/api/convidat", "/{cami:path}"}
# L'únic que pot fer un convidat (RF-31). El mateix: una adreça nova li queda tancada.
PER_CONVIDATS = {"/api/sessio", "/api/sortida", "/api/cataleg", "/api/viu", "/api/viu/so", "/api/fitxes/{especie}", "/api/fitxes/{especie}/foto",
                 "/api/propis", "/api/propis/{id_propi}/fotos", "/api/colleccio", "/api/colleccio/{especie}", "/api/colleccio/{especie}/foto"}
COSTAT_COLLECCIO = 640  # píxels de les fotos de la col·lecció: van a la base de dades
PENDENTS_CONVIDAT = 20  # quantes coses pot proposar una invitació abans que ningú se les miri (RF-36)
APARELLS = 10  # quants poden entrar amb una mateixa invitació
SENSE_CLASSIFICAR = dict.fromkeys(CAMPS[1:], "")
# Quants fan servir els models alhora a la prova en viu, i quants s'hi poden esperar (RF-57). Mentre un fa servir la targeta, els altres preparen la seva imatge.
MIREN, ESCOLTEN, ESPEREN = 3, 2, 60
Limit = Annotated[int, Query(ge=1, le=200)]
Salta = Annotated[int, Query(ge=0)]
DeZeroAU = Annotated[float, Query(ge=0, le=1)]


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


class Codi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    codi: str = Field(min_length=1, max_length=200)


class NovaInvitacio(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    dies: Literal[1, 7, 30]


class Resposta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    veredicte: Literal[VEREDICTES]
    especie: str = Field("", max_length=100, description="Només per a «corregida».")


class RespostaDeMolts(Resposta):
    objectes: list[int] = Field(min_length=1, max_length=5000)
    veredicte: Literal[VEREDICTES] | None = Field(description="null esborra la resposta que hi hagi.")


class Tria(BaseModel):
    objectes: list[int] = Field(min_length=1, max_length=5000)


NomCamera = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class NovaCamera(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: NomCamera
    filtres: dict = {}


class CanviCamera(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: NomCamera | None = None
    filtres: dict | None = None
    font: str | None = Field(None, max_length=500, description="L'adreça d'una càmera connectada. Buida, la treu.")
    directe: bool | None = None
    recorre: bool | None = Field(None, description="Que es mogui pel paisatge. Per aturar-la, directe: false.")


Graus = Annotated[float, Field(ge=-360, le=720)]
Inclinacio = Annotated[float, Field(ge=-90, le=90)]
Metres = Annotated[float, Field(ge=1, le=5000)]
Focal = Annotated[float, Field(ge=1, le=2000)]


class Moviment(BaseModel):
    """Una càmera que gira i fa zoom (RF-51): vegeu fauna/ronda.py."""
    model_config = ConfigDict(extra="forbid")
    adreca: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500, pattern=r"^[!-~]+$")]
    usuari: str = Field("", max_length=100)
    clau: str | None = Field(None, max_length=200, description="Si no es diu, es conserva la que hi havia.")
    alcada: float = Field(ge=1, le=300, description="Metres de la càmera al terra.")
    a_prop: Metres
    lluny: Metres
    des: Graus
    fins: Graus
    pan: tuple[Graus, Graus] = Field((-180, 180), description="A quants graus corresponen els dos topalls.")
    tilt: tuple[Inclinacio, Inclinacio] = (-90, 0)
    focal: tuple[Focal, Focal] = (4.8, 120)
    camp: float = Field(60.5, ge=5, le=150, description="Els graus que es veuen d'ample, sense zoom.")
    vetades: list[tuple[Graus, Inclinacio, Graus, Inclinacio]] = Field([], max_length=50)


class CapOn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pan: Graus
    tilt: Inclinacio
    focal: Focal


class Punt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lat: float
    lon: float
    zona: bool = Field(True, description="Desar-ne només la zona, i no el lloc exacte.")


NomPropi = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60, pattern=r"^[\w '’·()-]+$")]


class CanviPropi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nom: NomPropi
    cerca: str = Field("", max_length=60, description="El nom científic, o el nom en anglès si és un objecte. Buit si no se sap.")
    grup: str = Field("", max_length=20, description="Dels animals: ocell, mamífer…")
    descripcio: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    avisa: bool = False


class NouPropi(CanviPropi):
    mena: Literal[propis.MENES]


class NouTelefon(BaseModel):
    model_config = ConfigDict(extra="forbid")
    adreca: str = Field(max_length=1000)
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)
    nom: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


MIDA_VIU, COSTAT_VIU, SEGONS_VIU = 4_000_000, 1920, 15
MIDA_FOTO, COSTAT_FOTO, SEGONS_FOTO = 12_000_000, 4096, 60  # una foto sencera d'un telèfon, també amb dades mòbils (RF-56)
COSTAT_MOVIMENT = 1280  # la imatge que s'ensenya mentre es mou una càmera a mà
MIDA_SO_VIU = 1_000_000  # deu segons del que grava un telèfon


def nom_video(numero):
    return f"{numero:05d}_video.mp4"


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


def crea_app(bd, treballador, llistes, noms=None, classificacio=None, web=None, nom_privat=None, fitxes=None):
    """llistes: {lloc: identificador.Llistes}. noms: {espècie: nom en català}. classificacio: carrega_classificacio(). fitxes: carrega_fitxes(). web: la carpeta amb les pantalles ja construïdes, si n'hi ha.

    nom_privat: el nom d'aquest ordinador a la xarxa privada. S'hi arriba sempre per HTTPS.
    """
    noms, classificacio, fitxes = dict(noms or {}), classificacio or {}, fitxes or {}
    de_base, fotos_propies = llistes, treballador.resultats / "propis"
    porter, directe = Porter(bd), Directe(bd, treballador)
    miren, escolten = Torns(MIREN, ESPEREN), Torns(ESCOLTEN, ESPEREN)
    missatger, mou_se_una = Missatger(bd, noms), Lock()
    treballador.avisa, directe.avisa = missatger.analisi_feta, missatger.camera_canvia

    def llegeix_propis():
        """Posa els animals afegits a les llistes i als noms que fa servir tota l'aplicació."""
        nonlocal llistes
        acceptats = bd.propis(acceptats=True)
        noms.update({p["cerca"]: p["nom"] for p in acceptats if p["cerca"] and p["mena"] != propis.OBJECTE})
        llistes = amplia(de_base, acceptats)

    llegeix_propis()
    cataleg_fet = (None, None)  # les llistes amb què es va fer, i el text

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
        request.state.convidat = False
        if request.state.usuari is None and sessio and (nom := bd.quin_convidat(resum_sessio(sessio))):
            request.state.usuari, request.state.convidat = nom, True
            if request.scope["route"].path not in PER_CONVIDATS:
                raise HTTPException(403, "els convidats només poden fer la prova en viu")
        if request.state.usuari is None:
            raise HTTPException(401, "cal entrar amb usuari i contrasenya")

    @asynccontextmanager
    async def vida(_app):
        missatger.engega()
        treballador.engega()
        directe.engega()
        yield
        await run_in_threadpool(directe.atura)
        await run_in_threadpool(treballador.atura)
        await run_in_threadpool(missatger.atura)

    app = FastAPI(title="Fauna del delta de l'Ebre", lifespan=vida, dependencies=[Depends(mateix_origen), Depends(cal_entrar)],
                  # La pàgina de proves carrega codi d'una altra web: només quan no s'obre a ningú més.
                  **({"docs_url": None, "redoc_url": None, "openapi_url": None} if nom_privat else {}))
    app.state.missatger = missatger
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", *([nom_privat] if nom_privat else [])])
    app.add_middleware(Proteccio)

    @app.exception_handler(NoExisteix)
    async def no_existeix(_request, error):
        return JSONResponse({"detail": str(error)}, 404)

    @app.exception_handler(Conflicte)
    async def conflicte(_request, error):
        return JSONResponse({"detail": str(error)}, 409)

    @app.exception_handler(ClientDisconnect)
    async def s_ha_tallat(_request, _error):
        # Passa sovint amb poca cobertura (RF-52), i no és cap avaria. Ja no hi ha ningú per llegir la resposta.
        return JSONResponse({"detail": "la connexió s'ha tallat a mitges"}, 400)

    # --- entrar i sortir (RF-20)

    @app.post("/api/entrada")
    def entra(entrada: Entrada, request: Request, resposta: Response):
        if not bd.usuaris():
            raise Conflicte("encara no hi ha cap usuari: a l'ordinador, crea'l amb scripts/usuaris.py")
        try:
            obert = porter.entra(entrada.usuari.strip(), entrada.clau, request.client.host if request.client else "")
        except MassaErrors as error:
            raise HTTPException(429, str(error), {"Retry-After": str(error.segons)}) from None
        if obert is None:
            raise HTTPException(401, "l'usuari o la contrasenya no són correctes")
        sessio, nom = obert
        dona_galeta(request, resposta, sessio, DIES * 24 * 3600)
        return {"nom": nom, "convidat": False}

    def dona_galeta(request, resposta, valor, segons, nom=GALETA):
        # httponly: cap codi de la pàgina la pot llegir. strict: una altra web no la pot fer servir.
        resposta.set_cookie(nom, valor, max_age=segons, httponly=True, samesite="strict", secure=per_https(request))

    @app.get("/api/sessio")
    def qui_soc(request: Request):
        return {"nom": request.state.usuari, "convidat": request.state.convidat}

    @app.post("/api/sortida", status_code=204)
    def surt(request: Request):
        bd.tanca_sessio(resum_sessio(request.cookies[GALETA]))
        resposta = Response(status_code=204)
        resposta.delete_cookie(GALETA, httponly=True, samesite="strict", secure=per_https(request))
        return resposta

    # --- convidats (RF-31)

    @app.post("/api/convidat")
    def entra_convidat(entrada: Codi, request: Request, resposta: Response):
        """Amb el codi d'un enllaç. És a l'atzar i llarg: no cal frenar qui en provi."""
        sessio = token_urlsafe(32)
        obert = bd.entra_convidat(resum_sessio(entrada.codi), resum_sessio(sessio), APARELLS)
        if obert is None:
            raise HTTPException(404, "aquesta invitació ha caducat o l'han tret")
        nom, segons = obert
        dona_galeta(request, resposta, sessio, segons)
        if (seva := request.cookies.get(GALETA_COLLECCIO)) and bd.torna_convidat(resum_sessio(seva)):
            dona_galeta(request, resposta, seva, DIES_COLLECCIO * 24 * 3600, GALETA_COLLECCIO)
        return {"nom": nom, "convidat": True}

    @app.get("/api/invitacions")
    def les_invitacions():
        """adreca: on han d'entrar els convidats, si s'hi pot arribar des de fora d'aquest ordinador."""
        return {"adreca": nom_privat and f"https://{nom_privat}", "aparells": APARELLS, "invitacions": bd.invitacions()}

    @app.post("/api/invitacions", status_code=201)
    def convida(nova: NovaInvitacio):
        """El codi només es diu ara: aquí en queda el resum."""
        codi = token_urlsafe(32)
        return {"id": bd.convida(nova.nom, resum_sessio(codi), nova.dies), "codi": codi}

    @app.delete("/api/invitacions/{id_invitacio}", status_code=204)
    def treu_invitacio(id_invitacio: int):
        bd.treu_invitacio(id_invitacio)
        return Response(status_code=204)

    # --- avisos al telèfon (RF-27)

    def telefon_de(request, id_telefon):
        for aparell in bd.telefons(request.state.usuari):
            if aparell["id"] == id_telefon:
                return aparell
        raise NoExisteix("aquest aparell ja no rep avisos")

    @app.get("/api/telefons")
    def els_meus_telefons(request: Request):
        """clau: la que necessita el navegador per apuntar-s'hi."""
        camps = ("id", "nom", "adreca", "creat", "avisat", "error")
        return {"clau": clau_publica(missatger.clau()),
                "telefons": [{c: t[c] for c in camps} for t in bd.telefons(request.state.usuari)]}

    @app.post("/api/telefons", status_code=201)
    def apunta_telefon(nou: NouTelefon, request: Request):
        try:
            valida_telefon(nou.adreca, nou.p256dh, nou.auth)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        return {"id": bd.afegeix_telefon(request.state.usuari, nou.adreca, nou.p256dh, nou.auth, nou.nom)}

    @app.post("/api/telefons/{id_telefon}/prova", status_code=204)
    def prova_telefon(id_telefon: int, request: Request):
        try:
            missatger.envia(telefon_de(request, id_telefon), {
                "titol": "Els avisos funcionen", "text": "Així t'arribarà quan surti una espècie que avisa.",
                "cami": "/repas", "etiqueta": "prova"})
        except NoArriba as error:
            raise HTTPException(502, str(error)) from None
        return Response(status_code=204)

    @app.delete("/api/telefons/{id_telefon}", status_code=204)
    def treu_telefon(id_telefon: int, request: Request):
        bd.treu_telefon(telefon_de(request, id_telefon)["id"])
        return Response(status_code=204)

    # --- catàleg i filtres

    @app.get("/api/cataleg")
    def cataleg(request: Request):
        """El que cal per omplir formularis: tipus d'objecte, accions, espècies (també de plantes) i veredictes."""
        nonlocal cataleg_fet
        ara, (abans, text) = llistes, cataleg_fet  # llegeix_propis() en fa unes de noves cada cop
        if abans is not ara:
            text = Text(json.dumps(fes_cataleg(ara), ensure_ascii=False, separators=(",", ":")).encode(), "application/json")
            cataleg_fet = ara, text
        return text.respon(request, "private, no-cache")  # es pregunta cada cop, i si no ha canviat no es torna a enviar

    def fes_cataleg(llistes):
        primer = llistes[motor.EBRE]  # els noms i els grups són els mateixos a tots els llocs
        return {"accions": {tipus: motor.accions(tipus) for tipus in TIPUS}, "regla": asdict(motor.Regla()),
                "especies": [{"especie": e, "nom": noms.get(e, ""), "grup": primer.llista.get(e, {}).get("grup", "ocell"),
                              **classificacio.get(e, SENSE_CLASSIFICAR), "propi": primer.llista.get(e, {}).get("propi"), "fitxa": e in fitxes, "mida": mida(fitxes.get(e, {}).get("pes")),
                              "llocs": {lloc: {"vigilada": e in ll.vigilats, "recents": ll.llista.get(e, {}).get("recents", 0),
                                               "mesos": ll.llista.get(e, {}).get("mesos", [0] * 12)} for lloc, ll in llistes.items()}}
                             for e in [*primer.ocells, *primer.altres, *primer.plantes]],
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

    # --- prova en viu (RF-29)

    @app.post("/api/viu")
    async def en_viu(request: Request, animals: bool = False, coses: Literal["tot", "propis", *viu.grups()] | None = None, camera: int | None = None,
                     detall: bool = False):
        """Què es veu en una imatge i, si es diu una càmera, què en farien ara les seves regles. No se'n desa res. detall: és una foto."""
        if request.state.convidat:
            if camera is not None or coses == "tot":
                raise HTTPException(403, "els convidats no poden fer servir les càmeres ni buscar totes les coses alhora")
        return await mira_en_viu(request, animals, coses, camera, detall)

    @app.post("/api/viu/so")
    async def en_viu_so(request: Request):
        """Quins animals se senten en uns segons de so, en un WAV d'un canal i 16 bits (RF-48). No se'n desa res.

        «trossos»: una llista per cada 3 segons, començant cada segon, amb l'espècie i la seguretat. Qui ho ensenya les va sumant.
        """
        if not oida.hi_es():
            raise Conflicte("falta el model per escoltar: el README diu com baixar-lo")
        dades = await rep_cos(request, MIDA_SO_VIU, "el so")

        def escolta():
            tros = oida.del_telefon(dades)
            analitzador = treballador.models()
            return analitzador.escolta_en_viu(tros), analitzador.jutgen(motor.Filtres())[1]

        try:
            trossos, vigilats = await quan_li_toqui(request, escolten, escolta)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        return {"trossos": [list(tros.items()) for tros in trossos], "vigilades": sorted({nom for tros in trossos for nom in tros} & vigilats)}

    async def quan_li_toqui(request, torns, feina):
        """Fa la feina quan queda un lloc. Si mentre s'esperava qui la demanava se n'ha anat, no es fa: ningú en llegiria la resposta."""
        try:
            async with torns.torn(request.state.convidat):
                if await request.is_disconnected():
                    raise ClientDisconnect
                return await run_in_threadpool(feina)
        except Ple:
            raise HTTPException(429, "ara hi ha massa gent alhora") from None

    async def rep_cos(request, maxim, que, segons=SEGONS_VIU):
        """El que envia el navegador, a la memòria i sense desar-ho enlloc."""
        dades = bytearray()
        try:
            async with asyncio.timeout(segons):  # qui l'enviés a poc a poc ocuparia el lloc d'un altre
                async for tros in request.stream():
                    dades += tros
                    if len(dades) > maxim:
                        raise HTTPException(413, f"{que} és massa gran")
        except TimeoutError:
            raise HTTPException(408, f"{que} ha trigat massa a arribar") from None
        return dades

    async def rep_imatge(request, foto=True):
        """foto: pot ser sencera, com surt del telèfon, i no només una imatge del vídeo."""
        mida, costat, segons = (MIDA_FOTO, COSTAT_FOTO, SEGONS_FOTO) if foto else (MIDA_VIU, COSTAT_VIU, SEGONS_VIU)
        dades = await rep_cos(request, mida, "la imatge", segons)

        def obre():
            try:
                with Image.open(io.BytesIO(dades), formats=("JPEG", "WEBP")) as rebuda:
                    if max(rebuda.size) > costat:
                        raise HTTPException(413, "la imatge és massa gran")
                    return rebuda.convert("RGB")
            except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
                raise HTTPException(422, "no és una imatge") from None

        return await run_in_threadpool(obre)

    async def mira_en_viu(request, animals, coses, camera, detall):
        imatge = await rep_imatge(request, detall)

        def mira():
            filtres = None if camera is None else motor.Filtres.de_dades(bd.camera(camera)["filtres"])
            if filtres and filtres.mira == motor.ANIMALS and not detector_animals.hi_es():
                raise Conflicte("aquesta càmera mira tots els animals, i el seu detector no hi és: mira el README")
            return viu.mira(treballador.models(), imatge, animals and detector_animals.hi_es(), filtres, datetime.now(),
                            coses if detector_animals.hi_es() else None, propis.per_buscar(bd.propis(acceptats=True)) if coses else None, detall)

        abans = perf_counter()  # també el que s'espera: si no, la pantalla es pensaria que la xarxa va lenta
        objectes = await quan_li_toqui(request, miren, mira)
        return {"objectes": objectes, "ms": round(1000 * (perf_counter() - abans))}

    # --- les fitxes (RF-35)

    def una_fitxa(especie):
        if especie not in fitxes:
            raise NoExisteix("d'aquesta espècie encara no hi ha fitxa")
        return fitxes[especie]

    @app.get("/api/fitxes/{especie}")
    def fitxa(especie: str):
        """El que se'n diu, i d'on surt. foto: si la tenim baixada."""
        seva = una_fitxa(especie)
        return {**seva, "foto": bool(seva["foto"]) and fitxer_foto(especie).is_file()}

    @app.get("/api/fitxes/{especie}/foto")
    def foto_de_la_fitxa(especie: str):
        una_fitxa(especie)  # només noms que ja tenim: no es busca al disc el que digui ningú
        fitxer = fitxer_foto(especie)
        if not fitxer.is_file():
            raise NoExisteix("la foto encara no s'ha baixat")
        return FileResponse(fitxer, headers={"Cache-Control": "private, max-age=86400"})

    # --- afegir animals, plantes i objectes (RF-36)

    def endreca(dades, mena, id_propi=None):
        """Els camps a punt de desar. Un error si no serveixen o si l'aplicació ja ho coneix."""
        try:
            grup, cerca = propis.endreca(mena, dades.grup, dades.cerca)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        if ja := propis.ja_es_coneix(mena, dades.nom, cerca, de_base, noms):
            raise Conflicte(f"l'aplicació ja el coneix: és «{ja}»")
        return {"nom": dades.nom, "cerca": cerca, "grup": grup, "descripcio": dades.descripcio, "avisa": dades.avisa and mena == ANIMAL}

    def han_canviat():
        llegeix_propis()
        treballador.canvien_els_propis()

    @app.get("/api/propis")
    def els_propis(request: Request):
        if request.state.convidat:
            raise HTTPException(403, "els convidats només poden proposar coses noves")
        return {"propis": bd.propis(), "grups": propis.GRUPS}

    @app.post("/api/propis", status_code=201)
    def afegeix_propi(nou: NouPropi, request: Request):
        """El que proposa un convidat no es busca fins que un usuari l'accepta."""
        convidat, camps = request.state.convidat, endreca(nou, nou.mena)
        if convidat:
            camps["avisa"] = False
        id_propi = bd.afegeix_propi(nou.mena, **camps, acceptat=not convidat, qui=request.state.usuari,
                                    maxim_pendents=PENDENTS_CONVIDAT if convidat else None)
        if not convidat:
            han_canviat()
        return {"id": id_propi, "acceptat": not convidat}

    @app.patch("/api/propis/{id_propi}", status_code=204)
    def canvia_propi(id_propi: int, canvi: CanviPropi):
        bd.canvia_propi(id_propi, **endreca(canvi, bd.propi(id_propi)["mena"]))
        han_canviat()
        return Response(status_code=204)

    @app.delete("/api/propis/{id_propi}", status_code=204)
    def esborra_propi(id_propi: int):
        fotos = bd.propi(id_propi)["fotos"]
        bd.esborra_propi(id_propi)
        for foto in fotos:
            (fotos_propies / f"{foto}.jpg").unlink(missing_ok=True)
        han_canviat()
        return Response(status_code=204)

    @app.post("/api/propis/{id_propi}/fotos", status_code=201)
    async def afegeix_foto_propia(id_propi: int, request: Request, x1: DeZeroAU, y1: DeZeroAU, x2: DeZeroAU, y2: DeZeroAU):
        """S'envia la imatge sencera, per poder-hi trobar la gent, i només se'n desa el tros de la caixa."""
        propi = await run_in_threadpool(bd.propi, id_propi)
        if request.state.convidat and (propi["acceptat"] or propi["qui"] != request.state.usuari):
            raise HTTPException(403, "només hi pot afegir fotos qui ho ha proposat")
        imatge = await rep_imatge(request)

        def desa():
            id_foto = bd.afegeix_foto_propia(id_propi, propis.FOTOS_MAXIM)
            try:
                propis.desa_foto(imatge, (x1, y1, x2, y2), treballador.models().detector, fotos_propies / f"{id_foto}.jpg")
            except BaseException as error:
                bd.esborra_foto_propia(id_foto)
                if isinstance(error, ValueError):
                    raise HTTPException(422, str(error)) from None
                raise
            return {"id": id_foto}

        return await run_in_threadpool(desa)

    @app.get("/api/propis/fotos/{id_foto}")
    def foto_propia(id_foto: int):
        fitxer = fotos_propies / f"{id_foto}.jpg"
        if not fitxer.is_file():
            raise NoExisteix("aquesta foto ja no hi és")
        return FileResponse(fitxer)

    # --- la col·lecció de cadascú (RF-37). És només seva: no compta com a observació ni avisa ningú.

    def amo(request):
        """De qui és. Molts convidats entren amb un mateix enllaç: a cada un el distingeix el seu navegador."""
        if request.state.convidat:
            return "convidat", resum_sessio(request.cookies.get(GALETA_COLLECCIO, ""))
        return "usuari", request.state.usuari

    @app.get("/api/colleccio")
    def la_meva_colleccio(request: Request):
        return bd.colleccio(amo(request))

    @app.delete("/api/colleccio", status_code=204)
    def esborra_colleccio(request: Request):
        bd.esborra_colleccio(amo(request))
        return Response(status_code=204)

    @app.put("/api/colleccio/{especie}", status_code=204)
    def apunta_vist(especie: str, request: Request):
        if all(especie not in noms_de for noms_de in llistes[motor.EBRE][2:]):  # ocells, altres animals i plantes
            raise NoExisteix("no coneixem aquesta espècie")
        resposta, seu = Response(status_code=204), amo(request)
        if request.state.convidat:
            clau = request.cookies.get(GALETA_COLLECCIO) or token_urlsafe(32)  # fins ara no li calia cap clau
            dona_galeta(request, resposta, clau, DIES_COLLECCIO * 24 * 3600, GALETA_COLLECCIO)
            seu = "convidat", resum_sessio(clau)
        bd.apunta_vist(seu, especie)
        return resposta

    @app.delete("/api/colleccio/{especie}", status_code=204)
    def treu_vist(especie: str, request: Request):
        bd.treu_vist(amo(request), especie)
        return Response(status_code=204)

    @app.put("/api/colleccio/{especie}/foto", status_code=204)
    async def desa_foto_vist(especie: str, request: Request, x1: DeZeroAU, y1: DeZeroAU, x2: DeZeroAU, y2: DeZeroAU):
        """Com les fotos del que s'afegeix: s'envia la imatge sencera i només se'n desa el tros de l'animal."""
        imatge = await rep_imatge(request)

        def desa():
            try:
                foto = propis.retalla(imatge, (x1, y1, x2, y2), treballador.models().detector, COSTAT_COLLECCIO)
            except ValueError as error:
                raise HTTPException(422, str(error)) from None
            bd.desa_foto_vist(amo(request), especie, foto)

        await run_in_threadpool(desa)
        return Response(status_code=204)

    @app.get("/api/colleccio/{especie}/foto")
    def foto_vist(especie: str, request: Request):
        return Response(bd.foto_vist(amo(request), especie), media_type="image/jpeg",
                        headers={"Cache-Control": "no-store"})  # la mateixa adreça és una altra foto per a cada persona

    # --- càmeres (RF-18)

    def amb_connexio(camera):
        return {**camera, "connexio": directe.estat(camera["id"])}

    @app.get("/api/cameres")
    def totes_les_cameres():
        return [amb_connexio(c) for c in bd.cameres()]

    @app.post("/api/cameres", status_code=201)
    def nova_camera(nova: NovaCamera):
        return amb_connexio(bd.camera(bd.crea_camera(nova.nom, llegeix_filtres(nova.filtres))))

    @app.get("/api/cameres/{id_camera}")
    def una_camera(id_camera: int):
        return amb_connexio(bd.camera(id_camera))

    @app.patch("/api/cameres/{id_camera}")
    def canvia_camera(id_camera: int, canvi: CanviCamera):
        """Les anàlisis ja fetes no canvien (RF-14)."""
        try:
            font = canvi.font and valida(canvi.font)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        bd.canvia_camera(id_camera, canvi.nom, None if canvi.filtres is None else llegeix_filtres(canvi.filtres), font,
                         canvi.directe, canvi.recorre)
        directe.sincronitza()
        return amb_connexio(bd.camera(id_camera))

    @app.put("/api/cameres/{id_camera}/moviment")
    def posa_moviment(id_camera: int, nou: Moviment):
        """Com es mou (RF-51). Desar-ho no la fa moure: per engegar-la, recorre."""
        dades, (_, abans) = nou.model_dump(), bd.connexio(id_camera)
        if dades["clau"] is None:
            # La que hi havia no s'ha d'enviar mai a una altra adreça.
            if abans and abans["clau"] and (abans["adreca"], abans["usuari"]) != (nou.adreca, nou.usuari):
                raise HTTPException(422, "has canviat l'adreça o l'usuari: torna a escriure la contrasenya")
            dades["clau"] = abans["clau"] if abans else ""
        try:
            ronda.valida(dades)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        bd.posa_moviment(id_camera, dades)
        directe.sincronitza()
        return amb_connexio(bd.camera(id_camera))

    @app.delete("/api/cameres/{id_camera}/moviment", status_code=204)
    def treu_moviment(id_camera: int):
        bd.posa_moviment(id_camera, None)
        directe.sincronitza()
        return Response(status_code=204)

    @app.post("/api/cameres/{id_camera}/moviment/mira")
    def mou_a_ma(id_camera: int, on: CapOn | None = None):
        """La mou, o només mira on és, i n'ensenya la imatge. No es desa ni es tapa: és per preparar-la, i els convidats no hi arriben."""
        font, moviment = bd.connexio(id_camera)
        if not font or not moviment:
            raise Conflicte("primer calen l'adreça del vídeo i la del moviment")
        if bd.camera(id_camera)["recorre"]:
            raise Conflicte("ara recorre el paisatge: atura-la abans de moure-la")
        if not mou_se_una.acquire(blocking=False):
            raise Conflicte("ja s'està movent: espera que acabi")
        try:
            imatge, mirada, tros = ronda.mou_a_ma(font, moviment, on and Mirada(**on.model_dump()), treballador.plega)
        except NoEsMou as error:
            raise Conflicte(str(error)) from None
        finally:
            mou_se_una.release()
        imatge.thumbnail((COSTAT_MOVIMENT, COSTAT_MOVIMENT))
        imatge.save(sortida := io.BytesIO(), "JPEG", quality=80)
        return {**{k: round(v, 3) for k, v in asdict(mirada).items()}, "tros": [round(g, 3) for g in tros],
                "imatge": "data:image/jpeg;base64," + base64.b64encode(sortida.getvalue()).decode()}

    @app.delete("/api/cameres/{id_camera}", status_code=204)
    def esborra_camera(id_camera: int):
        """Les seves anàlisis es conserven."""
        bd.esborra_camera(id_camera)
        directe.sincronitza()
        shutil.rmtree(treballador.carpeta_camera(id_camera), ignore_errors=True)
        return Response(status_code=204)

    @app.put("/api/cameres/{id_camera}/punt", status_code=204)
    def posa_punt(id_camera: int, nou: Punt):
        """On és al mapa (RF-50)."""
        try:
            bd.posa_punt(id_camera, mapa.punt(nou.lat, nou.lon, nou.zona))
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        return Response(status_code=204)

    @app.delete("/api/cameres/{id_camera}/punt", status_code=204)
    def treu_punt(id_camera: int):
        bd.posa_punt(id_camera, None)
        return Response(status_code=204)

    @app.get("/api/mapa")
    def punts_del_mapa(dies: int = mapa.SETMANA):
        """Els punts amb càmera i què s'hi ha vist. Els convidats no hi arriben: vegeu fauna/mapa.py."""
        if dies not in mapa.PERIODES:
            raise HTTPException(422, f"dies ha de ser un de {mapa.PERIODES}")
        vistes = bd.vistes_als_punts(mapa.des_de(dies))
        return [{"id": c["id"], "nom": c["nom"], "punt": c["punt"], "connexio": (directe.estat(c["id"]) or {}).get("estat"),
                 "especies": mapa.ensenya(vistes.get(c["id"], []), fitxes, dies)} for c in bd.cameres() if c["punt"]]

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
        return amb_connexio(bd.camera(id_camera))

    @app.post("/api/cameres/{id_camera}/foto/directe", status_code=204)
    def foto_en_directe(id_camera: int):
        """La foto del lloc es farà amb la primera imatge que es gravi a partir d'ara."""
        bd.camera(id_camera)
        if not directe.demana_foto(id_camera):
            raise Conflicte("aquesta càmera no està en directe")
        return Response(status_code=204)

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
        abans, ara = (prova(mostra["objectes"], mostra["mida"], mostra["mes"], mostra["hora"], f, *llistes[f.lloc][:2])
                      for f in (motor.Filtres.de_dades(camera["filtres"]), nous))
        w, h = mostra["mida"]
        return {"objectes": [
            {"tipus": o["tipus"], "confianca": o["confianca"],
             "especie": o["propostes"][0][0] if o["propostes"] else None,
             "caixa": [o["caixa"][0] / w, o["caixa"][1] / h, o["caixa"][2] / w, o["caixa"][3] / h],
             "abans": a, "ara": b} for o, a, b in zip(mostra["objectes"], abans, ara)]}

    # --- anàlisis

    @app.get("/api/analisis")
    def totes_les_analisis(limit: Limit = 50, salta: Salta = 0, directe: bool = False):
        """directe: les de les càmeres connectades, que només es guarden si s'hi ha trobat alguna cosa."""
        total, files = bd.analisis(limit, salta, directe)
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
        analisi, carpeta = bd.analisi(id_analisi), bd.carpeta(id_analisi)
        for fitxer in analisi["fitxers"]:  # d'una càmera en directe, el vídeo no es guarda sempre
            fitxer["te_video"] = carpeta is not None and (treballador.resultats / carpeta / nom_video(fitxer["numero"])).is_file()
        return analisi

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

    @app.delete("/api/analisis/{id_analisi}", status_code=204)
    def elimina_analisi(id_analisi: int):
        """Amb tot el que s'hi va trobar. Si encara s'està fent, primer s'ha de cancel·lar."""
        treballador.elimina_analisi(id_analisi)
        return Response(status_code=204)

    @app.get("/api/analisis/{id_analisi}/videos/{numero}")
    def video(id_analisi: int, numero: int):
        """El vídeo amb les caixes dibuixades i les persones tapades."""
        return fitxer_de(bd.carpeta(id_analisi), nom_video(numero))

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
                 repassat: bool | None = None, limit: Limit = 50, salta: Salta = 0, vistes: bool = False):
        """Per repassar: grup=repas i repassat=false. vistes: només els que compten a /api/especies."""
        total, files = bd.objectes(analisi, grup, tipus, especie, repassat, limit, salta, camera, vistes)
        return {"total": total, "objectes": files}

    @app.post("/api/objectes/elimina", status_code=204)
    def elimina_objectes(tria: Tria):
        """Els que l'usuari no vol: deixen de comptar i se n'esborra el retall. No es pot desfer."""
        treballador.elimina(tria.objectes)
        return Response(status_code=204)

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
            seus = filtres[objecte["analisi"]]
            # En un grup, a qui ja tenia aquesta espècie no se'l corregeix: s'havia encertat.
            encert = resposta.veredicte == CORREGIDA and especie == objecte["proposada"]
            veredicte = CONFIRMADA if encert else resposta.veredicte
            try:
                respostes.append((objecte["id"], veredicte, *jutja(
                    objecte["proposada"], objecte["mes"], veredicte, especie, seus, *llistes[seus.lloc][:2])))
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

    @app.get("/api/repas/encerts")
    def encerts(analisi: int | None = None, camera: int | None = None):
        """Què ha encertat el sistema, segons el que ja han repassat les persones."""
        return bd.encerts(analisi, camera)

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
    def pantalla(cami: str, request: Request):
        if cami == "api" or cami.startswith("api/"):
            raise HTTPException(404, "aquesta adreça no existeix")
        if web is None or not (web / "index.html").is_file():
            raise HTTPException(404, "les pantalles no estan construïdes: npm run build a la carpeta web")
        if fitxer := fitxer_web(web, cami):
            return respon_web(request, fitxer, cami)
        # Qualsevol altra adreça és una pantalla. Sense memòria cau: en actualitzar, s'ha de veure la nova.
        return FileResponse(web / "index.html", headers={"Cache-Control": "no-cache"})

    return app
