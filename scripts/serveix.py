"""Engega l'aplicació: les pantalles, l'API i la cua d'anàlisis. Només escolta dins d'aquest ordinador.

Ús: .venv/Scripts/python scripts/serveix.py [--port 8770] [--telefon]
S'obre a http://localhost:8770 i demana usuari i contrasenya: es creen amb scripts/usuaris.py. La documentació
de l'API és a http://localhost:8770/docs, si no s'obre al telèfon. Per al telèfon: docs/telefon.md
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import uvicorn

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.analisi import Analitzador  # noqa: E402
from fauna.api import crea_app  # noqa: E402
from fauna.avisos import carrega_noms  # noqa: E402
from fauna.basedades import BaseDades  # noqa: E402
from fauna.classificacio import carrega_classificacio  # noqa: E402
from fauna.cua import Treballador  # noqa: E402
from fauna.fitxes import carrega_fitxes  # noqa: E402
from fauna.identificador import LLOCS, carrega_llistes  # noqa: E402
from fauna.persones import SEGURETAT  # noqa: E402


def nom_valid(text):
    """Accepta també l'adreça sencera, tal com es copia del navegador o de Tailscale."""
    nom = text.strip().lower().removeprefix("https://").rstrip("/").rstrip(".")
    if not re.fullmatch(r"(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]", nom):
        raise argparse.ArgumentTypeError(f"no és el nom d'un ordinador: {text}")
    return nom


def nom_de_tailscale(estat, port):
    """El nom privat que porta a aquest port, segons `tailscale serve status --json`."""
    for lloc, web in (estat.get("Web") or {}).items():
        desti = ((web.get("Handlers") or {}).get("/") or {}).get("Proxy", "")
        if lloc.endswith(":443") and desti in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
            if (estat.get("AllowFunnel") or {}).get(lloc):
                raise ValueError("Tailscale ho està publicant a internet (funnel). Tanca-ho abans: tailscale funnel reset")
            return nom_valid(lloc.removesuffix(":443"))
    raise ValueError(f"Tailscale encara no porta a l'aplicació. Fes: tailscale serve --bg http://127.0.0.1:{port}")


def pregunta_a_tailscale(port):
    # Una terminal oberta abans d'instal·lar-lo no el troba pel nom.
    programa = shutil.which("tailscale") or r"C:\Program Files\Tailscale\tailscale.exe"
    try:
        sortida = subprocess.run([programa, "serve", "status", "--json"], capture_output=True, text=True, encoding="utf8",
                                 timeout=15, check=True).stdout
        return nom_de_tailscale(json.loads(sortida), port)
    except FileNotFoundError:
        raise ValueError("Tailscale no està instal·lat: mira docs/telefon.md") from None
    except (subprocess.SubprocessError, json.JSONDecodeError):
        raise ValueError("Tailscale no respon. Obre'l i mira que estigui connectat.") from None


def crea(arrel=ARREL, nom_privat=None):
    llistes = {lloc: carrega_llistes(lloc) for lloc in LLOCS}
    bd = BaseDades(arrel / "resultats" / "fauna.db")
    if not bd.usuaris():
        print("Encara no hi ha cap usuari i ningú pot entrar. Crea'n un, en una altra terminal:\n"
              "  .venv/Scripts/python scripts/usuaris.py crea NOM")
    treballador = Treballador(bd, arrel / "entrades", arrel / "resultats", lambda: Analitzador(SEGURETAT))
    return crea_app(bd, treballador, llistes, carrega_noms(), carrega_classificacio(), arrel / "web" / "dist", nom_privat,
                    carrega_fitxes())


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--port", type=int, default=8770)
    privat = opcions.add_mutually_exclusive_group()
    privat.add_argument("--telefon", action="store_true", help="obre-ho també al telèfon: el nom el demana a Tailscale")
    privat.add_argument("--nom", type=nom_valid, help="el nom d'aquest ordinador, si la xarxa privada no és de Tailscale")
    triades = opcions.parse_args()
    if triades.telefon:
        try:
            triades.nom = pregunta_a_tailscale(triades.port)
        except ValueError as error:
            sys.exit(str(error))
    if triades.nom:
        print(f"Des del telèfon: https://{triades.nom}")
    # Sempre 127.0.0.1: ningú de fora hi arriba directament, només la xarxa privada (docs/telefon.md).
    uvicorn.run(crea(nom_privat=triades.nom), host="127.0.0.1", port=triades.port)


if __name__ == "__main__":
    main()
