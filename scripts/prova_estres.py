"""Quants telèfons aguanta la prova en viu alhora, amb els models de veritat (RF-29 i RF-31).

Engega un altre servidor, amb una base de dades d'usar i llençar: no toca l'aplicació del propietari ni les seves dades. Cada telèfon
simulat és un client que demana com ho fa la pantalla (web/src/pantalles/Viu.tsx): un usuari té dues imatges en camí i un convidat una, i
si falla espera dos segons. Mentrestant es mira si la resta de l'aplicació encara respon, i si cadascú rep la resposta de la seva imatge.

Ús: .venv/Scripts/python -X utf8 scripts/prova_estres.py [--segons 10] [--nomes NOM ...]
Escriu resultats/prova_estres.json. Els telèfons no tenen xarxa pel mig: demanen més de pressa que els de veritat.
"""
import argparse
import asyncio
import io
import json
import secrets
import socket
import subprocess
import sys
import tempfile
import wave
from collections import Counter
from pathlib import Path
from statistics import median
from threading import Thread
from time import perf_counter

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))

COSTAT, COSTAT_FOTO, CADUCA, ESPERA = 1280, 4096, 20, 2  # com la pantalla: píxels, píxels, segons i segons
# nom: (usuaris, convidats, quants dels usuaris també escolten, quants fan una foto sencera rere l'altra)
PROVES = {
    "1 telèfon": (1, 0, 0, 0), "4 telèfons": (4, 0, 0, 0), "8 telèfons": (8, 0, 0, 0), "24 telèfons": (24, 0, 0, 0),
    "8 convidats": (0, 8, 0, 0), "16 convidats": (0, 16, 0, 0),
    "1 usuari i 8 convidats": (1, 8, 0, 0), "4 telèfons i 4 escoltant": (4, 0, 4, 0), "4 telèfons i 2 fent fotos": (4, 0, 0, 2),
}


def servidor(carpeta):
    """El procés del servidor. S'atura quan es tanca la seva entrada: si qui l'ha engegat mor, no queda res obert."""
    import uvicorn
    from fauna import api
    from fauna.analisi import Analitzador
    from fauna.avisos import carrega_noms
    from fauna.basedades import BaseDades
    from fauna.classificacio import carrega_classificacio
    from fauna.cua import Treballador
    from fauna.fitxes import carrega_fitxes
    from fauna.identificador import LLOCS, carrega_llistes
    from fauna.persones import SEGURETAT
    from fauna.usuaris import resum_clau, resum_sessio

    bd = BaseDades(carpeta / "resultats" / "fauna.db")
    sessions = []
    for i in range(max(usuaris for usuaris, *_ in PROVES.values())):  # un usuari per telèfon, i cap contrasenya per escriure
        bd.crea_usuari(f"Prova {i}", resum_clau(secrets.token_urlsafe(12)) if i == 0 else "scrypt$2$8$1$00$00")
        sessions.append(secrets.token_urlsafe(32))
        bd.obre_sessio(resum_sessio(sessions[-1]), bd.usuari(f"Prova {i}")["id"], 1)
    app = api.crea_app(bd, Treballador(bd, carpeta / "entrades", carpeta / "resultats", lambda: Analitzador(SEGURETAT)),
                       {lloc: carrega_llistes(lloc) for lloc in LLOCS}, carrega_noms(), carrega_classificacio(), fitxes=carrega_fitxes())
    port = socket.create_server(("127.0.0.1", 0))
    uvi = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))

    def espera_el_final():
        sys.stdin.read()
        uvi.should_exit = True

    Thread(target=espera_el_final, daemon=True).start()
    print(json.dumps({"adreca": f"http://127.0.0.1:{port.getsockname()[1]}", "galeta": api.GALETA, "sessions": sessions}), flush=True)
    uvi.run(sockets=[port])


def imatges():
    """{nom: JPEG}, d'espècies diferents, perquè es noti si algú rep la resposta d'un altre. I una de sencera, com la del telèfon."""
    from PIL import Image

    def en_jpeg(cami, costat):
        with Image.open(cami) as oberta:
            imatge = oberta.convert("RGB")
        escala = costat / max(imatge.size)
        fitxer = io.BytesIO()
        imatge.resize((round(imatge.width * escala), round(imatge.height * escala))).save(fitxer, "JPEG", quality=80)
        return fitxer.getvalue()

    fotos = [primera for carpeta in sorted((ARREL / "imatges").iterdir()) if carpeta.is_dir() and "_" in carpeta.name
             and (primera := next((f for f in sorted(carpeta.iterdir()) if f.suffix.lower() in (".jpg", ".jpeg")), None))]
    triades = [f for f in fotos[::max(1, len(fotos) // 24)] if f.parent.name != "videos_reals"][:24]
    return {f.parent.name: en_jpeg(f, COSTAT) for f in triades}, en_jpeg(triades[0], COSTAT_FOTO)


def so():
    """Cinc segons, com els que envia el micròfon. El que s'hi senti no importa: costa igual."""
    import numpy as np

    fitxer = io.BytesIO()
    with wave.open(fitxer, "wb") as sortida:
        sortida.setnchannels(1)
        sortida.setsampwidth(2)
        sortida.setframerate(32_000)
        sortida.writeframes((np.random.default_rng(1).normal(0, 1500, 5 * 32_000)).astype("<i2").tobytes())
    return fitxer.getvalue()


def que_hi_ha(resposta):
    """El que no pot canviar d'un cop a l'altre: què són i on són."""
    return [(o["nom"], o["especie"], [round(v, 2) for v in o["caixa"]]) for o in resposta["objectes"]]


def targeta():
    try:
        sortida = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=5).stdout
        return tuple(int(v) for v in sortida.splitlines()[0].split(","))
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return 0, 0


def percentil(valors, quin):
    ordenats = sorted(valors)
    return ordenats[min(len(ordenats) - 1, int(quin * len(ordenats)))] if ordenats else None


async def prova(httpx, adreca, galeta, sessions, convidats, fotos, sencera, gravacio, esperat, quants, segons):
    usuaris, n_convidats, escolten, fan_fotos = quants
    comenca, noms = perf_counter(), list(fotos)
    fi = comenca + segons
    codis, canviades, aparells, altres, memoria = Counter(), 0, [], {"so": [], "foto": []}, []
    limits = httpx.Limits(max_connections=None, max_keepalive_connections=None)

    async def demana(client, sessio, cami, cos=None):
        abans = perf_counter()
        try:
            resposta = await client.request("POST" if cos else "GET", cami, content=cos, headers={"Cookie": f"{galeta}={sessio}"})
            codi = resposta.status_code
        except httpx.TimeoutException:
            resposta, codi = None, "ha caducat"
        except httpx.HTTPError as error:
            resposta, codi = None, type(error).__name__
        return codi, resposta, perf_counter() - abans

    async def telefon(client, sessio, numero, fils):
        nonlocal canviades
        triguen = []
        aparells.append(triguen)
        estat = {"ultima": -1e9, "dura": 0.0, "torn": numero * 7}

        async def fil():
            nonlocal canviades
            while perf_counter() < fi:
                if (falta := estat["ultima"] + estat["dura"] / fils - perf_counter()) > 0.005:
                    await asyncio.sleep(falta)
                    continue
                estat["ultima"] = perf_counter()
                estat["torn"] += 1
                nom = noms[estat["torn"] % len(noms)]
                codi, resposta, dura = await demana(client, sessio, "/api/viu?animals=true", fotos[nom])
                codis[codi] += 1
                if codi == 200:
                    estat["dura"] = dura
                    triguen.append(dura)
                    canviades += que_hi_ha(resposta.json()) != esperat[nom]
                else:
                    await asyncio.sleep(ESPERA)
        await asyncio.gather(*(fil() for _ in range(fils)))

    async def repeteix(client, sessio, cami, cos, que, cada):
        while perf_counter() < fi:
            codi, _, dura = await demana(client, sessio, cami, cos)
            codis[codi if codi == 200 else f"{que}: {codi}"] += codi != 200
            altres[que].append(dura)
            await asyncio.sleep(max(0, cada - dura))

    async def la_resta(client):
        """Obrir una altra pantalla mentre els altres miren."""
        triga = []
        while perf_counter() < fi:
            codi, _, dura = await demana(client, sessions[0], "/api/colleccio")
            triga.append(dura if codi == 200 else CADUCA)
            await asyncio.sleep(0.5)
        return triga

    async def vigila():
        while perf_counter() < fi:
            memoria.append(await asyncio.to_thread(targeta))
            await asyncio.sleep(0.5)

    async with httpx.AsyncClient(base_url=adreca, timeout=CADUCA, limits=limits) as client, \
            httpx.AsyncClient(base_url=adreca, timeout=CADUCA, limits=limits) as foto_client:
        foto_client.timeout = 120
        feines = [telefon(client, sessions[i], i, 2) for i in range(usuaris)]
        feines += [telefon(client, convidats[i], i, 1) for i in range(n_convidats)]
        feines += [repeteix(client, sessions[i], "/api/viu/so", gravacio, "so", 3) for i in range(escolten)]
        feines += [repeteix(foto_client, sessions[i], "/api/viu?animals=true&detall=true", sencera, "foto", 0) for i in range(fan_fotos)]
        resta, *_ = await asyncio.gather(la_resta(client), vigila(), *feines)
    total = perf_counter() - comenca  # amb molta cua, les últimes respostes arriben força més tard que la fi
    totes = [d for a in aparells for d in a]
    ritmes = [len(a) / total for a in aparells]
    return {"imatges_per_segon": round(len(totes) / total, 1), "per_telefon": round(median(ritmes), 2), "el_que_menys": round(min(ritmes), 2),
            "espera_mediana": totes and round(median(totes), 2), "espera_p95": totes and round(percentil(totes, 0.95), 2),
            "codis": {str(codi): n for codi, n in codis.items() if n}, "respostes_canviades": canviades,
            "resta_mediana": round(median(resta), 3), "resta_pitjor": round(max(resta), 2),
            "so": altres["so"] and round(median(altres["so"]), 2), "foto": altres["foto"] and round(median(altres["foto"]), 2),
            "memoria_targeta": max(m for m, _ in memoria), "us_targeta": round(median(u for _, u in memoria))}


async def client(adreca, galeta, sessions, segons, quines):
    import httpx

    (fotos, sencera), gravacio = imatges(), so()
    async with httpx.AsyncClient(base_url=adreca, timeout=300) as un:
        async def entra(client, metode, cami, **opcions):
            resposta = await client.request(metode, cami, headers={"Cookie": f"{galeta}={sessions[0]}"}, **opcions)
            resposta.raise_for_status()
            return resposta
        abans, buida = perf_counter(), targeta()[0]
        await entra(un, "POST", "/api/viu?animals=true", content=next(iter(fotos.values())))
        print(f"models carregats en {perf_counter() - abans:.0f} s; targeta: {buida} MB abans, {targeta()[0]} MB després", flush=True)
        await entra(un, "POST", "/api/viu/so", content=gravacio)
        esperat = {nom: que_hi_ha((await entra(un, "POST", "/api/viu?animals=true", content=foto)).json()) for nom, foto in fotos.items()}
        segon_cop = {nom: que_hi_ha((await entra(un, "POST", "/api/viu?animals=true", content=foto)).json()) for nom, foto in fotos.items()}
        print(f"{len(fotos)} imatges; d'una en una, {sum(esperat[n] != segon_cop[n] for n in fotos)} canvien de resposta d'un cop a l'altre", flush=True)
        # Cada invitació deixa entrar deu aparells.
        convidats, codi = [], None
        for i in range(max(PROVES[nom][1] for nom in quines)):
            if i % 10 == 0:
                codi = (await entra(un, "POST", "/api/invitacions", json={"nom": f"Prova {i}", "dies": 1})).json()["codi"]
            async with httpx.AsyncClient(base_url=adreca) as nou:
                (await nou.post("/api/convidat", json={"codi": codi})).raise_for_status()
                convidats.append(nou.cookies[galeta])
    resultats = {}
    for nom in quines:
        resultats[nom] = await prova(httpx, adreca, galeta, sessions, convidats, fotos, sencera, gravacio, esperat, PROVES[nom], segons)
        print(f"{nom}: {json.dumps(resultats[nom], ensure_ascii=False)}", flush=True)
    return resultats


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--segons", type=int, default=10, help="quant dura cada prova")
    opcions.add_argument("--nomes", nargs="*", choices=PROVES, default=list(PROVES))
    opcions.add_argument("--servidor", type=Path, help=argparse.SUPPRESS)
    opcions = opcions.parse_args()
    if opcions.servidor:
        return servidor(opcions.servidor)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as carpeta:
        (Path(carpeta) / "resultats").mkdir()
        proces = subprocess.Popen([sys.executable, "-X", "utf8", __file__, "--servidor", carpeta], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                  encoding="utf-8")
        try:
            dades = json.loads(proces.stdout.readline())
            Thread(target=proces.stdout.read, daemon=True).start()
            resultats = asyncio.run(client(dades["adreca"], dades["galeta"], dades["sessions"], opcions.segons, opcions.nomes))
        finally:
            proces.stdin.close()
            try:
                proces.wait(60)
            except subprocess.TimeoutExpired:
                proces.kill()
    desti = ARREL / "resultats" / "prova_estres.json"
    desti.write_text(json.dumps(resultats, ensure_ascii=False, indent=1), encoding="utf-8")
    print(desti)


if __name__ == "__main__":
    main()
