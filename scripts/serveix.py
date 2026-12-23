"""Engega l'API i la cua d'anàlisis. Només hi pot entrar aquest ordinador.

Ús: .venv/Scripts/python scripts/serveix.py [--port 8770]
La documentació per provar-la és a http://localhost:8770/docs
"""
import argparse
import sys
from pathlib import Path

import uvicorn

ARREL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARREL))
from fauna.analisi import Analitzador  # noqa: E402
from fauna.api import crea_app  # noqa: E402
from fauna.avisos import carrega_llista  # noqa: E402
from fauna.basedades import BaseDades  # noqa: E402
from fauna.cua import Treballador  # noqa: E402
from fauna.identificador import carrega_vigilats, noms_possibles  # noqa: E402
from fauna.persones import SEGURETAT  # noqa: E402


def crea(arrel=ARREL):
    llista, vigilats = carrega_llista(), carrega_vigilats()
    bd = BaseDades(arrel / "resultats" / "fauna.db")
    treballador = Treballador(bd, arrel / "entrades", arrel / "resultats", lambda: Analitzador(SEGURETAT))
    return crea_app(bd, treballador, llista, vigilats, noms_possibles(llista, vigilats))


def main():
    opcions = argparse.ArgumentParser()
    opcions.add_argument("--port", type=int, default=8770)
    uvicorn.run(crea(), host="127.0.0.1", port=opcions.parse_args().port)


if __name__ == "__main__":
    main()
